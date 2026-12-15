#!/usr/bin/env python3
"""Run the Lab 7 SIM or REAL mission from the lab directory."""

from pathlib import Path
from runpy import run_path
import sys

import rclpy
from rclpy.signals import SignalHandlerOptions

from mission.node import MissionNode
from mission.trial import Trial

EXERCISE_FILE = Path("exercises/autonomous_search.py")


def load_exercise(exercise_file: Path = EXERCISE_FILE) -> type[MissionNode]:
    exercise_file = exercise_file.resolve()
    if not exercise_file.is_file():
        raise FileNotFoundError(
            f"Missing {exercise_file}. Run from the Lab 7 directory"
        )

    student = run_path(str(exercise_file)).get("AutonomousSearch")
    if not isinstance(student, type) or not issubclass(student, MissionNode):
        raise ValueError(
            f"{exercise_file} must define AutonomousSearch as a MissionNode subclass"
        )

    return student


def main(node_type=None):
    # Keep ROS available to cancel an accepted action on Ctrl+C.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = trial = None
    failure = None
    try:
        if node_type is None:
            node_type = load_exercise()

        node = node_type()
        trial = node.trial = Trial(node)
        node.marker_reader.wait_for_camera()
        chosen = node.run_mission()
        if node.first_only:
            node.get_logger().info("PASS: first room sign confirmed. No parking requested.")
            return 0
        if chosen not in node.goal_poses:
            raise RuntimeError("Expected the selected room key")

        room_name = chosen.replace("_", " ").capitalize()
        node.get_logger().info(
            f"PASS: parked in {room_name} for {node.target_fruit}"
        )

        return 0
    except (Exception, KeyboardInterrupt) as error:
        failure = error
        print(f"FAIL: autonomous mission: {error}", file=sys.stderr)

        return 1
    finally:
        if trial is not None:
            trial.finish(failure)
        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
