"""Buy no parts: this checks the named illustration solids at the board datum."""

import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

import cadquery as c

item = Path("Pocket-2c05-review.step")
s = item.read_text()
d = json.loads(Path("readback.json").read_text())["sites"]
parts = re.findall(
    r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\(\s*'[^']*',\s*'([^']*)',\s*'[^']*',\s*#5,", s
)
wanted = Counter(r for r, t in d.items() if t["model"])
assert (
    Counter(parts[:-1]) == wanted and len(parts) == 119 and parts[-1].startswith("=>")
)
v = c.importers.importStep(str(item)).val()
a = list(v)
assert len(a) == 119
models = {
    r["model"]: r for r in csv.DictReader(Path("models.csv").read_text().splitlines())
}


def box(s):
    t = s.BoundingBox()
    return t.xmin, t.ymin, t.zmin, t.xmax, t.ymax, t.zmax


def match(s, ref, goal):
    b = box(s)
    assert max(abs(x - y) for x, y in zip(b, goal)) < 0.001, (ref, b, goal)


match(a[-1], "board core", (0, -56.733333, 0, 34.5, 0, 1.51))
for y in (-37.1, -37.75, -38.4):
    for x in (8.6, 14, 20, 28):
        assert not a[-1].isInside((x, y, 0.75)), (x, y)
for x, y in ((7, -37.75), (29.4, -37.75), (16, -36.55), (16, -39)):
    assert a[-1].isInside((x, y, 0.75)), (x, y)
match(v, "all", (-0.50, -56.733333, -4.785, 35.18, 0, 4.095))
for r, node in zip(parts[:-1], a[:-1], strict=True):
    f = d[r]
    x, y = f["xy"]
    sign = 1 if f["face"] == "F" else -1
    z = 1.595 if sign == 1 else -0.085
    t = math.radians(f["deg"])
    co, si = math.cos(t), math.sin(t)
    obj = models[f["model"]]
    corners = []
    for suf, h in [("min", "bottom"), ("max", "top")]:
        dx = float(obj["x" + suf])
        dy = float(obj["y" + suf]) * sign
        corners.append(
            (x + dx * co + dy * si, -y + dx * si - dy * co, z + sign * float(obj[h]))
        )
    match(node, r, tuple(fn(g) for fn in (min, max) for g in zip(*corners)))
print("STEP: 118 named models and board checked in mm. No case or external parts.")
