"""Actual drilled copper, equal scale within each pair. Coordinates in front view."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path("../tools").resolve()))
import foil
from PIL import Image, ImageDraw, ImageFont
from shapely import box, get_parts, union_all

pair = Image.new("RGB", (1700, 1050), "#101c24")
d = ImageDraw.Draw(pair)
cream = "#fff2dc"
teal = "#7ce8c1"
amber = "#ffbf69"


def label(x, y, s, size, color=cream, bold=False):
    f = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans"
        + ("-Bold" if bold else "")
        + ".ttf"
    )
    d.text((x, y), s, font=ImageFont.truetype(f, size), fill=color)


label(48, 32, "CARTBOY   /   copper cleanup", 46, cream, True)
label(1230, 53, "39R   →   40R     /     REVIEW ONLY", 23, teal, True)
settings = [
    (
        "BUS_SCK",
        "In3",
        9.09,
        9.16,
        2.0,
        "clock    /    In3",
        "0.040 mm slot",
        "single trunk",
    ),
    (
        "TS_BUF",
        "In3",
        13.18,
        25.15,
        2.25,
        "temperature    /    In3",
        "0.090 mm slot",
        "shared junction",
    ),
    (
        "STAT2",
        "F",
        23.70,
        32.42,
        1.64,
        "charger status    /    front",
        "0.011 mm ring gap",
        "single via",
    ),
]
start = Path.cwd()
for row, directory in enumerate([start.parent / "base", start]):
    os.chdir(directory)
    g, ph, nh = foil.board()
    assert g.circuits(foil.load("saved-pads.json")["pads"]) == ({}, [])
    for col, (net, layer, cx, cy, span, title, before, after) in enumerate(settings):
        left = 48 + col * 543
        top = 178 + 406 * row
        if not row:
            label(left, 112, title, 29, cream, True)
        roi = box(cx - span / 2, cy - span * 0.3125, cx + span / 2, cy + span * 0.3125)
        screen = Image.new("RGB", (1536, 960), "#091014")
        brush = ImageDraw.Draw(screen)

        def poly(shape, color, cx=cx, cy=cy, span=span, roi=roi, brush=brush):
            def xy(ring):
                return [
                    (
                        round((x - cx) * 1536 / span + 768),
                        round((y - cy) * 1536 / span + 480),
                    )
                    for x, y in ring.coords
                ]

            for p in sorted(get_parts(shape.intersection(roi)), key=lambda p: -p.area):
                if p.geom_type != "Polygon":
                    continue
                brush.polygon(xy(p.exterior), color)
                for r in p.interiors:
                    brush.polygon(xy(r), "#091014")

        poly(g.metal[layer], "#40505c")
        focus = union_all(
            [
                p
                for i, p in enumerate(g.objs[layer])
                if net in g.owners[g.root((layer, i))] and roi.intersects(p)
            ]
        )
        assert not focus.is_empty
        color = (amber, teal)[row]
        poly(focus, color)
        pair.paste(screen.resize((512, 320), Image.Resampling.LANCZOS), (left, top))
        label(
            left,
            top + 334,
            ("39R    /    " + before, "40R    /    " + after)[row],
            25,
            color,
            True,
        )
label(
    48,
    990,
    "Drilled copper in front view. Same scale within each column. Grey: other copper. Black: no copper.",
    23,
    "#bed1d6",
)
pair.save("copper.png")
