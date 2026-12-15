"""Run the complete Gazebo mission in a separate local ROS domain, with raw camera frames."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import signal
import socket
import subprocess
import time


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fruit", choices=["banana", "apple", "strawberry"], required=True)
    args = cli.parse_args()
    if os.environ.get("USE_SIM_TIME") != "true" or os.environ.get("ROS_LOCALHOST_ONLY") != "1":
        raise SystemExit("Select the SIM configuration first.")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    os.environ.update(GAZEBO_MASTER_URI=f"http://127.0.0.1:{port}",
                      GAZEBO_MODEL_DATABASE_URI="", LIBGL_ALWAYS_SOFTWARE="1",
                      PYTHONUNBUFFERED="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    out = Path("logs/gazebo") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    out.mkdir(parents=True)
    print(f"Gazebo logs: {out}", flush=True)
    base = ["make", "ENV_FILE=.env", "ROS_DOMAIN_ID=103", "USE_SIM_TIME=true",
            "ROS_LOCALHOST_ONLY=1", "RMW_IMPLEMENTATION=rmw_fastrtps_cpp", "ROBOT_NAME=tb_37",
            "MAP=maps/arena.yaml", "GUI=false"]
    children = []

    def start(action, *options):
        with (out / (action + ".log")).open("w") as log:
            process = subprocess.Popen([*base, action, *options], stdout=log,
                                       stderr=subprocess.STDOUT, start_new_session=True)
        children.append(process)
        return process

    def ready(action, token, timeout):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            log = (out / (action + ".log")).read_text(errors="replace")
            if token in log:
                print(action, "ready", flush=True)
                return
            if any(p.poll() is not None for p in children):
                break
            time.sleep(0.5)
        raise RuntimeError(f"Check {out}/{action}.log and earlier processes")

    try:
        start("sim", "CAMERA_TRANSPORT=raw")
        ready("sim", "Successfully spawned entity", 90)
        start("localise")
        start("vision-sim")
        ready("localise", "Managed nodes are active", 50)
        start("nav")
        ready("nav", "Managed nodes are active", 75)
        subprocess.run([*base, "check"], timeout=75, check=True)
        result = start("mission", "TARGET_FRUIT=" + args.fruit).wait(timeout=850)
        print((out / "mission.log").read_text(), flush=True)
        return result
    finally:
        for p in reversed(children):
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGINT)
        for p in children:
            try:
                p.wait(timeout=12)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGTERM)


if __name__ == "__main__":
    raise SystemExit(main())
