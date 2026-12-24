"""Read actual nominal package bounds, service pads, and silk objects in board coordinates."""

import csv
import json
import sys
from pathlib import Path

import pcbnew as k

if not hasattr(k.SwigPyIterator, "next"):
    k.SwigPyIterator.next = k.SwigPyIterator.__next__
dir = Path(sys.argv[1]).resolve()
b = k.LoadBoard(str(dir / "Pocket.kicad_pcb"))


def xy(p):
    return [round(j / 1e6 - o, 6) for j, o in zip(p, (100, 35))]


parts = {r["ref"]: r for r in csv.DictReader((dir / "parts.csv").open())}
assert len(parts) == 162
for f in b.GetFootprints():
    r = f.GetReference()
    side = "B" if f.IsFlipped() else "F"
    if r.startswith("H"):
        continue
    d = parts[r]
    d.update(side=side, xy=xy(f.GetPosition()), angle=f.GetOrientationDegrees())
    d["models"] = [Path(m.m_Filename).name for m in f.Models()]
    d["pads"] = [
        [p.GetNumber(), *xy(p.GetPosition()), p.GetNetname()]
        for p in f.Pads()
        if p.GetNumber()
    ]
    pts = []
    for g in f.GraphicalItems():
        if g.Type() != k.PCB_SHAPE_T or not g.GetLayerName().endswith(".Fab"):
            continue
        pts += (
            list(g.GetPolyPoints())
            if g.GetShape() == k.SHAPE_T_POLY
            else [g.GetStart(), g.GetEnd()]
        )
    if pts:
        pts = list(zip(*[xy(p) for p in pts]))
        d["body"] = [min(pts[0]), min(pts[1]), max(pts[0]), max(pts[1])]
    # J2's floating pin-one triangle and J5's off-board card guide are not packages.
    if r == "J2":
        d["body"][1] = 17.285
    if r == "J5":
        d["body"][1] = 1.75
    assert bool(pts) == (d["fit"] == "fit"), r
texts = []
lines = []
circles = []
for t in b.GetDrawings():
    if t.GetLayer() not in (k.F_SilkS, k.B_SilkS):
        continue
    s = t.GetLayerName()[0]
    g = t.GetParentGroup()
    role = g.GetName().split(" /")[0] if g else ""
    if t.Type() == k.PCB_TEXT_T:
        texts.append(
            [
                s,
                role,
                t.GetText(),
                *xy(t.GetPosition()),
                t.GetTextWidth() / 1e6,
                t.GetTextHeight() / 1e6,
                t.GetTextThickness() / 1e6,
                t.GetTextAngleDegrees(),
                t.IsMirrored(),
            ]
        )
    elif t.GetShape() == k.SHAPE_T_CIRCLE:
        circles.append([s, *xy(t.GetCenter()), t.GetRadius() / 1e6, t.GetWidth() / 1e6])
    else:
        assert t.GetShape() == k.SHAPE_T_SEGMENT
        lines.append([s, role, *xy(t.GetStart()), *xy(t.GetEnd()), t.GetWidth() / 1e6])
assert circles == [["F", 15.7, 52.81, 1.955, 0.17]]
assert all("xy" in r for r in parts.values()) and len(lines) + len(texts) > 0
(dir / "scene.json").write_text(
    json.dumps(
        {"parts": parts, "txt": texts, "lines": lines, "circles": circles},
        indent=1,
        sort_keys=True,
    )
)
