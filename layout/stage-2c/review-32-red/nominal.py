"""Nominal process screen in millimetres. This is not a placement file."""

import collections
import csv
import itertools
import json
import math
import sys
from pathlib import Path

stage, base, out = map(Path, sys.argv[1:4])
sys.path.insert(0, str(stage / "pocket-32-wordmark/ink"))
from shape import board, legend
from shapely import box
from verify_ink import gerber, match


def save(file, rows):
    with (out / file).open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def outer(x, y):
    # Signed inside distance to the official rounded exterior. The flex cut is separate.
    return (
        2.75 - math.hypot(max(2.75 - x, 0, x - 31.75), max(2.75 - y, 0, y - 53.75))
        if not (2.75 < x < 31.75 and 2.75 < y < 53.75)
        else min(x, y, 34.5 - x, 56.5 - y)
    )


data = json.loads((base / "scene.json").read_bytes())
bodies = []
words = []
small = []
for r, v in data["parts"].items():
    if v["fit"] != "fit":
        continue
    l, t, x, y = v["body"]
    gap = round(min(outer(a, b) for a, b in itertools.product((l, x), (t, y))), 6)
    g = box(l, t, x, y)
    if gap >= 0:
        assert board.covers(g), r
    bodies.append(
        {
            "ref": r,
            "side": v["side"],
            "outer_gap_mm": gap,
            "margin_mm": round(gap - 2.5, 6),
            "check": "review" if gap < 2.5 else "nominal pass",
        }
    )
save("outside.csv", bodies)
for side in "FB":
    labels, pens = legend(base, side)
    lines = [(x, y, u, v, w) for s, role, x, y, u, v, w in data["lines"] if s == side]
    match(gerber(base, side), pens + lines)
    native = [t for t in data["txt"] if t[0] == side]
    for n, g in labels:
        pt = g.envelope.centroid
        distance, v = min(
            (math.dist(t[3:5], (pt.x, pt.y)), t) for t in native if t[2] == n
        )
        assert distance < 0.3 and v[8] % 90 == 0
        native.remove(v)
        l, t, x, y = g.bounds
        extent = round(y - t if v[8] % 180 == 0 else x - l, 5)
        words.append(
            {
                "side": side,
                "text": n,
                "owner": v[1],
                "front_x_mm": v[3],
                "front_y_mm": v[4],
                "height_mm": v[6],
                "ink_span_mm": extent,
                "at_1mm": "below" if extent < 1 else "check glyphs",
                "at_40mil": "below" if extent < 1.016 else "check glyphs",
            }
        )
    assert not native
save("legend.csv", words)
for land, net, side, b, *_ in json.loads((base / "saved-pads.json").read_bytes())[
    "pads"
]:
    if not net or side not in ["F", "B"]:
        continue
    x, y = sorted((round(b[2] - b[0], 6), round(b[3] - b[1], 6)))
    if x < 0.25:
        small.append(
            {
                "land": land,
                "side": side,
                "short_mm": x,
                "long_mm": y,
                "margin_mm": round(x - 0.25, 6),
                "note": "connected thermal extension" if land == "U2.15" else "review",
            }
        )
save("pad-review.csv", small)
print(
    "body gaps below 2.50:",
    [(v["ref"], v["outer_gap_mm"]) for v in bodies if v["check"] == "review"],
)
print(
    "body counts:",
    collections.Counter(v["side"] for v in bodies if v["check"] == "review"),
)
print(
    "ink:",
    collections.Counter((r["side"], r["at_1mm"], r["at_40mil"]) for r in words),
    "nominal <1:",
    sum(r["height_mm"] < 1 for r in words),
    "plotted <1:",
    sum(r["ink_span_mm"] < 1 for r in words),
    "plotted <1.016:",
    sum(r["ink_span_mm"] < 1.016 for r in words),
)
print(
    "bounding-box short side:",
    len(small),
    collections.Counter(r["land"].split(".")[0] for r in small),
)
print("narrow one-per-pin:", sum(q["note"] == "review" for q in small))
