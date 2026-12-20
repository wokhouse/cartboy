"""Validate the design contract against KiCad library lands. No board or attached peer."""

import os
from collections import defaultdict
from functools import cache
from pathlib import Path

import pcbnew as board

from check import HERE, rows

if not __debug__:
    raise RuntimeError("enable assertions")


@cache
def positions(assignment):
    lib, pattern = assignment.split(":")
    base = (
        HERE
        if lib == "Pocket"
        else Path(
            os.environ.get("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints")
        )
    )
    folder = base / (lib + ".pretty")
    assert (folder / (pattern + ".kicad_mod")).is_file(), assignment
    item = board.FootprintLoad(str(folder), pattern)
    assert item is not None
    out = defaultdict(list)
    for p in item.Pads():
        if p.GetNumber():
            out[p.GetNumber()].append(
                tuple(
                    round(board.ToMM(n), 5)
                    for n in (p.GetPosition().x, p.GetPosition().y)
                )
            )
    return dict(out)


def contact_map(cable, nets):
    h = [
        "VIN",
        "LITE",
        "GND",
        "SCK",
        "MOSI",
        "MISO",
        "TFTDC",
        "TFTRST",
        "TFTCS",
        "CARDCS",
        "MEM_CS",
        "TSCS",
        "SCL",
        "SDA",
        "INT",
        "BUSY",
        "GPIO1",
        "GPIO2",
    ]
    lines = [
        "SYS_3V3",
        "BL_PWM",
        "GND",
        "BUS_SCK",
        "BUS_MOSI",
        "CARD_MISO",
        "LCD_DC",
        "LCD_RST_N",
        "LCD_CS_N",
        "CARD_CS_N",
    ] + ["NC"] * 8
    assert len(cable) == 18
    for j, item in enumerate(cable, 1):
        i = 19 - j
        assert [int(item["Hirose_J2"]), int(item["EYESPI"])] == [j, i]
        assert float(item["X_mm_tails_above_mouth"]) == (j - 9.5) * 0.5
        assert item["host_pad_name"] == h[i - 1]
        assert item["display_X2"] == (h[i - 1] if i <= 10 else "NC")
        assert nets["J2", str(j)] == item["carrier_net"] == lines[i - 1]


def footprints(parts, nets):
    assert {r for r, _ in nets} == set(parts)
    for r, t in parts.items():
        pads = positions(t["footprint"])
        assert set(pads) == {n for q, n in nets if q == r}, r
        if r == "J2":
            for line in rows(HERE / "display.csv"):
                assert pads[line["Hirose_J2"]] == [
                    (float(line["X_mm_tails_above_mouth"]), -1.85)
                ]
        elif r.startswith("SW") and r != "SW1":
            assert sorted(pads["1"]) == [(-3, -1.875), (3, -1.875)] and sorted(
                pads["2"]
            ) == [(-3, 1.875), (3, 1.875)]
        elif r.startswith("RN"):
            for i in range(1, 5):
                assert pads[str(i)][0][1] == pads[str(9 - i)][0][1]
        elif r == "U2":
            assert len(pads["15"]) == 9 and (0, 0) in pads["15"]
        elif r == "L1":
            assert pads == {"1": [(-1, 0)], "2": [(1, 0)]}
        elif r == "J3":
            assert pads["1"] == [(-0.625, -1.25)] and pads["2"] == [(0.625, -1.25)]


def constraints(nets):
    def signal(r, p):
        return nets[r, str(p)]

    assert signal("U2", 13) == signal("J1", 1) == "CELL_IN"
    assert signal("U1", 26) == signal("TP5", 1) == "RUN_N"
    assert signal("J2", 11) == signal("U1", 34) == "LCD_RST_N"
    assert signal("SW1", 2) == signal("R5", 1) == signal("U2", 12) == "REG_EN"
    assert signal("SW1", 3) == "CELL_IN" and signal("SW1", 1) == "NC"
    assert signal("R5", 2) == signal("R8", 2) == "GND"
    assert signal("TP7", 1) == signal("U1", 12) == "AUX_TX"
    assert signal("TP8", 1) == signal("U1", 13) == "AUX_RX"
    for line in ("AUX_TX", "AUX_RX"):
        assert sum(n == line for n in nets.values()) == 2
    assert not {"buck_en", "want", "pre", "ce_n", "window", "pack"} & set(nets.values())
