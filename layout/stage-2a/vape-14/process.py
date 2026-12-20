"""Compare flat 14 review films, drill spans, sensor and USB treatments. Not an order gate."""

import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from contract import HERE, bare, parts
from films import Point, index, read_plot

if not __debug__:
    raise RuntimeError("assertions required")
BOM = HERE.parents[2] / "bom/stage-2a/vape-14"


def tools(text):
    result = []
    dia = {}
    t = None
    finished = False
    assert text.startswith("M48") and "METRIC" in text and "G90" in text
    for line in text.splitlines():
        if not line or line.startswith(";"):
            continue
        if finished:
            raise ValueError(line)
        if line == "M30":
            finished = True
            continue
        if line in ("M48", "FMAT,2", "METRIC", "%", "G90", "G05"):
            continue
        a = re.fullmatch(r"T(\d+)(?:C([0-9.]+))?", line)
        if a:
            k = a[1]
            if a[2]:
                assert k not in dia
                dia[k] = float(a[2])
                continue
            if k not in dia:
                raise ValueError(k)
            t = dia[k]
            continue
        h = re.fullmatch(r"X([0-9.]+)Y-([0-9.]+)(?:G85X([0-9.]+)Y-([0-9.]+))?", line)
        if not h or not t:
            raise ValueError(line)
        x, y = float(h[1]) - 130, float(h[2]) - 85
        v = y
        if h[3]:
            assert h[3] == h[1]
            v = float(h[4]) - 85
        result.append(tuple(round(q, 5) for q in (x, (y + v) / 2, t, t + abs(y - v))))
    assert finished and len(result) == len(set(result))
    return sorted(result)


def geometry(text):
    # Remove only the three exporter clock lines. Preserve part, net and layer identities.
    return [
        line
        for line in text.splitlines()
        if not line.startswith(
            (
                "%TF.CreationDate,",
                "; #@! TF.CreationDate,",
                "; DRILL file KiCad ",
                "G04 Created by KiCad (PCBNEW ",
            )
        )
    ]


def review(folder):
    # Review the 13 transient images only. No order package is published.
    src = folder / "films"
    saved = {p.name for p in src.iterdir() if p.suffix in {".gbr", ".drl"}}
    assert saved == {
        f"Minimum-{x}.gbr"
        for x in (
            "F_Cu",
            "B_Cu",
            "In1_Cu",
            "In2_Cu",
            "F_Paste",
            "B_Paste",
            "F_Silkscreen",
            "B_Silkscreen",
            "F_Mask",
            "B_Mask",
            "Edge_Cuts",
        )
    } | {"Minimum-PTH.drl", "Minimum-NPTH.drl"}
    if len(sys.argv) == 3:
        other = Path(sys.argv[2]) / "films"
        for name in sorted(saved):
            assert geometry((src / name).read_text()) == geometry(
                (other / name).read_text()
            ), name
    terminal, holes, _ = index(folder)
    with (BOM / "terminals.csv").open(newline="") as f:
        pins = list(csv.DictReader(f, strict=True))
    assert len(pins) == len({(r["ref"], r["pin"]) for r in pins}) == 204
    for q in pins:
        assert terminal[q["ref"] + "." + q["pin"]][1] == q["net"]
    for name, np in [("PTH", False), ("NPTH", True)]:
        expected = []
        for (x, y), shape, kind, _ in holes:
            if (kind == "NONPLATED") == np:
                a, b, c, d = shape.bounds
                expected.append((x, y, round(c - a, 5), round(d - b, 5)))
        assert tools((src / f"Minimum-{name}.drl").read_text()) == sorted(expected)
    with (folder / "pos.csv").open(newline="") as f:
        pos = list(csv.DictReader(f, strict=True))
    with (BOM / "prices.csv").open(newline="") as f:
        bycode = list(csv.DictReader(f, strict=True))
    purchased = Counter((k, row["code"]) for row in bycode for k in row["refs"].split())
    assert purchased == Counter((k, item["code"]) for k, item in parts.items())
    assert Counter(i["Ref"] for i in pos) == Counter(parts.keys()) and all(
        i["Side"] == "top" for i in pos
    )
    assert not set(bare) & {i["Ref"] for i in pos}
    g = json.loads((folder / "geometry.json").read_text())
    port = {int(i): (xy, wh) for i, xy, wh in g["J1"]["pads"]}
    for i in range(1, 13):
        j = min(i, 13 - i)
        dx = 3.2 if j == 1 else 2.4 if j == 2 else (6.5 - j) * 0.5
        xy, wh = port[i]
        assert wh == [0.6 if j < 3 else 0.3, 1.14]
        assert math.dist(xy, (11.6 + (-dx if i < 7 else dx), 37.11)) < 1e-5
    assert [port[i][1] for i in range(13, 17)] == [[0.9, 2.0]] * 2 + [[0.9, 1.7]] * 2
    paste = read_plot(folder / "Minimum-F_Paste.svg")[0]
    centre = Point(32.1, 9.71)
    sectors = [a for a in paste if a.distance(centre) < 0.65]
    assert len(sectors) == 4 and all(0.183 < z.area < 0.185 for z in sectors)
    assert all(
        s.distance(z) > 0.198 for j, s in enumerate(sectors) for z in sectors[j + 1 :]
    )
    ratio = sum(q.area for q in sectors) / (math.pi * (0.725**2 - 0.475**2))
    assert 0.77 < ratio < 0.79
    print(
        f"14: {len(saved)} flat review films; {len(holes)} tools/locations; sensor paste {100 * ratio:.2f}% of ring; {len(pos)} front sites and {len(bycode)} purchase lines"
    )


if __name__ == "__main__":
    review(Path(sys.argv[1]))
