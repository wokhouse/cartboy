"""Economic geometry checks, including the deviations from TI's example copper."""

import itertools
import math

from shapely import Point

from films import read_plot


def screen(root, mech, outline, bynet):
    paste = read_plot(root / "Minimum-F_Paste.svg")[0]
    mask = read_plot(root / "Minimum-F_Mask.svg")[0]

    def dims(shapes, xy):
        (g,) = [item for item in shapes if item.covers(Point(xy))]
        x, y, u, v = g.bounds
        return [round(u - x, 4), round(v - y, 4)]

    # Anchor dimensions would confuse U4's 0.18 anchor with its copper ring.
    affected = []
    for ref, r in mech.items():
        for no, xy, wh in r["pads"]:
            if (ref, no) == ("U4", "4"):
                # KiCad tessellates the round mask. Check its span within 0.01 mm.
                assert all(abs(v - 1.45) < 0.01 for v in dims(mask, xy))
                assert not bynet["F"]["/0"].covers(Point(xy[0], xy[1] + 0.6))
                continue
            assert min(wh) >= 0.25, (ref, no, wh)
            if ref == "U1" and no in ("4", "5", "6"):
                assert dims(mask, xy) == [1, 0.25] and dims(paste, xy) == [1, 0.20]
            elif ref == "U5" and no != "11":
                assert dims(mask, xy) == [0.25, 0.5] and dims(paste, xy) == [0.20, 0.5]
            else:
                continue
            affected.append(ref + "." + no)
    assert len(affected) == 13
    for ref, dy, wh in [
        ("U5", 0, [1.38, 0.85]),
        ("U6", 0.55, [1.13, 0.89]),
        ("U7", 0.45, [0.9, 0.7]),
    ]:
        x, y = mech[ref]["at"]
        for offset in {dy, -dy}:
            assert dims(paste, (x, y + offset)) == wh
    # 40 mil model around leadless packages, applied to every fitted neighbour.
    nearest = {}
    for r in ["U1", "U5", "U6", "U7"]:
        d, other = min(
            (outline[r].distance(q), t) for t, q in outline.items() if t != r
        )
        assert d >= 1.016, (r, other, d)
        nearest[r] = [round(d, 4), other]
    # Keep the manufacturer's 0.15 mm service floor local to the DLH row.
    for layer, nets in bynet.items():
        for a, b in itertools.combinations(nets.values(), 2):
            assert a.distance(b) >= 0.1499
            if a.distance(b) < 0.1599:
                from shapely import shortest_line

                assert layer == "F" and shortest_line(a, b).within(
                    outline["U5"].buffer(0.1)
                )
    rows = {int(n): xy for n, xy, wh in mech["U5"]["pads"]}
    for i in [1, 2, 3, 4, 6, 7, 8, 9]:
        assert abs(math.dist(rows[i], rows[i + 1]) - 0.4) < 1e-6
    return {
        "leadless_neighbours_mm": nearest,
        "economic_copper_paste_delta": sorted(affected),
    }
