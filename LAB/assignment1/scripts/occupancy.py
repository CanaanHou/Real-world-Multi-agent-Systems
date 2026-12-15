"""Read a trinary map in the same bottom-left, row-major order as Nav2."""
from pathlib import Path
import math
import hashlib

import cv2
import numpy as np
import yaml


class Arena:
    def __init__(self, filename):
        path = Path(filename)
        raw = path.read_bytes()
        meta = yaml.safe_load(raw)
        image = path.parent / meta["image"]
        if meta.get("mode", "trinary") != "trinary":
            raise ValueError("Expected a trinary Nav2 map")
        self.image = image.resolve()
        blob = image.read_bytes()
        self.digest = hashlib.sha256(raw + blob).hexdigest()
        pixels = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_GRAYSCALE)
        if pixels is None:
            raise ValueError(f"Cannot read {image}")
        self.h, self.w = pixels.shape
        self.ox, self.oy, self.angle = map(float, meta["origin"])
        self.res = float(meta["resolution"])
        free, occupied = float(meta["free_thresh"]), float(meta["occupied_thresh"])
        if not (0 <= free < occupied <= 1 and self.res > 0 and
                all(math.isfinite(k) for k in (self.res, self.ox, self.oy, self.angle))):
            raise ValueError("Invalid map origin, resolution or thresholds")
        prob = pixels[::-1].astype(float) / 255
        if not int(meta["negate"]):
            prob = 1 - prob
        self.cells = np.where(prob > occupied, 100, np.where(prob < free, 0, -1)).astype(np.int8)
        if not np.any(self.cells == 0):
            raise ValueError("Map contains no free space")

    def coordinates(self, x, y):
        dx, dy = x - self.ox, y - self.oy
        c, s = math.cos(self.angle), math.sin(self.angle)
        return (c*dx + s*dy)/self.res, (c*dy - s*dx)/self.res

    def require_free(self, pose, label):
        x, y = map(math.floor, self.coordinates(*pose[:2]))
        if not (0 <= x < self.w and 0 <= y < self.h):
            raise ValueError(f"{label} falls outside this map")
        if self.cells[y, x] != 0:
            raise ValueError(f"{label} falls on an occupied or unknown cell ({x}, {y}). Check localisation.")

    def match(self, msg):
        p = msg.info.origin.position
        q = msg.info.origin.orientation
        yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
        if (msg.header.frame_id != "map" or (msg.info.width, msg.info.height) != (self.w, self.h)
                or not np.allclose([p.x, p.y, yaw, msg.info.resolution],
                                   [self.ox, self.oy, self.angle, self.res], atol=1e-6, rtol=0)
                or not np.array_equal(self.cells.ravel(), msg.data)):
            raise ValueError("Live /map differs from the selected map. Check the map server and ROS domain.")

    def __str__(self):
        return (f"{self.image.name} | {self.w} x {self.h} | {self.res:g} m/cell | "
                f"origin=({self.ox:g}, {self.oy:g}, {self.angle:g}) | "
                f"free={np.count_nonzero(self.cells == 0)}")
