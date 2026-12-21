"""Materialize the frozen geometry tests with this revision's changed inputs only."""

import sys
from pathlib import Path

h = Path(sys.argv[1]).resolve()
prior = h / "check-12"
for src in (
    "read12.py",
    "proof12.py",
    "films12.py",
    "dfm12.py",
    "fit12.py",
    "step12.py",
    "drawing.py",
    "view12.py",
    "interfaces.py",
):
    text = (
        (prior / src)
        .read_text()
        .replace("2c.12", "2c.14")
        .replace("2c12", "2c14")
        .replace("56.733333", "56.5")
    )
    if src == "films12.py":
        for a, b in [
            ("36200000", "37750000"),
            ("101200000", "102750000"),
            ("133300000", "131750000"),
            ("90533333", "88750000"),
            ("91733333", "91500000"),
            ("I-1200000J33", "I-2750000J0"),
            ("I1200000", "I2750000"),
            ("J-1200000", "J-2750000"),
            ("J1200033", "J2750000"),
        ]:
            assert a in text
            text = text.replace(a, b)
    elif src == "fit12.py":
        text = text.replace(
            "box(1.2, 1.2, W - 1.2, H - 1.2).buffer(1.2,",
            "box(2.75, 2.75, W - 2.75, H - 2.75).buffer(2.75,",
        )
    elif src == "drawing.py":
        text = (
            text.replace("r = 1.2\n", "r = 2.75\n")
            .replace("Height 56.733   /   R1.20", "Height 56.500   /   R2.75")
            .replace("True R1.20", "True R2.75")
        )
    elif src == "view12.py":
        text = (
            text.replace("56.73 mm     /     R1.20", "56.50 mm     /     R2.75")
            .replace("Four M3 mounts, one centerline", "Concentric M3 corners")
            .replace("Four M3 mounts", "Concentric M3 corners")
        )
    if src == "view12.py":
        text = (
            text.replace("82 + (x", "79.5 + (x")
            .replace("1012 / 34.5", "1017 / 34.5")
            .replace("29.33333333", "29.47")
            .replace("29.33333", "29.47")
            .replace("80 + 29.47", "79.5 + 29.47")
        )
    elif src == "step12.py":
        # Test crescent boundaries at every corner, not old inboard point in trim.
        text = text.replace("(0.55, -0.55, 0.755)", "(1.0, -1.0, 0.755)").replace(
            "can = a[parts.index",
            """    for cx,cy,sx,sy in [(2.75,2.75,-1,-1),(31.75,2.75,1,-1),(31.75,53.75,1,1),(2.75,53.75,-1,1)]:
        for n in range(17):
            angle=n*math.pi/32
            for r in (2.74,2.76):
                assert substrate.isInside((cx+sx*r*math.cos(angle),-cy-sy*r*math.sin(angle),.755))==(r<2.75)
ends=[tuple(round(z,4) for z in box(s)) for s in a[parts.index('L102')].Solids() if s.BoundingBox().zlen<.11]
assert sorted(ends)==[(7.72,-53.85,-.185,9.32,-50.85,-.085),(13.12,-53.85,-.185,14.72,-50.85,-.085)],ends
can = a[parts.index""",
        )
    Path(src.replace("12.py", "14.py")).write_text(text)
for src in ("printcheck.py", "space.py", "marks.csv", "legends.csv"):
    text = (h / "check-13" / src).read_text().replace("2C.13", "2C.14")
    if src == "space.py":
        assert text.count("55.533333") == 1
        text = text.replace(
            "box(1.2, 1.2, 33.3, 55.533333)", "box(2.75, 2.75, 31.75, 53.75)"
        ).replace(".buffer(1.2, quad_segs=64)", ".buffer(2.75, quad_segs=64)")
        assert ".buffer(2.75," in text
    Path(src).write_text(text)
