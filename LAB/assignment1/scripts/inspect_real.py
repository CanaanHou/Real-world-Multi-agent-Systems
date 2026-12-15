"""Read-only summary of the selected robot and shared navigation services."""
import os
import time

import rclpy
from rclpy.qos import QoSProfile, DurabilityPolicy, qos_profile_sensor_data
from nav_msgs.msg import OccupancyGrid, Odometry
from occupancy import Arena


def main():
    if os.environ.get("USE_SIM_TIME") != "false":
        raise SystemExit("Use ./real inspect")
    rclpy.init(args=[])
    node = rclpy.create_node("assignment1_inspect")
    robot = "/" + os.environ["ROBOT_NAME"]
    maps, frames = [], set()
    try:
        node.create_subscription(OccupancyGrid, "/map", maps.append,
                                 QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        node.create_subscription(Odometry, robot + "/odom", lambda m: frames.add(
            (m.header.frame_id, m.child_frame_id)), qos_profile_sensor_data)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
        print(robot, "domain", os.environ["ROS_DOMAIN_ID"], "odometry frames", sorted(frames))
        for topic in ["/map", robot+"/camera/video_encoded", robot+"/vision/observations", robot+"/cmd_vel"]:
            owners = [info.node_namespace.rstrip("/")+"/"+info.node_name
                      for info in node.get_publishers_info_by_topic(topic)]
            print(topic, "publishers:", len(owners), *owners)
        if maps:
            Arena(os.environ["MAP"]).match(maps[-1])
            print("Live /map matches the selected physical map.")
        else:
            print("No /map data. This is expected before localisation.")
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
