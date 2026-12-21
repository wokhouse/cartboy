"""Compare local-fabrication counterexamples with the actual 2c.12 plots.
Coordinates in mm from front top left; no CAD edits. Not an all-pairs factory signoff.
"""

import math
from pathlib import Path

import shapely as sh
from films import read_plot
from shapely import LineString, Point, Polygon, box


def measure(data):
    def plot(layer):
        pos, neg, _, _ = read_plot(Path("svg") / ("Pocket-" + layer + "_Cu.svg"))
        return sh.union_all(pos).difference(sh.union_all(neg))

    def pads(ref):
        for pad in data["sites"][ref]["pads"]:
            yield pad["pin"], sh.union_all([Polygon(p[0], p[1:]) for p in pad["poly"]])

    def lands(r):
        return sh.union_all([p for k, p in pads(r)])

    top, back, i1, i2 = map(plot, ("F", "B", "In1", "In2"))
    # 05-process §10: filled channel, no second lip on the diagonal and
    # RN111.2 enters the land rather than skirting its right-hand opening.
    assert top.covers(LineString([(10.16, 7.34), (10.34, 7.34)]))
    hit = top.intersection(LineString([(8.45, 11.4205), (8.85, 11.8205)]))
    assert hit.geom_type == "LineString" and abs(hit.length - 0.24) < 0.002
    assert back.covers(LineString([(17.36, 34.94), (17.36, 35.08)]))
    assert back.disjoint(LineString([(17.58, 35.04), (17.70, 35.04)]))
    assert all(
        min(x, y, 34.5 - u, 56.733333 - v, 36.85 - v) > 2.5
        for r in ["C13", "C14", "R9", "R10"]
        for x, y, u, v in [data["sites"][r]["court"]]
    )
    spacing = {
        r: round(lands("U1").distance(lands(r)), 5) for r in ["C13", "C14", "R9", "R10"]
    }
    # Pressure sensor: separate annular print sectors rather than their anchor count.
    ink = read_plot(Path("svg/Pocket-B_Paste.svg"))[2]
    port = Point(17.25, 53.4)
    sectors = [p for p in ink if p.distance(port) < 0.6]
    assert len(sectors) == 4 and all(
        0.183 < p.area < 0.185 and p.distance(port) > 0.475 for p in sectors
    )
    result = {
        "U104_annular_paste_mm2": round(sum(p.area for p in sectors), 6),
        "U104_min_paste_to_bore_mm": round(
            min(p.distance(port) for p in sectors) - 0.25, 6
        ),
        "U1_nearest_land_mm": spacing,
    }
    center = Point(7.77, 13.44)
    # Continuity at the transition. Use the plated ground annulus on both inner layers.
    for layer, foil, z in [("In1", i1, 0), ("In2", i2, 1)]:
        (g,) = [p for p in sh.get_parts(foil) if p.covers(center)]
        local = g.intersection(box(4, 10, 8.5, 14)).buffer(-0.05)
        (common,) = [p for p in sh.get_parts(local) if p.covers(center)]
        margins = {}
        for n in ["LINK_P", "LINK_N", "USB_P", "USB_N", "USB_DM", "USB_DP"]:
            pts = [
                LineString([a, b])
                for name, l, w, a, b in data["tracks"]
                if l == z and n == name
            ]
            if not pts:
                continue
            ls = sh.union_all(pts)
            if n.startswith("LINK"):
                (hole,) = [
                    Point(a)
                    for name, l, w, a, b in data["tracks"]
                    if n == name and l == 4
                ]
                ls = ls.difference(hole.buffer(0.65, quad_segs=64))
                assert common.intersection(ls).length > 0.1
            assert g.buffer(-0.05).covers(ls.buffer(0.09, quad_segs=40)), n
            margins[n] = round(ls.distance(g.boundary) - 0.09, 5)
        result[layer + "_trace_edge_margin_beyond_0.65_mm_exits"] = margins
        if layer == "In2":
            result["U4_pad_outside_In2_ground_mm2"] = {
                i: round(p.difference(g).area, 6)
                for i, p in pads("U4")
                if i in ("3", "4")
            }
            assert result["U4_pad_outside_In2_ground_mm2"] == {"3": 0, "4": 0}
        else:
            pins = [
                (3.89, 19.84),
                (4.51, 19.84),
                (10.70, 19.44),
                (12, 24.4),
                (12.8, 24.4),
                (3, 13.4),
                (3, 14.2),
                (8.53, 3.5),
                (9.32, 3.5),
                (7.55, 13.44),
                (4.85, 8.65),
                (2.4, 9.2),
                (3.2, 9.2),
            ]
            assert set(pins + [(10.7, 2.05)]) <= {
                tuple(p) for n, l, w, p, q in data["tracks"] if n == "GND" and l == 4
            }
            for y, points in [(11, pins[:7]), (2, pins), (1, pins + [(10.7, 2.05)])]:
                clip = g.intersection(box(1, y, 14.25, 26)).buffer(-0.05)
                assert any(
                    all(piece.covers(Point(x + 0.22, b)) for x, b in points)
                    for piece in sh.get_parts(clip)
                )
                result["local_returns_y" + str(y)] = len(points)
    # Screen the changed game branch only. No credit for adjacent plane, vias,
    # connector, contacts, barrel spreading, common return or switch resistance.
    lengths = {}
    for width in (2, 1.24):
        lengths[width] = sum(
            math.dist(p, q)
            for n, z, w, p, q in data["tracks"]
            if n == "PACK" and z == 2 and w == width
        )
    squares = sum(L / w for w, L in lengths.items())
    r = squares * 1.724e-8 / 15.2e-6
    load = 0.590 * 3.3 / (0.75 * 3.2)
    result["game_branch_strip_screen_20C"] = {
        "lengths_mm_by_width": {str(k): round(v, 4) for k, v in lengths.items()},
        "mOhm": round(r * 1e3, 3),
        "example_mV": round(load * r * 1e3, 3),
        "example_mW": round(load**2 * r * 1e3, 3),
    }
    return result
