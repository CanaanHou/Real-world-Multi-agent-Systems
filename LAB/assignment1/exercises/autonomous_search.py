"""Your known-location ArUco mission for Lab 7."""

import math
import time

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.time import Time
from tf2_ros import TransformException

from mission.node import MapPose, MissionNode
from mission.trial import measured_pose


class AutonomousSearch(MissionNode):
    trial = None
    stop_monitor = None
    first_only = False
    action_pending = False

    def record(self, event, **data):
        if self.trial is not None:
            self.trial.event(event, **data)

    def verify_start(self):
        self.stop_monitor.wait()
        deadline = time.monotonic() + self.arrival_timeout_s
        while rclpy.ok() and time.monotonic() < deadline:
            try:
                msg = self.tf_buffer.lookup_transform("map", self.base_frame, Time())
                pose = measured_pose(msg, self.get_clock().now().nanoseconds)
            except (TransformException, ValueError):
                rclpy.spin_once(self, timeout_sec=0.1)
                continue
            self.record("START", planned=self.start_pose, measured=pose)
            if (math.dist(pose[:2], self.start_pose[:2]) > self.position_tolerance_m
                    or abs(math.remainder(pose[2]-self.start_pose[2], math.tau)) > self.heading_tolerance_rad):
                raise RuntimeError("Start differs from the surveyed start. Verify placement and AMCL.")
            return
        raise RuntimeError("No fresh map pose at start")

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
            # Keep Python responsive to Ctrl+C even without ROS signal handlers.
            while not future.done() and rclpy.ok():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                rclpy.spin_until_future_complete(self, future, timeout_sec=min(0.25, remaining))
            return future.done()

        self.record("GOAL", pose=pose)
        self.action_pending = True
        pending = self.action.send_goal_async(goal)
        interrupted = False
        try:
            acknowledged = wait(pending)
        except KeyboardInterrupt:
            acknowledged = False
            interrupted = True
        if not acknowledged and self.stop_monitor:
            rclpy.spin_until_future_complete(self, pending, timeout_sec=2.0)
        if not pending.done():
            raise TimeoutError(f"No acknowledgement from Nav2 for {pose}. Check physical stop immediately.")
        handle = pending.result()
        if not handle.accepted:
            self.action_pending = False
            raise RuntimeError(f"Nav2 rejected {pose}")
        result = handle.get_result_async()
        try:
            if interrupted:
                raise KeyboardInterrupt
            if not acknowledged:
                raise TimeoutError(f"Late acknowledgement for {pose}")
            if not wait(result):
                raise TimeoutError(f"Navigation to {pose} timed out")
        except (Exception, KeyboardInterrupt):
            cancel = handle.cancel_goal_async()
            rclpy.spin_until_future_complete(self, cancel, timeout_sec=2.0)
            if self.stop_monitor:
                rclpy.spin_until_future_complete(self, result, timeout_sec=3.0)
                if not cancel.done() or not result.done():
                    raise RuntimeError("Cancellation unconfirmed. Check physical stop immediately.")
                status = result.result().status
                self.record("CANCEL_RESULT", status=status)
                if status not in (GoalStatus.STATUS_CANCELED, GoalStatus.STATUS_SUCCEEDED,
                                  GoalStatus.STATUS_ABORTED):
                    raise RuntimeError("Unknown goal state. Check physical stop immediately.")
                self.action_pending = False
                self.stop_monitor.wait()
            raise
        status = result.result().status
        self.action_pending = False
        self.record("NAV2_RESULT", status=status)
        if status != GoalStatus.STATUS_SUCCEEDED:
            raise RuntimeError(f"Navigation to {pose} ended with status {status}")

        if self.stop_monitor:
            self.stop_monitor.wait()
        deadline = time.monotonic() + self.arrival_timeout_s
        detail = "no transform"
        while rclpy.ok() and time.monotonic() < deadline:
            try:
                message = self.tf_buffer.lookup_transform("map", self.base_frame, Time())
                if self.stop_monitor:
                    measured_pose(message, self.get_clock().now().nanoseconds)
                tf = message.transform
            except (TransformException, ValueError) as error:
                detail = str(error)
            else:
                p, q = tf.translation, tf.rotation
                measured_yaw = math.atan2(2 * (q.w*q.z + q.x*q.y), 1 - 2 * (q.y*q.y + q.z*q.z))
                distance = math.hypot(p.x - x, p.y - y)
                heading_error = abs(math.remainder(measured_yaw - yaw, math.tau))
                detail = f"position error {distance:.3f} m, heading error {heading_error:.3f} rad"
                if distance <= self.position_tolerance_m and heading_error <= self.heading_tolerance_rad:
                    if self.stop_monitor and not self.stop_monitor.stopped():
                        raise RuntimeError("Lost stationary feedback at arrival")
                    self.record("ARRIVED", pose=[p.x, p.y, measured_yaw],
                                distance_m=distance, heading_error_rad=heading_error)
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
        if self.stop_monitor:
            self.verify_start()
        readings = {}
        previous_stamp = 0
        for room in self.visit_order:
            self.record("VIEW", room=room)
            self.navigate_to(self.view_poses[room])
            stopped_since = self.stop_monitor.since if self.stop_monitor else None
            reading = self.marker_reader.read_marker()
            if reading is None:
                raise RuntimeError(f"No reliable marker reading at {room}")
            marker_id, label, stamp = reading
            if type(stamp) is not int or stamp <= previous_stamp:
                raise RuntimeError(f"Stale sign timestamp at {room}")
            previous_stamp = stamp
            if self.stop_monitor:
                if not self.stop_monitor.stopped() or self.stop_monitor.since != stopped_since:
                    raise RuntimeError(f"Stationary feedback lost while reading {room}")
                if marker_id not in self.labels or self.labels[marker_id] != label:
                    raise RuntimeError(f"Sign ID and label disagree at {room}")
                self.record("MARKER_CONFIRMED", room=room, marker_id=marker_id, fruit=label,
                            after_ns=self.marker_reader.after_ns,
                            frame_stamps_ns=list(self.marker_reader.frame_stamps))
            readings[room] = reading
            self.get_logger().info(f"{room}: ID={marker_id}, label={label}, source_stamp_ns={stamp}")
            if self.first_only:
                return room

        matches = [room for room, (_, label, _) in readings.items() if label == self.target_fruit]
        if len(matches) != 1:
            raise RuntimeError(f"Expected one room for {self.target_fruit}; found {matches}")
        if len({row[0] for row in readings.values()}) != len(readings):
            raise RuntimeError("The same sign was read at multiple rooms")
        chosen = matches[0]
        self.record("TARGET_SELECTED", room=chosen, goal=self.goal_poses[chosen])
        self.get_logger().info(f"Parking in {chosen} for {self.target_fruit}")
        self.navigate_to(self.goal_poses[chosen])
        return chosen
