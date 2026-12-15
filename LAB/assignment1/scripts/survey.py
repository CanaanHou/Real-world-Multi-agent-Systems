"""Save one stopped, localised robot pose or verify the Task 1 settings."""
import argparse
from collections import Counter
import math
import os
from pathlib import Path
import time

import yaml
from occupancy import Arena
from mission.node import VISIT_ORDER, mission_goals
from mission.trial import StopMonitor, measured_pose

CONFIG = Path("config/real_mission.yaml")
POINTS = {"start": ("start_pose",)}
for index, room in enumerate(VISIT_ORDER, 1):
    POINTS[f"view{index}"] = ("rooms", room, "view_pose")
    POINTS[f"goal{index}"] = ("rooms", room, "goal_pose")


def map_id(path):
    arena = Arena(path)
    if arena.image == Path("maps/arena.pgm").resolve():
        raise ValueError("Physical localisation requires a physical map")
    return arena.digest


def survey_status(task, arena, display=False):
    missing = []
    for name, keys in POINTS.items():
        value = task
        for key in keys:
            value = value[key]
        if None in value:
            missing.append(name)
        else:
            arena.require_free(value, name)
        if display:
            print(f'{name:6} {value if name not in missing else "not surveyed"}')
    if display:
        print(f"Survey: {len(POINTS)-len(missing)}/{len(POINTS)} recorded")
    return missing


def check_map(task, path):
    fingerprint = map_id(path)
    if task.get("survey_map_sha256", fingerprint) != fingerprint:
        raise ValueError("Map changed. Keep the existing survey separate and resurvey all poses.")
    return fingerprint


def store(point, pose, path, *, replace=False, config=CONFIG):
    task = yaml.safe_load(config.read_text())
    task["survey_map_sha256"] = check_map(task, path)
    keys = POINTS[point]
    entry = task
    for k in keys[:-1]:
        entry = entry[k]
    previous = entry[keys[-1]]
    if not replace and any(value is not None for value in previous):
        raise ValueError(f"{point} already saved as {previous}. Use REPLACE=true to resurvey this point.")
    if not all(math.isfinite(value) for value in pose):
        raise ValueError("Invalid pose")
    entry[keys[-1]] = [round(v, 6) for v in pose]
    Arena(path).require_free(entry[keys[-1]], point)
    if point != "start":
        view, goal = entry["view_pose"], entry["goal_pose"]
        if None not in view + goal and math.dist(view[:2], goal[:2]) < 0.3:
            raise ValueError("View and parking positions must be at least 0.30 m apart")
    tmp = config.with_suffix(".tmp")
    tmp.write_text(yaml.safe_dump(task, sort_keys=False))
    if os.geteuid() == 0:
        # The bind-mounted YAML must remain editable in the laptop owner's IDE.
        previous_file = config.stat()
        os.chown(tmp, previous_file.st_uid, previous_file.st_gid)
    tmp.replace(config)
    print(f"Saved {point} {entry[keys[-1]]} in {config}")


def check_nodes(node, name, stage):
    import rclpy
    from nav_msgs.msg import OccupancyGrid
    from rclpy.qos import QoSProfile, DurabilityPolicy
    maps = []
    if stage != "localise":
        node.create_subscription(OccupancyGrid, "/map", maps.append, QoSProfile(
            depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    deadline = time.monotonic() + 4
    while rclpy.ok() and time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
    counts = Counter(f"{ns.rstrip('/')}/{n}" for n, ns in node.get_node_names_and_namespaces())
    expected = int(stage != "localise")
    required = {"/map_server": expected, f"/{name}/amcl": expected}
    if stage in ("nav", "mission"):
        for server in ("controller_server", "bt_navigator", "planner_server", "collision_monitor"):
            required["/" + server] = int(stage == "mission")
    problems = [f"{key} found {counts[key]}, expected {n}" for key,n in required.items()
                if counts[key] != n]
    if node.count_publishers("/map") != expected:
        problems.append("check /map publishers")
    if expected:
        if not maps:
            problems.append("no map data received, check map_server")
        else:
            Arena(os.environ["MAP"]).match(maps[-1])
    if stage in ("nav", "mission") and node.count_publishers(f"/{name}/cmd_vel") != int(stage == "mission"):
        problems.append("check for missing or competing velocity publishers")
    if stage == "mission" and node.count_publishers(f"/{name}/vision/observations") != 1:
        problems.append("need one RViz ArUco observation publisher")
    if problems:
        raise RuntimeError(" | ".join(problems))
    print(f"PASS: {name} graph before {stage}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--point", choices=POINTS)
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--before", choices=("localise", "nav", "mission"))
    args = parser.parse_args()
    sim = os.environ["USE_SIM_TIME"] == "true"
    task = yaml.safe_load((Path("config/sim_mission.yaml") if sim else CONFIG).read_text())
    if args.status:
        print(os.environ["ROBOT_NAME"], "domain", os.environ["ROS_DOMAIN_ID"])
        print(Arena(os.environ["MAP"]))
    if not sim:
        check_map(task, os.environ["MAP"])
    if args.status:
        survey_status(task, Arena(os.environ["MAP"]), display=True)
        return
    if not args.point and not args.before:
        missing = survey_status(task, Arena(os.environ["MAP"]))
        if missing:
            raise ValueError("Record missing poses first: " + ", ".join(missing))
        target, views, goals, _ = mission_goals(Path("config"), sim=sim, target=os.getenv("TARGET_FRUIT"))
        print(f"PASS: target={target}, ordered views={views}, parking goals={goals}")
        return
    if sim or os.getenv("ROS_LOCALHOST_ONLY") != "0":
        raise ValueError("Select the physical ENV_FILE")
    import rclpy
    from rclpy.time import Time
    from tf2_ros import Buffer, TransformListener, TransformException
    robot = os.environ["ROBOT_NAME"]
    rclpy.init(args=[])
    node = rclpy.create_node("lab7_survey")
    try:
        if args.before:
            if args.before == "mission":
                survey_status(task, Arena(os.environ["MAP"]))
            check_nodes(node, robot, args.before)
            return
        buffer = Buffer()
        listener = TransformListener(buffer, node)
        monitor = StopMonitor(node, robot)
        check_nodes(node, robot, "capture")
        monitor.wait()
        try:
            transform = buffer.lookup_transform("map", f"{robot}/base_footprint", Time())
        except TransformException as error:
            raise RuntimeError("Check AMCL and initial pose in RViz") from error
        pose = measured_pose(transform, node.get_clock().now().nanoseconds)
        store(args.point, pose, os.environ["MAP"], replace=args.replace)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ValueError) as error:
        raise SystemExit(f"FAIL: {error}") from error
