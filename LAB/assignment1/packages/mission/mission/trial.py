"""Map-frame evidence and odometry checks for one Lab 7 attempt."""
import csv
from datetime import datetime, timezone
import hashlib
import json
import yaml
import math
import os
from pathlib import Path
import time


def stamp_ns(stamp):
    return stamp.sec * 10**9 + stamp.nanosec


def measured_pose(msg, now):
    stamp = stamp_ns(msg.header.stamp)
    if stamp <= 0 or now <= 0 or not -500_000_000 <= now - stamp <= 2_000_000_000:
        raise ValueError("Stale map transform")
    p, q = msg.transform.translation, msg.transform.rotation
    if not all(math.isfinite(v) for v in (p.x, p.y, q.x, q.y, q.z, q.w)):
        raise ValueError("Invalid map transform")
    if abs(math.hypot(q.x, q.y, q.z, q.w) - 1) > 0.01:
        raise ValueError("Invalid map orientation")
    yaw = math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2 * (q.y*q.y + q.z*q.z))
    return p.x, p.y, yaw


class StopMonitor:
    """Require multiple fresh odometry samples spanning a stationary interval."""
    def __init__(self, node, robot):
        from nav_msgs.msg import Odometry
        from rclpy.qos import qos_profile_sensor_data
        self.node, self.robot = node, robot
        self.stamp = self.since = self.received = 0
        self.subscription = node.create_subscription(
            Odometry, f"/{robot}/odom", self.receive, qos_profile_sensor_data)

    def receive(self, msg):
        stamp = stamp_ns(msg.header.stamp)
        twist = msg.twist.twist
        now = self.node.get_clock().now().nanoseconds
        valid = (msg.header.frame_id == f"{self.robot}/odom"
                 and msg.child_frame_id == f"{self.robot}/base_footprint"
                 and 0 < stamp and -250_000_000 <= now - stamp <= 1_000_000_000
                 and math.hypot(twist.linear.x, twist.linear.y) <= 0.01
                 and abs(twist.angular.z) <= 0.03)
        if not valid or stamp < self.stamp:
            self.since = 0
        if stamp <= self.stamp:
            return
        wall = time.monotonic()
        if wall - self.received > 1 or stamp - self.stamp > 10**9:
            self.since = 0
        self.stamp, self.received = stamp, wall
        if valid and not self.since:
            self.since = stamp

    def stopped(self):
        now = self.node.get_clock().now().nanoseconds
        return (self.since > 0 and self.stamp - self.since >= 500_000_000
                and time.monotonic() - self.received <= 1
                and -250_000_000 <= now - self.stamp <= 1_000_000_000)

    def wait(self, timeout=10.0):
        import rclpy
        self.since = 0
        deadline = time.monotonic() + timeout
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(self.node, timeout_sec=0.1)
            if self.stopped():
                return
        raise RuntimeError("Fresh stationary odometry not confirmed")


class Trial:
    def __init__(self, node, root=Path("logs")):
        self.node = node
        mode = "SIM" if node.get_parameter("use_sim_time").value else "REAL"
        self.folder = root / mode / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
        self.folder.mkdir(parents=True)
        print(f"Trial: {self.folder}", flush=True)
        self.start = time.monotonic()
        self.data = dict(mode=mode, robot=node.base_frame.split("/")[0],
                         task="first-room" if getattr(node, "first_only", False) else "mission",
                         target_fruit=node.target_fruit, map=os.getenv("MAP"),
                         outcome="RUNNING", events=[], readings={}, samples=0)
        if self.data["map"]:
            path = Path(self.data["map"])
            raw = path.read_bytes()
            image = path.parent / yaml.safe_load(raw)["image"]
            self.data["map_sha256"] = hashlib.sha256(raw + image.read_bytes()).hexdigest()
        self.last_stamp = 0
        self.save()
        self.stream = (self.folder / "trajectory.csv").open("x", newline="", buffering=1)
        self.csv = csv.writer(self.stream)
        self.csv.writerow(["elapsed_s", "stamp_ns", "x_m", "y_m", "yaw_rad"])
        self.timer = node.create_timer(0.2, self.sample)

    def sample(self):
        from rclpy.time import Time
        from tf2_ros import TransformException
        try:
            msg = self.node.tf_buffer.lookup_transform("map", self.node.base_frame, Time())
            pose = measured_pose(msg, self.node.get_clock().now().nanoseconds)
        except (TransformException, ValueError):
            return
        stamp = stamp_ns(msg.header.stamp)
        if stamp > self.last_stamp:
            self.csv.writerow([round(time.monotonic()-self.start, 3), stamp, *pose])
            self.last_stamp = stamp
            self.data["samples"] += 1

    def save(self):
        self.data["duration_s"] = round(time.monotonic() - self.start, 3)
        tmp = self.folder / "report.tmp"
        tmp.write_text(json.dumps(self.data, indent=2, allow_nan=False) + "\n")
        tmp.replace(self.folder / "report.json")

    def event(self, name, **fields):
        self.data["events"].append(dict(event=name, elapsed_s=round(time.monotonic()-self.start, 3),
                                        **fields))
        if name == "MARKER_CONFIRMED":
            self.data["readings"][fields["room"]] = fields
        if name == "TARGET_SELECTED":
            self.data["target_room"] = fields["room"]
        self.save()

    def finish(self, error=None):
        try:
            self.data["outcome"] = "COMPLETE" if error is None else "FAILED"
            if error is not None:
                self.data["reason"] = str(error) or type(error).__name__
            self.data["stop_confirmed"] = (not getattr(self.node, "action_pending", False)
                                           and self.node.stop_monitor.stopped())
            self.save()
        finally:
            self.timer.cancel()
            self.stream.close()
