"""Re-use checked 2c.12 solid limits only where transforms and STEP inputs are identical."""

import csv
import json
import sys
from pathlib import Path

from shapely import LineString, box

base = Path(sys.argv[1])
rows = list(csv.DictReader((base / "envelopes.csv").open()))
assert len(rows) == 118
p = next(t for t in rows if t["ref"] == "L102")
q = json.loads(Path("scan.json").read_text())["parts"]["L102"]
assert q["xy"] == [11.22, 52.35] and q["rot"] == 90
outline = box(1.2, 1.2, 33.3, 55.533333).buffer(1.2, quad_segs=128)
slot = LineString([(6.85, 37.75), (27.65, 37.75)]).buffer(0.9)
a = box(7.72, 49.05, 14.72, 55.65)
p.update(
    x_min="7.72",
    x_max="14.72",
    y_min="49.05",
    y_max="55.65",
    model_height="3.0",
    outer_gap_zero_if_overhang=round(a.distance(outline.boundary), 5),
    slot_gap=round(a.distance(slot), 5),
)
others = [
    (box(*[float(t[k]) for k in ("x_min", "y_min", "x_max", "y_max")]), t["ref"])
    for t in rows
    if t["face"] == "B" and t != p
]
for t, which in [(a, "nominal"), (box(7.57, 48.95, 14.87, 55.75), "maximum centered")]:
    d = min((t.distance(b), r) for b, r in others)
    assert d[0] > 0 and outline.contains(t)
    print(
        "L102",
        which,
        tuple(t.bounds),
        "neighbor",
        round(d[0], 4),
        d[1],
        "edge",
        round(t.distance(outline.boundary), 4),
    )
with open("envelopes.csv", "w") as out:
    w = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
