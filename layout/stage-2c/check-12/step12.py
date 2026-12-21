"""Buy no parts: this checks the named illustration solids at the board datum."""

import csv
import json
import math
import re
from collections import Counter
from pathlib import Path

import cadquery as c

item = Path("Pocket-2c12-review.step")
s = item.read_text()
d = json.loads(Path("native.json").read_text())["sites"]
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
for x, y in ((5.4, -37.75), (29.4, -37.75), (16, -36.55), (16, -39)):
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

bare = c.importers.importStep("Pocket-2c12-bare.step").val()
match(bare, "bare", (0, -56.733333, 0, 34.5, 0, 1.51))
assert len(bare.Solids()) == len(a[-1].Solids()) == 1
for substrate in (a[-1], bare):
    assert substrate.isValid()
    for k in ("H1", "H2", "H3", "H4", "U104"):
        ((xy, _, dia),) = d[k]["holes"]
        x, y = xy
        for t in range(24):
            co, si = math.cos(t * math.pi / 12), math.sin(t * math.pi / 12)
            for dr, want in [(-0.01, False), (0.01, True)]:
                assert (
                    substrate.isInside(
                        (x + (dia / 2 + dr) * co, -y + (dia / 2 + dr) * si, 0.755)
                    )
                    == want
                ), (k, dr, t)
        assert not substrate.isInside((x, -y, 0.755))
    for xy in [(6.85, 37.75), (27.65, 37.75), (17.25, 37.75)]:
        assert not substrate.isInside((xy[0], -xy[1], 0.755))
    assert not substrate.isInside((0.1, -0.1, 0.755)) and substrate.isInside(
        (0.55, -0.55, 0.755)
    )
can = a[parts.index("U104")]
assert any(
    f.geomType() == "CYLINDER"
    and f.Area() > 1
    and math.dist(f.Center().toTuple()[:2], (17.25, -52.22)) < 1e-5
    for f in can.Faces()
)
# Hardware is deliberately a separate, optional overlay. Do not put inserts on the assembly list.
import sys

layout = c.Assembly(name="Pocket_mount_gauges")


def cylinder(x, y, z, r, h, bore=None):
    w = c.Workplane("XY", origin=(x, -y, z)).circle(r)
    if bore:
        w = w.circle(bore)
    return w.extrude(h).val()


expected = []
for k in ("H1", "H2", "H3", "H4"):
    x, y = d[k]["xy"]
    screw = cylinder(x, y, 1.595, 2.75, 2).fuse(cylinder(x, y, 1.595 - 6, 1.5, 6))
    spacer = cylinder(x, y, -1.885, 2.65, 1.80, 1.70)
    boss = cylinder(x, y, -6.935, 3.70, 5.05).cut(cylinder(x, y, -6.135, 2.0, 4.50))
    for ob, what, paint in [
        (screw, "head_shank", "goldenrod"),
        (spacer, "insulator", "ivory"),
        (boss, "insert_seat", "teal"),
    ]:
        assert ob.isValid()
        layout.add(ob, name=k + "_" + what, color=c.Color(paint))
        expected.append(ob)
if "--make" in sys.argv:
    layout.export("Pocket-2c12-mounts.step")
aux = c.importers.importStep("Pocket-2c12-mounts.step").val()
assert len(aux.Solids()) == 12
for i, (shape, e) in enumerate(zip(aux.Solids(), expected, strict=True)):
    match(shape, i, box(e))
    assert abs(shape.Volume() - e.Volume()) < 1e-5
    for j, other in enumerate(aux.Solids()[:i]):
        if i // 3 != j // 3:
            continue
        assert shape.intersect(other).Volume() < 1e-7
    # Axial stack separated from every part by solids, not just a drawing of the head.
    for comp in a:
        sa, sb = shape.BoundingBox(), comp.BoundingBox()
        if (
            sa.xmin > sb.xmax
            or sa.xmax < sb.xmin
            or sa.ymin > sb.ymax
            or sa.ymax < sb.ymin
            or sa.zmax < sb.zmin
            or sa.zmin > sb.zmax
        ):
            continue
        assert shape.intersect(comp).Volume() < 1e-6, (i, box(comp))
print(
    "Bare and populated STEP bores checked, 12 registered gauge solids; nominal overlap checks pass."
)
