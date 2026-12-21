"""Gauge the reference connector seat separately from assembly and from the stencil."""

import csv
import json
import math
import sys
from itertools import product
from pathlib import Path

import flex
from shapely import LineString, box

if not __debug__:
    raise SystemExit("requires normal Python")
root = Path(sys.argv[1])
raw = json.loads(Path("native.json").read_text())
sites = raw["sites"]
slot = flex.checkslot(raw)
J = sites["J2"]
assert J["deg"] % 360 == 180 and J["face"] == "B"
pads = {p["pin"]: p["pos"] for p in J["pads"]}
for i in range(30):
    assert pads[str(i + 1)] == [24.5 - 0.50 * i, 16.735]
ref = json.loads((root / "readback.json").read_text())
assert len(ref["sites"]) == len(sites)
# EDC3-150229-11, sheet 1. Case reference projects 4.4 to the tip;
# the mouth is 3.4 from the same stop. These are not tolerance guarantees.
original = ref["sites"]["J2"]["xy"][1]
seat = J["xy"][1]
assert math.isclose(seat - original, 1.035)
with open(root / "models.csv") as f:
    heights = {r["model"]: float(r["top"]) for r in csv.DictReader(f)}
blocks = []
near = set()
edge = set()
for ref, t in sites.items():
    x, y, u, v = t["court"]
    h = heights.get(t["model"], 0.0)
    if (
        t["face"] == "B"
        and ref != "J2"
        and u >= 8.9
        and x <= 26.10
        and v > 21.9
        and y < 38.65
    ):
        blocks.append((ref, box(y, 0, v, h)))
    if t["fit"] == "fit":
        if min(x, y, 34.5 - u, 56.733333 - v) < 2.5:
            edge.add(ref)
        if slot.distance(box(x, y, u, v)) < 2.5:
            near.add(ref)
assert len(blocks) == 10
cases = list(
    product(
        (27.65, 28.25),
        (35.55, 35.75),
        (3.05, 3.45),
        (0.80, 0.90),
        (-0.05, 0.05),
        (1.55, 1.65),
    )
)
# The previous section's equation used 18.585 as stop. Evaluate the sign
# even when no physical front straight exists in the original placement.
first = []
new = []
for L, y, z, h, eps, t in cases:
    station, a, b, _ = flex.solve(L, y, z, h, eps, t)
    for target, ls in [(original, first), (seat, new)]:
        delta = (target - 18.585) / 2
        crossing = station + delta
        ls.append((a + delta, min(crossing - 36.85, 38.65 - crossing) - 0.165))


def compare(table):
    return {
        "corners": len(table),
        "failed": sum(min(a, b) <= 0 for a, b in table),
        "shortest_front": min(t[0] for t in table),
        "rim": min(t[1] for t in table),
    }


def sweep(stroke):
    worst = []
    band = []
    bad = 0
    for L, y, z, h, eps, t in cases:
        for i in range(15):
            lift = stroke * i / 14
            x, a, _b, points = flex.solve(L, y, z + lift, h, eps + lift, t)
            sample = LineString(points)
            gap = min((sample.distance(ob) - 0.1651, r) for r, ob in blocks)
            bad += gap[0] <= 0
            worst.append(gap)
            station = a + 1.5 * math.pi / 2 + z + lift - 1.5
            band.extend([station, station + t])
            assert slot.contains(box(8.9, x - 0.165, 26.1, x + 0.165))
    return {
        "travel": stroke,
        "sampled": len(worst),
        "interference": bad,
        "obstacle": min(worst)[1],
        "gap": min(worst)[0],
        "shoulder": [min(band), max(band)],
        "fixed_panel_rim": 38.65
        - flex.solve(27.95, 35.65, 3.25, 0.85, stroke, 1.60)[0]
        - 0.165,
    }


out = {
    "reference_tip_y": seat,
    "original": compare(first),
    "routed": compare(new),
    "stroke_cases": [sweep(x) for x in (3.4, 3.5, 4.4)],
    "outer_courtyards": sorted(edge),
    "slot_courtyards": sorted(near),
    "distinct_near_edges": len(edge | near),
}
assert out["original"]["failed"] == 22 and out["routed"]["failed"] == 0
assert out["stroke_cases"][0]["gap"] > 0.1 and out["stroke_cases"][2]["gap"] < 0
Path("seat.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
