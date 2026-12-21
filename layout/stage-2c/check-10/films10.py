"""Recheck J2 itself, placement, drilled returns and unchanged upstream supply sections."""

import json
import os
import re
from collections import Counter
from pathlib import Path

import shapely as s
from dfm import measure
from films import read_plot
from preflight import holes, table, usb

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ["BASE09"])


def row_flash():
    raw = Path("films/Pocket-B_Paste.gbp").read_text()
    assert "%FSLAX46Y46*%" in raw and "%MOMM*%" in raw
    rect = {
        int(n): (float(w), float(h))
        for n, w, h in re.findall(r"%ADD(\d+)R,([.\d]+)X([.\d]+)\*%", raw)
    }
    active = False
    tool = None
    marks = []
    for l in raw.splitlines():
        if l.startswith("%TO.C,") or l == "%TD*%":
            active = l == "%TO.C,J2*%"
        if m := re.fullmatch(r"D(\d+)\*", l):
            tool = int(m[1])
        if active and (p := re.fullmatch(r"X(\d+)Y-(\d+)D03\*", l)):
            marks.append(
                (
                    round(int(p[1]) / 1e6 - 100, 6),
                    round(int(p[2]) / 1e6 - 35, 6),
                    *rect[tool],
                )
            )
    expect = [(24.5 - i * 0.5, 16.835, 0.32, 1.50) for i in range(30)] + [
        (x, 19.435, 2.0, 1.70) for x in (8.3, 26.2)
    ]
    assert Counter(marks) == Counter(expect)
    for layer in ("Paste", "Mask", "Cu"):
        shapes = read_plot(Path(f"svg/Pocket-B_{layer}.svg"))[2]
        for x, y, w, h in expect:
            (p,) = [m for m in shapes if m.centroid.distance(s.Point(x, y)) < 0.00001]
            assert (
                p.symmetric_difference(
                    s.box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                ).area
                < 1e-6
            )
    return len(marks)


def source():
    details = json.loads((HERE / "C19273934.json").read_text())
    for which in ("search", "detail", "page"):
        rec = details[which]
        assert (
            rec["componentCode"] == "C19273934"
            and rec["componentModelEn"] == "HC-FPC-0.5-30P-FH20"
        )
        assert rec["overseasStockCount" if which == "page" else "stockCount"] >= 5
    assert details["same"] and details["searchBands"] == details["detailBands"]
    assert (
        "SMT Assembly" in details["service"]
        and "Economic and Standard" in details["service"]
    )
    assert details["detail"]["assemblyProcess"] == "SMT"


def placement():
    parts = table("parts.csv", "ref")
    old = table(BASE / "positions.csv", "ref")
    native = table("positions.csv", "ref")
    listing = table("included.csv", "Ref")
    assert {r for r in old if old[r] != native[r]} == {"J2"}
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
    old = json.loads((BASE.parent / "check-08/preflight.json").read_text())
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
        "positions": placement(),
        "holes": holes(data),
        "DFM": measure(data),
        "usb_mm_total_and_over_ground": usb(data["tracks"]),
    }
    for key in ("positions", "holes", "DFM", "usb_mm_total_and_over_ground"):
        assert out[key] == old[key], key
    Path("fabrication-screen.json").write_text(
        json.dumps(out, sort_keys=True, indent=2) + "\n"
    )
    print(
        "32 J2 apertures, 118 placement rows, 320 drills, 128 physical connections; USB coverage and return screens reproduced"
    )
