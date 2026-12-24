"""Read each printed glyph by grouping its ink on the local baseline."""

import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, get_parts, union_all


def measure(d):
    labels = json.loads((d / "scene.json").read_bytes())["txt"]
    out = []
    for side in ("F", "B"):
        svg = ET.parse(d / "svg" / ("Pocket-" + side + "_Silkscreen.svg")).getroot()
        for group in svg.findall("{*}g"):
            for g in group.findall('{*}g[@class="stroked-text"]'):
                name = g.find("{*}desc").text
                w = float(re.search(r"stroke-width:([0-9.]+)", group.get("style"))[1])
                assert w >= 0.15
                lines = [
                    tuple(map(float, re.findall(r"-?[0-9.]+", p.get("d"))))
                    for p in g.findall("{*}path")
                ]
                xx = [x for line in lines for x in line[::2]]
                yy = [y for line in lines for y in line[1::2]]
                pt = ((min(xx) + max(xx)) / 2, (min(yy) + max(yy)) / 2)
                dist, t = min(
                    (math.dist(p[3:5], pt), p)
                    for p in labels
                    if p[0] == side and p[2] == name
                )
                assert dist < 0.30 and w == t[7]
                labels.remove(t)
                a = t[8]
                orient = 1 if side == "F" else -1

                def uv(x, y):
                    if a == 0:
                        return orient * x, y
                    return -orient * math.copysign(1, a) * y, x

                bars = []
                for x, y, u, v in lines:
                    i, j = uv(x, y)
                    k, l = uv(u, v)
                    bars.append(
                        LineString([(i, j), (k, l)]).buffer(w / 2, quad_segs=32)
                    )
                shapes = sorted(get_parts(union_all(bars)), key=lambda q: q.bounds[0])
                chars = [(l, r, b, h) for l, b, r, h in [q.bounds for q in shapes]]
                text = name.replace(" ", "")
                assert len(chars) == len(text), (name, len(chars), chars)
                for i, (ch, (l, r, b, h)) in enumerate(zip(text, chars)):
                    tall = round(h - b, 5)
                    if ch.isalnum():
                        assert tall >= 1.0, (side, name, ch, tall)
                    else:
                        assert ch in "+-"
                    out.append(
                        [
                            side,
                            name,
                            t[1],
                            i + 1,
                            ch,
                            tall,
                            w,
                            round(shapes[i].distance(shapes[i - 1]), 5) if i else "",
                        ]
                    )
    assert not labels
    alpha = [v for v in out if v[4].isalnum()]
    m = min(v[5] for v in alpha)
    g = min(v[7] for v in out if v[7] != "")
    print(
        len(alpha),
        "alphanumeric glyphs, min plotted height",
        m,
        "min inter-character gap",
        g,
    )
    assert len(alpha) == 562 and g > 0 and len(out) == 567
    with open("glyphs.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "side",
                "label",
                "owner",
                "index",
                "glyph",
                "printed_height_mm",
                "stroke_mm",
                "previous_gap_mm",
            ]
        )
        writer.writerows(out)
    return dict(
        alphanumeric_glyphs=len(alpha),
        min_plotted_glyph_mm=m,
        min_intercharacter_gap_mm=g,
        symbols=dict(Counter(t[4] for t in out if not t[4].isalnum())),
    )


if __name__ == "__main__":
    assert __debug__
    print(measure(Path(sys.argv[1])))
