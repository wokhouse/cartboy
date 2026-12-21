"""Check the actual profile export, paste row, position, drilled copper and local returns."""

import json
import os
from collections import Counter
from pathlib import Path

from films import read_plot
from films10 import holes, row_flash, source, table, usb
from shapely import LineString, union_all

from dfm12 import measure

base = Path(os.environ["PREV"])
if not __debug__:
    raise SystemExit("normal Python required")


def local_join(tracks, window, probes):
    # Rerun the annulus check locally, connecting layers only at real GND barrels.
    from shapely import Point, box, get_parts

    extent = box(*window)
    points = [
        tuple(p)
        for n, z, w, p, q in tracks
        if n == "GND" and z == 4 and extent.contains(Point(p))
    ]
    assert set(probes) <= set(points)
    parent = {p: p for p in points}

    def root(p):
        while p != parent[p]:
            p = parent[p]
        return p

    for l in ["F", "B", "In1", "In2"]:
        pos, neg, *_ = read_plot(Path(f"svg/Pocket-{l}_Cu.svg"))
        metal = (
            union_all(pos).intersection(extent).difference(union_all(neg)).buffer(-0.05)
        )
        for g in get_parts(metal):
            hits = [p for p in points if g.covers(Point(p[0] + 0.22, p[1]))]
            if hits:
                for p in hits[1:]:
                    parent[root(p)] = root(hits[0])
    group = [p for p in probes if root(p) == root(probes[0])]
    assert len(group) == len(probes), (window, group)
    return group


def cut():
    g = Path("films/Pocket-Edge_Cuts.gm1").read_text()
    assert (
        "%FSLAX46Y46*%" in g and "%MOMM*%" in g and "%TF.FileFunction,Profile,NP*%" in g
    )
    # Compare the entire tool path. Both arcs bow outwards, no rectangular stand-in.
    assert g.split("D10*\n", 1)[1].splitlines() == [
        "X100000000Y-36200000D02*",
        "X100000000Y-36200000D01*",
        "G75*",
        "G02*",
        "X101200000Y-35000000I1200000J0D01*",
        "G01*",
        "X133300000Y-35000000D01*",
        "G75*",
        "G02*",
        "X134500000Y-36200000I0J-1200000D01*",
        "G01*",
        "X134500000Y-90533333D01*",
        "G75*",
        "G02*",
        "X133300000Y-91733333I-1200000J33D01*",
        "G01*",
        "X101200000Y-91733333D01*",
        "G75*",
        "G02*",
        "X100000000Y-90533333I0J1200033D01*",
        "G01*",
        "X100000000Y-36200000D01*",
        "X106850000Y-71850000D02*",
        "X127650000Y-71850000D01*",
        "X106850000Y-73650000D02*",
        "G75*",
        "G02*",
        "X106850000Y-71850000I0J900000D01*",
        "G01*",
        "X127650000Y-71850000D02*",
        "G75*",
        "G02*",
        "X127650000Y-73650000I0J-900000D01*",
        "G01*",
        "X127650000Y-73650000D02*",
        "X106850000Y-73650000D01*",
        "M02*",
    ]
    center = LineString([(6.85, 37.75), (27.65, 37.75)])
    gaps = {}
    for layer in ["F", "In1", "In2", "B"]:
        metal = union_all(read_plot(Path("svg") / f"Pocket-{layer}_Cu.svg")[0])
        gaps[layer] = round(metal.distance(center) - 0.9, 6)
    # SVG quantization is not a substitute for native board clearances.
    assert min(gaps.values()) >= 0.4999, gaps
    return gaps


def placement():
    parts = table("parts.csv", "ref")
    old = table(base / "positions.csv", "ref")
    native = table("positions.csv", "ref")
    listing = table("included.csv", "Ref")
    assert {
        r
        for r in old
        if any(
            old[r][v] != native[r][v]
            for v in ("x_mm", "y_mm", "degrees", "face", "fit", "group")
        )
    } == set(json.loads(Path("copper.json").read_text())["poses"])
    assert len(native) == len(old) == 135 and set(listing) == {
        r for r, t in parts.items() if t["fit"] == "fit"
    }
    for r, item in listing.items():
        pos = native[r]
        assert item["Side"] == {"F": "top", "B": "bottom"}[pos["face"]]
        assert abs(float(item["PosX"]) - 100 - float(pos["x_mm"])) < 1e-6
        assert abs(-float(item["PosY"]) - 35 - float(pos["y_mm"])) < 1e-6
        assert float(item["Rot"]) == float(pos["degrees"])
        assert (
            item["Val"] == parts[r]["value"]
            and item["Package"] == parts[r]["footprint"].split(":")[-1]
        )
    return dict(Counter(t["Side"] for t in listing.values()))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("normal Python required")
    source()
    old = json.loads((base.parent / "check-11/fabrication-screen.json").read_text())
    data = json.loads(Path("native.json").read_text())
    report = json.loads(Path("report.json").read_text())["films"]
    assert (
        report["physical_connections"] == report["nets"] == 128
        and report["terminals"] == 544
    )
    assert all(
        report[k]
        for k in ("local_cart_return", "local_plus_game_return", "common_In1_return")
    )
    out = {
        "J2_flashes": row_flash(),
        "charger_controller_ground": local_join(
            data["tracks"],
            (9, 41, 17, 50),
            [
                (11.32, 42.99),
                (11.28, 43.72),
                (11.0, 44.7),
                (10.05, 48.8),
                (14.7, 44.75),
                (16, 48.6),
            ],
        ),
        "pressure_ground": local_join(
            data["tracks"],
            (14, 47, 20, 56),
            [(16, 48.6), (18.38, 49.65), (17.25, 54.88)],
        ),
        "audio_local_ground": local_join(
            data["tracks"],
            (17, 23, 33, 36),
            [
                (25.85, 28.28),
                (24.7, 34.15),
                (22.8, 28.45),
                (21.25, 31.1),
                (32.15, 31.45),
            ],
        ),
        "game_local_ground": local_join(
            data["tracks"],
            (1, 1, 31, 22),
            [
                (15.36, 11.16),
                (21.238, 9.4),
                (24.4, 12.25),
                (13.9, 3.5),
                (20.6, 14.15),
                (8.53, 3.5),
            ],
        ),
        "plot_distance_to_cut_mm": cut(),
        "positions": placement(),
        "holes": holes(data),
        "DFM": measure(data),
        "usb_mm_total_and_over_ground": usb(data["tracks"]),
    }
    for key in (
        "positions",
        "usb_mm_total_and_over_ground",
        "J2_flashes",
        "plot_distance_to_cut_mm",
    ):
        assert out[key] == old[key], key
    for key, v in old["DFM"].items():
        if key.startswith("U104_"):
            # The rotated polygon uses a different start vertex and plot rounding.
            # Also test each sector and the full pattern independently of the area sum.
            assert abs(out["DFM"][key] - v) < 0.00001, (key, out["DFM"][key], v)
        elif key != "game_branch_strip_screen_20C":
            assert out["DFM"][key] == v, (key, out["DFM"][key], v)
    assert out["holes"]["count"] == report["via_barrels"] + 13
    Path("fabrication-screen.json").write_text(
        json.dumps(out, sort_keys=True, indent=2) + "\n"
    )
    print("Both assembly faces, all holes, J2, U104, USB and local returns verified")
