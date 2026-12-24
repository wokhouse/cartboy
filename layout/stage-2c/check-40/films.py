"""Replay the original CAM measurements using this board's own legend and fixture land."""

import sys
from pathlib import Path

base = Path(sys.argv[1]) / "review-39-preflight/results"
sys.path.insert(0, str(base))
path = base / "audit.py"
source = path.read_text()
end = "# compare past rule profile"
assert source.count(end) == 1
source = source.split(end)[0]
for orig, new in [
    ('stage / "check-39/results/key.csv"', '"key.csv"'),
    ("len(near) == 18", "len(near) == 17"),
    (
        "for b in tps if b[1]",
        'for b in tps+[("G-seat","GND","F",(1.86,37.65))] if b[1]',
    ),
    ("nearest_ground_TP", "nearest_ground_contact"),
]:
    assert source.count(orig) == 1
    source = source.replace(orig, new)
exec(compile(source, str(path), "exec"))
assert not single and min(minother)[0] >= 0.11
assert all(slot(d, a.length)[1] for h, d, a in ph if d > 0.4)
assert not any(r[1] == "C113" for r in near)
assert all(
    m.distance(outline.boundary) >= 0.50 and m.distance(slotmetal) >= 0.50
    for m in g.metal.values()
)

# Validate both sides independently of the fixture declaration. The two 0.55 mm
# circular pen arcs sweep the full 1.10 mm diameter window in the negative mask.
from pathlib import Path

from shapely import Point, box, get_parts


def stable_plot(p):
    return [
        s.replace(",2c.39*%", ",2c.40*%") if s.startswith("%TF.ProjectId,") else s
        for s in Path(p).read_text().splitlines()
        if not s.startswith(
            (
                "%TF.CreationDate,",
                "G04 Created by KiCad",
                "; DRILL file KiCad",
                "; #@! TF.CreationDate,",
            )
        )
    ]


for name in ["films/Pocket-Edge_Cuts.gm1", "drills/Pocket-NPTH.drl"]:
    assert stable_plot(name) == stable_plot("../base/" + name)

mask = Path("films/Pocket-F_Mask.gts").read_text()
assert "%ADD10C,0.550000*%" in mask and "%TF.FilePolarity,Negative*%" in mask
assert (
    """D10*
X102135000Y-72650000D02*
G75*
G02*
X101585000Y-72650000I-275000J0D01*
G01*
X101585000Y-72650000D02*
G75*
G02*
X102135000Y-72650000I275000J0D01*
G01*"""
    in mask
)
seat = Point(1.86, 37.65)
(cutout,) = [q for q in get_parts(foil.plot("F", "Mask")[0]) if q.contains(seat)]
assert metal["F"]["GND"].covers(cutout.buffer(0.08))
assert len(mount) == 8 and min(m[8] for m in mount) > 0
assert all(q[10] and q[12] for q in bp)
assert not any(ref == "C113" for _, ref, *_ in near)
assert (
    all(s[0] >= 0.09 for s in close)
    and not any(s[6] == "TT" for s in close)
    and not drilled
    and not overlaps
)

# Compare the plotted mask and stencil, not rectangular pad estimates. Check the
# moved lands are complete and all other changes are confined to the fixture.
for face, board_path in [("F", Path(".")), ("B", Path("../base"))]:
    alt = Path("../base") if face == "F" else Path(".")
    centers = [
        Point(*p[-1])
        for p in load(board_path / "saved-pads.json")["pads"]
        if p[0] in ("C113.1", "C113.2")
    ]
    for suffix in ("Mask", "Paste"):

        def film(d, face=face, suffix=suffix):
            return union_all(
                foil.read_plot(d / "svg" / ("Pocket-" + face + "_" + suffix + ".svg"))[
                    0
                ]
            )

        existing, other = film(board_path), film(alt)
        moved = [
            shape
            for shape in get_parts(existing)
            if any(shape.contains(pt) for pt in centers)
        ]
        assert len(moved) == 2
        if face == "F":
            assert all(g.metal["F"].covers(shape.buffer(-0.002)) for shape in moved)
            if suffix == "Mask":
                moved.append(cutout)
        assert (
            existing.difference(union_all(moved)).symmetric_difference(other).area
            < 1e-6
        )

# Supply and return must survive locally, even after 50 microns of erosion.
for net, pin, other, via_xy in [
    ("SYS", "C113.1", "U106.5", (5.9, 7.25)),
    ("GND", "C113.2", "U106.3", (7.47, 8.10)),
]:
    region = box(5.4, 5.15, 8.6, 8.6)
    q = foil.Graph(
        {
            l: met[net].intersection(region).buffer(-0.05)
            for l, met in metal.items()
            if l in ("F", "B")
        }
    )
    (barrel,) = [
        (h.buffer(0.065), d, c) for h, d, c in ph if c.distance(Point(via_xy)) < 1e-5
    ]
    (a,) = q.locate("F", Point(P[pin][-1]))
    (b,) = q.locate("B", Point(P[other][-1]))
    assert q.root(a) != q.root(b)
    q.stitch([barrel])
    assert q.root(a) == q.root(b), net
print("C113 both legs pass the 50 um inset on F/B with one named barrel per path.")
