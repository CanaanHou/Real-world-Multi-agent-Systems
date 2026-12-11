"""Your known-location ArUco mission for Lab 7."""

import math
import time

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.time import Time
from tf2_ros import TransformException

from mission.node import MapPose, MissionNode


class AutonomousSearch(MissionNode):
    def navigate_to(self, pose: MapPose) -> None:
        """Send a goal and return only after verifying arrival.

        ``pose`` gives the map x, y and heading in metres and radians. Use
        ``self.action`` and the ROS clock. Bound the action wait by
        ``self.goal_timeout_s`` and request cancellation if an accepted goal
        times out. Raise RuntimeError on failure or TimeoutError on a timeout.

        After action success, use ``self.tf_buffer`` to verify the pose in
        ``map`` for ``self.base_frame``. Allow up to ``self.arrival_timeout_s``
        for TF to settle. Compare both position and wrapped heading against
        the supplied tolerances and raise RuntimeError if arrival cannot be verified.
        """
        x, y, yaw = pose
        deadline = time.monotonic() + self.goal_timeout_s
        if not self.action.wait_for_server(timeout_sec=self.goal_timeout_s):
            raise TimeoutError("Nav2 action server unavailable")

        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = "map"
        goal.pose.header.stamp = self.get_clock().now().to_msg()
        target = goal.pose.pose
        target.position.x, target.position.y = x, y
        target.orientation.z = math.sin(yaw / 2)
        target.orientation.w = math.cos(yaw / 2)

        def wait(future):
            remaining = max(0.0, deadline - time.monotonic())
            rclpy.spin_until_future_complete(self, future, timeout_sec=remaining)
            return future.done()

        pending = self.action.send_goal_async(goal)
        if not wait(pending):
            raise TimeoutError(f"No acknowledgement from Nav2 for {pose}")
        handle = pending.result()
        if not handle.accepted:
            raise RuntimeError(f"Nav2 rejected {pose}")
        result = handle.get_result_async()
        if not wait(result):
            cancel = handle.cancel_goal_async()
            rclpy.spin_until_future_complete(self, cancel, timeout_sec=2.0)
            raise TimeoutError(f"Navigation to {pose} timed out; cancellation requested")
        status = result.result().status
        if status != GoalStatus.STATUS_SUCCEEDED:
            raise RuntimeError(f"Navigation to {pose} ended with status {status}")

        deadline = time.monotonic() + self.arrival_timeout_s
        detail = "no transform"
        while rclpy.ok() and time.monotonic() < deadline:
            try:
                tf = self.tf_buffer.lookup_transform("map", self.base_frame, Time()).transform
            except TransformException as error:
                detail = str(error)
            else:
                p, q = tf.translation, tf.rotation
                measured_yaw = math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2 * (q.y*q.y + q.z*q.z))
                distance = math.hypot(p.x - x, p.y - y)
                heading_error = abs(math.remainder(measured_yaw - yaw, math.tau))
                detail = f"position error {distance:.3f} m, heading error {heading_error:.3f} rad"
                if distance <= self.position_tolerance_m and heading_error <= self.heading_tolerance_rad:
                    self.get_logger().info(f"Verified map pose ({p.x:.3f}, {p.y:.3f}, {measured_yaw:.3f}): {detail}")
                    return
            rclpy.spin_once(self, timeout_sec=min(0.05, max(0.0, deadline - time.monotonic())))
        raise RuntimeError(f"Arrival at {pose} not verified: {detail}")

    def run_mission(self) -> str:
        """Read each room's sign in ``self.visit_order``, then park.

        Use ``self.view_poses`` and ``self.goal_poses``, both keyed by room.
        After each verified view stop, call ``self.marker_reader.read_marker()``
        for the ID, label and source timestamp. Raise RuntimeError on an
        unreadable sign or if the three readings fail to identify exactly one
        room with ``self.target_fruit``.

        Return the selected room key after verified arrival at its parking goal.
        """
        readings = {}
        for room in self.visit_order:
            self.navigate_to(self.view_poses[room])
            reading = self.marker_reader.read_marker()
            if reading is None:
                raise RuntimeError(f"No reliable marker reading at {room}")
            marker_id, label, stamp = readings[room] = reading
            self.get_logger().info(f"{room}: ID={marker_id}, label={label}, source_stamp_ns={stamp}")

        matches = [room for room, (_, label, _) in readings.items() if label == self.target_fruit]
        if len(matches) != 1:
            raise RuntimeError(f"Expected one room for {self.target_fruit}; found {matches}")
        chosen = matches[0]
        self.get_logger().info(f"Parking in {chosen} for {self.target_fruit}")
        self.navigate_to(self.goal_poses[chosen])
        return chosen
