"""Test placement room, not copper. Sample clear strips on opposite faces.
Each sample needs a shared bare window, not a via in an SMD pad. No CAD output.
"""

import json
import math
from pathlib import Path

import numpy as np
import shapely as g

LEGS = {
    "out": ("C102.1", "P101.1", "OUT"),
    "return": ("C102.2", "P102.1", "GND"),
    "pack": ("C101.1", "J102.1", "PACK"),
    "negative": ("C101.2", "J102.3", "GND"),
}
WIDTHS = (2.0, 1.8, 1.6, 1.5, 1.4, 1.2, 1.0, 0.8, 0.6, 0.4)
# Test against full native pad boxes, even for same-net neighbours.
# Use an extra 0.04 mm beyond the project minimum of 0.16.
CLEAR = 0.20
PROFILE = g.box(0, 0, 34.5, 56.733333).difference(g.box(7.65, 36.85, 29.1, 38.65))


def clear(objects, obstacles, margin):
    blocked = g.STRtree(obstacles).query(objects, predicate="dwithin", distance=margin)[
        0
    ]
    ok = np.ones(len(objects), dtype=bool)
    ok[blocked] = False
    return ok


class Screen:
    def __init__(self, data, clearance=CLEAR):
        self.clearance = clearance + 0.000001  # reject exact floating-point tangencies
        self.points = {}
        self.reserve = {"F": [], "B": []}
        self.holes = []
        self.pads = []
        for r, s in data.items():
            for a, b, d in s["holes"]:
                hole = g.Point(a) if a == b else g.LineString([a, b])
                self.holes.append(hole.buffer(d / 2 + 0.001, quad_segs=48))
            for p in s["pads"]:
                shape = g.box(*p["native_bounds"])
                n = p["net"]
                self.pads.append((p["faces"], r + "." + p["pin"], shape))
                key = r + "." + p["pin"]
                if key in self.points:
                    self.points[key] = None
                else:
                    self.points[key] = (p["pos"], n, p["faces"])

    def terminals(self, leg):
        a, b, net = leg
        x, n, f = self.points[a]
        y, m, h = self.points[b]
        assert n == m and n.split("/")[-1] == net and (f, h) == ("F", "B")
        return x, y, n

    def windows(self, leg):
        # Search a fixed +/-5 mm square about the reservoir; use the same grid on all boards.
        x, _, _ = self.terminals(leg)
        axis = np.arange(-25, 26) * 0.2
        pts = (
            np.array(np.meshgrid(axis, axis)).reshape(2, -1).T
            + np.round(np.array(x) * 5) / 5
        )
        pts = np.vstack([pts, pts])
        a, b = pts.T
        dx = np.repeat([0.7, 0.3], len(pts) // 2)
        dy = 1 - dx
        # Reserve both 0.6 mm discs and all the space between them (0.8 pitch).
        wins = g.box(a - dx, b - dy, a + dx, b + dy)
        ok = g.contains(PROFILE.buffer(-0.502), wins)
        ok &= clear(
            wins,
            [p for _, _, p in self.pads] + self.reserve["F"] + self.reserve["B"],
            self.clearance,
        )
        ok &= clear(wins, self.holes, 0.232)
        return wins[ok], pts[ok]

    def search(self, leg, width, available=None):
        a, b, _ = self.terminals(leg)
        wins, pts = self.windows(leg) if available is None else available
        # Always reserve the whole transfer window in addition to each strip.
        for face, end in [("F", a), ("B", b)]:
            if not len(pts):
                return None
            spans = g.linestrings(np.stack((pts, np.tile(end, (len(pts), 1))), axis=1))
            walls = [
                p for sides, m, p in self.pads if face in sides and m not in leg[:2]
            ] + self.reserve[face]
            ok = clear(spans, walls, width / 2 + self.clearance)
            ok &= clear(spans, self.holes, width / 2 + 0.232)
            ok &= g.contains(PROFILE.buffer(-0.502 - width / 2), spans)
            pts = pts[ok]
            wins = wins[ok]
        if not len(pts):
            return None
        length = np.linalg.norm(pts - a, axis=1) + np.linalg.norm(pts - b, axis=1)
        i = int(np.argmin(np.round(length, 6)))
        fields = {}
        for face, end in [("F", a), ("B", b)]:
            # Bound the buffer polygon from outside. Ensure subsequent tests cannot reuse it.
            field = g.LineString([end, pts[i]]).buffer(width / 2 + 0.001, quad_segs=48)
            fields[face] = field.union(wins[i])
        return (
            round(float(length[i]), 5),
            fields,
            [round(float(t), 3) for t in wins[i].bounds],
        )


def variant(folder, clearance=CLEAR):
    screen = Screen(
        json.loads(Path(folder, "readback.json").read_text())["sites"], clearance
    )
    result = {}
    for key, leg in LEGS.items():
        a, b, _n = screen.terminals(leg)
        item = {
            "front": a,
            "rear": b,
            "span": round(math.dist(a, b), 5),
            "surface": None,
            "width": 0,
            "window": None,
        }
        available = screen.windows(leg)
        for w in WIDTHS:
            sample = screen.search(leg, w, available)
            if not sample:
                continue
            d, fields, win = sample
            item.update(width=w, surface=d, window=win)
            for face, field in fields.items():
                screen.reserve[face].append(field)
            break
        result[key] = item
    return result


if __name__ == "__main__":
    result = variant(".")
    Path("windows.json").write_text(json.dumps(result, indent=2) + "\n")
    print("cross-face width samples", [(k, r["width"]) for k, r in result.items()])
