"""Hole, annulus, slot and service geometries in physical front view."""

from pathlib import Path
import json, sys, math, csv, collections

sys.path.insert(0, sys.argv[2])
import foil
from shapely import Point

b = json.loads(Path("saved-pads.json").read_text())["pads"]
xs = [p[7][0] for p in b if p[0].startswith("J2.") and p[0][3:].isdigit()]
assert len(xs) == 30 and (min(xs) + max(xs)) / 2 == 17.25
npth = foil.holes(False)
center = Point(15.7, 52.81)
(hole,) = [q for q in npth if q[0].distance(center) == 0]
assert hole[1] == 0.5 and center.distance(hole[2]) < 1e-7
# Drill pilot: use the measured aperture, don't infer the port from a symbol.
checks = {}
for layer in foil.layers:
    polygons = foil.plot(layer)[0]
    clearance = polygons.distance(center) - hole[1] / 2
    assert clearance > 0.249, (layer, clearance)
    checks[layer] = round(clearance, 6)
from shapely import get_parts

paste = foil.plot("B", "Paste")[0]
sectors = [s for s in get_parts(paste) if s.distance(center) < 0.73]
assert len(sectors) == 4
arc = []
for p in sectors:
    x, y = p.centroid.coords[0]
    arc.append(
        [
            round(math.degrees(math.atan2(y - 52.81, x - 15.7)) % 360, 4) % 360,
            round(p.area, 7),
        ]
    )
assert len({int((a + 1e-3) // 90) for a, z in arc}) == 4, arc
# Raw service test pads remain exposed. They must not receive paste.
service = []
for l in "FB":
    mask, stencil = map(lambda r: foil.plot(l, r)[0], ("Mask", "Paste"))
    for key, n, s, bb, *q in b:
        if not key.startswith("TP") or l != s:
            continue
        site = Point(q[-1])
        assert mask.covers(site) and not stencil.covers(site), key
        service.append(key)
assert len(service) == 17, service
rows = lambda f: list(csv.DictReader(open(f)))
process = dict(
    short_dimension=len(rows("pad-review.csv")),
    nominal_under_1=sum(float(r["height_mm"]) < 1 for r in rows("legend.csv")),
    ink_under_1=sum(float(r["ink_span_mm"]) < 1 for r in rows("legend.csv")),
    ink_under_40mil=sum(float(r["ink_span_mm"]) < 1.016 for r in rows("legend.csv")),
    edge=collections.Counter(
        r["side"] for r in rows("outside.csv") if r["check"] == "review"
    ),
    narrow_excluding_extension=sum(
        r["note"] == "review" for r in rows("pad-review.csv")
    ),
)
res = dict(
    nonplated=len(npth),
    service=sorted(service),
    slot_axis_mm=100 + sum(xs) / len(xs),
    bore_mm=hole[1],
    foil_from_rim_mm=checks,
    sectors=sorted(arc),
    process=process,
)
print(res)
Path("physical.json").write_text(json.dumps(res, indent=2, sort_keys=True) + "\n")
