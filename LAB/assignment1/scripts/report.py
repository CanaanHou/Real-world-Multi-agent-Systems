"""Export measured events and map-frame tracks. Keep incomplete runs and short checks separate."""
from collections import Counter
import csv
import html
import json
import os
from pathlib import Path
from statistics import mean
import numpy as np

from occupancy import Arena

ROOMS = ("room_1", "room_2", "room_3")


def confirmed(trial):
    readings = trial["readings"]
    arrivals = [e for e in trial["events"] if e["event"] == "ARRIVED"]
    matches = [room for room, r in readings.items() if r["fruit"] == trial["target_fruit"]]
    return (trial["task"] == "mission" and trial["outcome"] == "COMPLETE"
            and trial.get("stop_confirmed") is True and tuple(readings) == ROOMS
            and len({r["marker_id"] for r in readings.values()}) == 3
            and matches == [trial.get("target_room")] and len(arrivals) == 4)


def stops(trial):
    row = None
    for event in trial["events"]:
        kind = event["event"]
        if kind in ("VIEW", "TARGET_SELECTED"):
            if row:
                yield row
            row = dict(room=event["room"], stage="view" if kind == "VIEW" else "parking")
        elif row and kind == "NAV2_RESULT":
            row["nav2_status"] = event["status"]
        elif row and kind == "ARRIVED":
            row.update(zip(("x_m", "y_m", "yaw_rad"), event["pose"]))
            for key in ("distance_m", "heading_error_rad", "elapsed_s"):
                row[key] = event[key]
        elif row and kind == "MARKER_CONFIRMED":
            row.update(marker_id=event["marker_id"], fruit=event["fruit"],
                       frame_stamps_ns=" ".join(map(str, event["frame_stamps_ns"])))
    if row:
        yield row


def plot(folder, trial):
    trace = folder / "trajectory.csv"
    if not trace.is_file() or not trial.get("map"):
        return
    arena = Arena(trial["map"])
    if trial.get("map_sha256", arena.digest) != arena.digest:
        print(f"Map changed, skip plot for {folder.name}")
        return
    w, h = arena.w, arena.h
    with trace.open() as f:
        xy = [arena.coordinates(float(r["x_m"]), float(r["y_m"])) for r in csv.DictReader(f)]
    if not xy:
        return
    # Draw all points in the map's pixel coordinates, with +y upwards.
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="840" height="{840*h/w:.1f}">',
           f'<title>{html.escape(folder.name)} · {trial["mode"]} · {trial["outcome"]}</title>',
           '<rect width="100%" height="100%" fill="#d8e0e7"/>',
           f'<g transform="translate(0 {h}) scale(1 -1)">']
    for val, fill in ((0,"#ffffff"),(100,"#273748")):
        segments = []
        for y, line in enumerate(arena.cells):
            edges = np.flatnonzero(np.diff(np.r_[False, line == val, False]))
            for left, right in edges.reshape(-1, 2):
                segments.append(f"M{left} {y}H{right}v1H{left}Z")
        svg.append(f'<path d="{"".join(segments)}" fill="{fill}" shape-rendering="crispEdges"/>')
    points = ' '.join(f"{x:.2f},{y:.2f}" for x,y in xy)
    svg.append(f'<polyline points="{points}" fill="none" stroke="#0956dc" stroke-width="0.8" stroke-linecap="round" stroke-linejoin="round"/></g>')
    positions = [(xy[0], "A", "#0956dc")]
    for row in stops(trial):
        if "x_m" in row:
            marker = row["room"][-1] if row["stage"] == "view" else "P"
            positions.append((arena.coordinates(row["x_m"], row["y_m"]), marker,
                              "#ac4309" if marker != "P" else "#007850"))
    for (x,y),label,colour in positions:
        svg.append(f'<circle cx="{x}" cy="{h-y}" r="2.2" fill="{colour}" stroke="white" stroke-width=".3"/>')
        svg.append(f'<text x="{x}" y="{h-y+0.95}" text-anchor="middle" fill="white" font-family="sans-serif" font-size="2.7" font-weight="bold">{label}</text>')
    (folder/"trajectory.svg").write_text("\n".join(svg+["</svg>"]))


def export(root):
    root.mkdir(parents=True, exist_ok=True)
    runs = sorted(root.glob("*/report.json"))
    counts, durations = Counter(), []
    with (root/"trials.csv").open("w", newline="") as stream, (root/"stops.csv").open("w", newline="") as detail:
        attempts = csv.DictWriter(stream, fieldnames="trial task robot target_fruit target_room outcome stop_confirmed duration_s samples reason".split(), extrasaction="ignore")
        visits = csv.DictWriter(detail, fieldnames="trial stage room nav2_status elapsed_s x_m y_m yaw_rad distance_m heading_error_rad marker_id fruit frame_stamps_ns".split())
        attempts.writeheader()
        visits.writeheader()
        for path in runs:
            data = json.loads(path.read_text())
            key = path.parent.name
            attempts.writerow(dict(data, trial=key))
            for stop in stops(data):
                visits.writerow(dict(stop, trial=key))
            plot(path.parent, data)
            if data["task"] != "mission":
                counts["short"] += 1
            elif data["outcome"] == "RUNNING":
                counts["incomplete"] += 1
            elif confirmed(data):
                counts["complete"] += 1
                durations.append(data["duration_s"])
            else:
                counts["failed"] += 1
    total = counts["complete"] + counts["failed"] + counts["incomplete"]
    summary = dict(attempts=total, successful=counts["complete"], failed=counts["failed"],
                   incomplete=counts["incomplete"], short_checks=counts["short"],
                   success_rate=counts["complete"]/total if total else None,
                   mean_success_wall_s=round(mean(durations),3) if durations else None)
    (root/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(root, summary)
    return summary


if __name__ == "__main__":
    export(Path("logs") / ("SIM" if os.environ["USE_SIM_TIME"] == "true" else "REAL"))
