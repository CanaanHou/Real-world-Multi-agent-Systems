"""Round trip the physical PGM through an isolated local Nav2 map server, without a robot."""
import os
from pathlib import Path
import signal
import subprocess
import time

from occupancy import Arena


def main():
    os.environ.update(ROS_DOMAIN_ID="104", ROS_LOCALHOST_ONLY="1", RMW_IMPLEMENTATION="rmw_fastrtps_cpp")
    import rclpy
    from rclpy.qos import QoSProfile, DurabilityPolicy
    from nav_msgs.msg import OccupancyGrid
    from ament_index_python.packages import get_package_prefix

    filename = Path("maps/my_arena.yaml").resolve()
    arena = Arena(filename)
    binary = Path(get_package_prefix("nav2_map_server")) / "lib/nav2_map_server/map_server"
    rclpy.init(args=[])
    node = rclpy.create_node("check_map_roundtrip")
    messages = []
    node.create_subscription(OccupancyGrid, "/assignment1_probe/map", messages.append,
                             QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    server = subprocess.Popen([str(binary), "--ros-args", "-r", "__ns:=/assignment1_probe",
                               "-p", f"yaml_filename:={filename}", "-p", "topic_name:=map"])
    try:
        for state in ["configure", "activate"]:
            subprocess.run(["ros2", "lifecycle", "set", "/assignment1_probe/map_server", state],
                           check=True, timeout=15)
        end = time.monotonic() + 8
        while not messages and time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.2)
        if not messages:
            raise RuntimeError("No map published")
        arena.match(messages[0])
        print(f"PASS: Nav2 map metadata and every occupancy cell match {arena}")
    finally:
        server.send_signal(signal.SIGINT)
        server.wait(timeout=8)
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
