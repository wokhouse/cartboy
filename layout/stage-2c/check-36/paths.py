"""Verify the cutoff, clear apertures and local returns on the drilled copper. No repour."""

import sys

sys.path.insert(0, sys.argv[2])
from pathlib import Path

import shapely as sh
from foil import Graph, board, load, read_plot, write
from shapely import Point, box, union_all

pads = load("saved-pads.json")["pads"]
routes = load("routes.json")
g, ph, nh = board()
assert g.circuits(pads) == ({}, [])
info = load("screen.json")
checks = {}
assert all(v >= 0.25 for v in info["windows"].values())
assert len(info["usb"]) == 8 and all(
    r["min_clearance_mm"] >= 0.05 and r["outside_mm2"] == r["stress_mm2"] == 0
    for r in info["usb"].values()
)
assert all(
    r["common"] == 0 and r["overlap_mm2"] == 0 for r in info["centerline_mm"].values()
)
via = {tuple(p[0]): n for n, l, w, p in routes if l == "V"}
lanes = [box(30.94, 41.89, 34.5, 45.39), box(30.94, 45.5, 34.5, 49.0)]
seal = box(12.275, 48.345, 19.125, 56.095)
assert all(v.distance(Point(pt)) > 0.30 for v in [*lanes, seal] for pt in via)
assert all(min(Point(pt).distance(a) for pt in via) > 0.30 for a in lanes)
checks["minimum_via_copper_gap_mm"] = {
    key: round(min(Point(pt).distance(a) - 0.30 for pt in via), 6)
    for key, a in zip(["P102_lane", "P101_lane", "flange"], [*lanes, seal])
}
# True printed contact to copper, before any paste filling or mask assumptions.
for side in ["F", "B"]:
    copper = g.metal[side]
    paste = union_all(read_plot(Path(f"svg/Pocket-{side}_Paste.svg"))[0])
    mask = union_all(read_plot(Path(f"svg/Pocket-{side}_Mask.svg"))[0])
    bore = union_all([h for h, d, c in ph if d in (0.15, 0.3)])
    checks[side] = {
        "paste_regions": len(sh.get_parts(paste)),
        "printed_mm2": round(paste.area, 6),
        "printed_on_contact_mm2": round(
            paste.intersection(copper).intersection(mask).area, 6
        ),
    }
    if side == "B":
        for r, lane in zip(["P102", "P101"], lanes):
            assert not paste.intersects(lane)
            exposed = copper.intersection(mask).intersection(lane)
            assert exposed.area > 6.9 and len(sh.get_parts(exposed)) == 1
            checks[r] = {
                "edge_mm": round(34.5 - exposed.bounds[2], 6),
                "open_mm2": round(exposed.area, 6),
            }
            assert checks[r]["edge_mm"] == 0.83


# All plated barrels in the small windows used here must terminate on real annular copper.
def local(label, region, refs, n="GND", pull=0.05):
    r = box(*region)
    q = Graph(
        {k: v.intersection(r).buffer(-pull, quad_segs=8) for k, v in g.metal.items()}
    )
    h = [(d.buffer(pull + 0.015), dia, pt) for d, dia, pt in ph if r.contains(pt)]
    q.stitch(h)
    groups = []
    for ref in refs.split():
        row = next(a for a in pads if a[0] == ref and a[1] == n)
        _key, _n0, s, _b, _c, _ex, _dr, pt = row
        t = q.locate(s, Point(pt))
        assert len(t) == 1, (ref, pt, t)
        groups.append(q.root(t[0]))
    good = len(set(groups)) == 1
    pts = [list(pt) for pt, z in via.items() if z == n and r.contains(Point(pt))]
    checks[label] = {
        "box": region,
        "refs": refs,
        "net": n,
        "pullback": pull,
        "connected": good,
        "vias": pts,
    }
    print(label, good, len(pts))
    return good


assert local("cart_returns", (20, 42, 34, 53), "J102.2 C101.2 U101.4 C102.2 P102.1")
assert local(
    "cart_input", (22, 42, 28, 52.5), "J102.1 U120.1 U120.2 U120.4 C119.1", "PACK"
)
assert local("isolated", (22, 42, 28, 52.5), "U120.7 U120.8 C101.1 U101.6", "PROTECTED")
assert local("cart_out", (25, 45, 34, 49), "L101.2 C102.1 P101.1", "OUT")
assert local("cart_return_spread", (26, 42, 34, 45.3), "U101.4 C102.2 P102.1")
assert local("game", (1, 39, 16, 53.3), "R18.2 U2.15 C19.2 C21.2 C23.2")
assert local("core", (12, 10.1, 20.5, 22.6), "U1.47 U1.61 C3.2 C5.2")
assert local("supply", (5.45, 2.04, 9.4, 8.75), "U106.3 U106.9 U106.11 C114.2")
# Width of the uninterrupted straight strips on the actual drilled rear foil, not land area or whole-net length.
assert via[29.95, 45.84] == "OUT"
for net, y0, y1 in [("OUT", 45.99, 47.91), ("GND", 43.01, 44.93)]:
    strip = box(29.185, y0, 32.42, y1)
    actual = g.metal["B"]
    missing = strip.difference(actual).area
    assert missing < 0.000001, (net, missing)
    checks[net + "_contact"] = {
        "straight_mm": 3.235,
        "continuous_mm": round(y1 - y0, 5),
    }
assert box(29.185, 45.95, 32.42, 47.91).difference(g.metal["B"]).area > 0.0001
# Mutate the plotted metal only: disconnect all three protected barrels, then
# insert a short from the load to its return. Never modify a CAD file.
open_test = Graph(g.metal)
open_test.stitch(
    [
        (h, d, c)
        for h, d, c in ph
        if c.geom_type != "Point" or via[round(c.x, 5), round(c.y, 5)] != "PROTECTED"
    ]
)
opens, shorts = open_test.circuits(pads)
assert set(opens) == {"PROTECTED"} and not shorts, (opens, shorts)
bridge = dict(g.metal)
bridge["B"] = bridge["B"].union(box(32, 43.5, 32.3, 47.5))
short_test = Graph(bridge)
short_test.stitch(ph)
opens, shorts = short_test.circuits(pads)
assert shorts == [["GND", "OUT"]] and not opens, (opens, shorts)
checks["detected_faults"] = ["PROTECTED barrel cut", "GND OUT short"]
for name, win, ps in [
    ("guard", (15, 38.7, 25, 47), "U118.3 U118.21 C117.2"),
    ("charger", (8, 26, 17, 35), "U105.5 U105.11"),
    # Original x=24 excludes the new pad center (24.60); extend by the
    # 2.82 mm shift, keeping the same right-hand allowance and y limit.
    ("clamp_ground", (0.5, 39, 26.82, 52), "Q103.2 Q101.5 J102.2"),
    ("guard_pack", (9, 38.7, 26, 53), "C117.2 J102.2"),
    ("G25", (4, 7, 10, 14), "C29.2 U5.2"),
]:
    for d in (0.0, 0.05):
        local(name + "_" + str(d), win, ps, pull=d)
# A 50-um test can wrap into near-by isolated shapes: this is a local geometry screen, not a wall substitute.
write("paths36.json", checks)
