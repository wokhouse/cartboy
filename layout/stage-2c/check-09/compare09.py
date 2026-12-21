"""Reread plotted copper, not just routed centre lines. Board-local mm."""

import json
from pathlib import Path

import shapely as sh
from films import read_plot

base = Path("../base")
cur = Path(".")


def read(path):
    return json.loads(path.read_text())


def film(path):
    return [
        line
        for line in path.read_text().splitlines()
        if not line.startswith(
            (
                "%TF.CreationDate,",
                "%TF.ProjectId,",
                "G04 Created by KiCad",
                "; DRILL file KiCad",
                "; #@! TF.CreationDate,",
            )
        )
    ]


def copper(root, layer):
    pos, neg, _, _ = read_plot(root / f"svg/Pocket-{layer}_Cu.svg")
    return sh.union_all(pos).difference(sh.union_all(neg))


old = read(base / "copper.json")
assert old["revision"] == "2c.08" and read(cur / "copper.json") == dict(
    old, revision="2c.09"
)
for name in ("included.csv", "positions.csv", "lengths.csv"):
    assert (base / name).read_bytes() == (cur / name).read_bytes(), name
for name in (
    "drills/Pocket-PTH.drl",
    "drills/Pocket-NPTH.drl",
    "films/Pocket-F_Paste.gtp",
    "films/Pocket-F_Mask.gts",
    "films/Pocket-F_Silkscreen.gto",
    "films/Pocket-B_Paste.gbp",
    "films/Pocket-B_Mask.gbs",
    "films/Pocket-B_Silkscreen.gbo",
):
    assert film(base / name) == film(cur / name), name
report = read(cur / "report.json")
assert (
    report["revision"] == "2c.09"
    and report["films"]["physical_connections"] == report["films"]["nets"] == 128
)
for key in ("common_In1_return", "local_cart_return", "local_plus_game_return"):
    assert report["films"][key]
w, h, r = 34.5, 56.733333, 1.2
clip = sh.union_all(
    [sh.box(x - 2, y - 2, x + 2, y + 2) for x in (0, w) for y in (0, h)]
)
outline = sh.box(r, r, w - r, h - r).buffer(r, quad_segs=512)
for layer in ("F", "In1", "In2", "B"):
    a, b = copper(base, layer), copper(cur, layer)
    change = a.symmetric_difference(b)
    assert change.area > 0 and change.difference(clip).area == 0, layer
    assert outline.covers(b) and b.distance(outline.boundary) >= 0.50, layer
    print(
        f"{layer}: changed {change.area:.6f} mm² inside corner windows only; edge gap {b.distance(outline.boundary):.4f} mm"
    )
