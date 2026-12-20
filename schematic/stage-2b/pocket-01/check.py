"""Match a fresh KiCad XML export to the numbered contract, not to its labels alone."""

import csv
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("assertions required")


def rows(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f, strict=True))


def pins():
    tab = rows(HERE / "pins.csv")
    expected = {(p["ref"], p["pin"]): p["signal"] for p in tab}
    assert len(tab) == len(expected) == 237
    return expected


def verify(pairs):
    assert pairs == pins(), [
        (k, pairs.get(k), n) for k, n in pins().items() if pairs.get(k) != n
    ]

    def seq(k, no):
        return [pairs[k, str(i)] for i in no]

    assert seq("U1", [1, 11, 20, 30, 38, 45, 44, 49, 53, 54]) == ["SYS_3V3"] * 10
    assert seq("U1", [6, 23, 39, 50]) == ["CORE_1V1"] * 4
    assert seq("U1", [46, 47, 48, 61]) == ["REG_AVDD", "GND", "CORE_LX", "GND"]
    assert seq("U1", [21, 22, 24, 25, 26, 60]) == [
        "XIN",
        "XOUT",
        "SWCLK",
        "SWDIO",
        "RUN_N",
        "BOOT_CS_N",
    ]
    assert seq("U1", [51, 52, 55, 56, 57, 58, 59]) == ["NC"] * 7
    assert seq("U2", range(1, 16)) == [
        "CELL_IN",
        "GND",
        "SYS_3V3",
        "SYS_3V3",
        "SYS_3V3",
        "SW_B",
        "SW_B",
        "SW_A",
        "SW_A",
        "CELL_IN",
        "CELL_IN",
        "REG_EN",
        "CELL_IN",
        "NC",
        "GND",
    ]
    assert seq("L1", [1, 2]) == ["CORE_1V1", "CORE_LX"] and seq("L2", [1, 2]) == [
        "SW_A",
        "SW_B",
    ]
    assert seq("C4", [1, 2]) == ["REG_AVDD", "GND"] and seq("R2", [1, 2]) == [
        "SYS_3V3",
        "REG_AVDD",
    ]
    assert seq("Y1", [1, 2, 3, 4]) == ["XIN", "GND", "XTAL_RET", "GND"]
    assert seq("U3", range(1, 18)) == [
        "PCM_DATA",
        "SYS_3V3",
        "GND",
        "AMP_ON",
        "NC",
        "NC",
        "SYS_3V3",
        "SYS_3V3",
        "SPK_P",
        "SPK_N",
        "GND",
        "NC",
        "NC",
        "PCM_WS",
        "GND",
        "PCM_BCLK",
        "GND",
    ]
    assert seq("U1", [16, 17, 18, 19]) == seq("U3", [1, 16, 14, 4])
    assert seq("J3", [1, 2]) == seq("U3", [9, 10])
    assert seq("U1", [27, 28, 29, 31, 32, 33, 34, 35]) == [
        "CARD_MISO",
        "LCD_CS_N",
        "SPI_SCK",
        "SPI_MOSI",
        "CARD_CS_N",
        "LCD_DC",
        "LCD_RST_N",
        "BL_PWM",
    ]
    # Read Hirose pads in the physical X order of the display maker's host breakout.
    assert seq("J2", range(18, 8, -1)) == [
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
    ]
    assert seq("J2", range(1, 9)) == ["NC"] * 8
    assert seq("R6", [1, 2]) == ["SPI_SCK", "BUS_SCK"] and seq("R7", [1, 2]) == [
        "SPI_MOSI",
        "BUS_MOSI",
    ]
    keys = [
        "KEY_" + x for x in ["UP", "DOWN", "LEFT", "RIGHT", "A", "B", "SELECT", "START"]
    ]
    assert seq("U1", [4, 5, 7, 8, 9, 10, 14, 15]) == keys
    groups = defaultdict(set)
    for k, v in pairs.items():
        groups[v].add(k)
    assert groups["AUX_TX"] == {("U1", "12"), ("TP7", "1")} and groups["AUX_RX"] == {
        ("U1", "13"),
        ("TP8", "1"),
    }
    for i, n in enumerate(keys):
        rn = ["RN1", "RN2"][i // 4]
        switch = "SW" + str(i + 2)
        assert seq(rn, [1 + i % 4, 8 - i % 4]) == ["SYS_3V3", n]
        assert seq(switch, [1, 2]) == [n, "GND"] and len(groups[n]) == 3
    # Ignore pull resistors as shorts. Add the actual closed switch contacts to ground.
    seen = set()
    for states in itertools.product((0, 1), repeat=8):
        grounded = {"GND"}
        for i, down in enumerate(states):
            if down:
                grounded.update(seq(f"SW{i + 2}", [1, 2]))
        assert not grounded - set(keys) - {"GND"}
        seen.add(tuple(n in grounded for n in keys))
    assert len(seen) == 256
    assert len(groups) == 44 and len(groups["NC"]) == 31


def verify_catalog(parts):
    demand = Counter(row["code"] for row in parts.values() if row["fit"] == "fit")
    data = [json.loads(l) for l in (HERE / "catalog.jsonl").read_text().splitlines()]
    assert len(demand) == len(data) == 21 and sum(demand.values()) == 54
    assert set(demand) == {x["search"]["componentCode"] for x in data}
    for x in data:
        a, d, p = x["search"], x["detail"], x["page"]
        code = a["componentCode"]
        assert all(
            a[k] == d[k]
            for k in [
                "componentCode",
                "componentModelEn",
                "componentBrandEn",
                "componentSpecificationEn",
                "componentProductType",
                "componentLibraryType",
                "tiers",
            ]
        )
        assert (
            p["model"]
            and "SMT Assembly" in p["services"]
            and "Economic and Standard" in p["services"]
            and d["assemblyProcess"] == "SMT"
        )
        assert all(
            (z["mpn"], z["maker"]) == (a["componentModelEn"], a["componentBrandEn"])
            for z in parts.values()
            if z["code"] == code
        )
        q = max(
            d["leastNumber"] or 0,
            a["minPurchaseNum"] or 0,
            a["leastPatchNumber"] or 0,
            demand[code] * 5 + (d["lossNumber"] or 0),
        )
        assert (
            min(a["stockCount"], d["stockCount"]) >= q
            and len([r for r in d["tiers"] if r[0] <= q and (r[1] == -1 or r[1] >= q)])
            == 1
        ), code


def verify_costs(parts, bill):
    from decimal import Decimal

    quotes = [
        json.loads(l, parse_float=Decimal)
        for l in (HERE / "catalog.jsonl").read_text().splitlines()
    ]
    lookup = {x["detail"]["componentCode"]: x for x in quotes}
    assert (
        len(bill)
        == len(lookup)
        == len(quotes)
        == len({item["code"] for item in bill})
        == 21
    )
    for item in bill:
        key = item["code"]
        raw = lookup[key]
        d = raw["detail"]
        a = raw["search"]
        refs = [r for r, v in parts.items() if v["code"] == key]
        n = len(refs)
        assert n > 0 and sorted(refs) == sorted(item["refs"].split())
        assert (
            item["mpn"] == d["componentModelEn"]
            and item["check_pt"] == raw["page"]["time"]
        )
        minimum = max(
            a["minPurchaseNum"] or 0, a["leastPatchNumber"] or 0, d["leastNumber"] or 0
        )
        loss = d["lossNumber"] or 0
        need = max(minimum, 5 * n + loss)
        assert [
            int(item[v])
            for v in (
                "each",
                "consume5",
                "minimum",
                "loss",
                "pooled",
                "stock_search",
                "stock_detail",
            )
        ] == [n, 5 * n, minimum, loss, need, a["stockCount"], d["stockCount"]]

        def tier(m, table=d["tiers"]):
            (value,) = [
                Decimal(v) for l, h, v in table if l <= m and (h == -1 or m <= h)
            ]
            assert value > 0
            return value

        assert [Decimal(item[v]) for v in ("usd_unit", "usd_5", "usage_5_usd")] == [
            tier(need),
            need * tier(need),
            5 * n * tier(5 * n),
        ]
    assert sum(Decimal(x["usd_5"]) for x in bill) == Decimal("73.5372")


def run(path, bom=None):
    assert path.is_file(), "missing native Pocket XML export"
    xml = ET.parse(path)
    tab = rows(HERE / "parts.csv")
    parts = {p["ref"]: p for p in tab}
    cs = xml.findall("./components/comp")
    assert len(tab) == len(parts) == len(cs) == 62
    assert {c.get("ref") for c in cs} == set(parts)
    assert parts["J3"]["mpn"] == "533980271", "4227 plug requires 1.25 mm PicoBlade"
    assert parts["J1"]["mpn"] == "B2B-PH-SM4-TB(LF)(SN)"
    assert parts["J2"]["mpn"] == "FH12-18S-0.5SH(55)"
    types = {
        (v.get("ref"), v.get("pin")): v.get("pintype")
        for v in xml.findall("./nets/net/node")
    }
    assert (
        types["U1", "34"] == "open_collector" and types["J2", "11"] == "bidirectional"
    )
    assert [parts[f"C{i}"]["value"] for i in range(1, 27)] == ["15p"] * 2 + [
        "4.7u"
    ] * 3 + ["100n"] * 12 + ["10u"] * 2 + ["100n"] + ["22u"] * 3 + [
        "10u",
        "100n",
        "10u",
    ]
    assert [parts[f"R{i}"]["value"] for i in range(1, 9)] == [
        "1k",
        "33R",
        "1k",
        "10k",
        "100k",
        "33R",
        "33R",
        "1k",
    ]
    assert len(xml.findall("./design/sheet")) == 4
    for c in cs:
        r = c.get("ref")
        m = parts[r]
        assert (
            c.findtext("value") == m["value"]
            and c.findtext("footprint") == m["footprint"]
        ), r
        if m["fit"] == "fit":
            for k, v in [("MPN", "mpn"), ("CandidateCode", "code")]:
                assert c.findtext(f'fields/field[@name="{k}"]') == m[v], (r, k)
    if bom:
        bu = rows(bom)
        assert len(bu) == 54 and {v["Reference"] for v in bu} == {
            k for k, x in parts.items() if x["fit"] == "fit"
        }
        for x in bu:
            m = parts[x["Reference"]]
            assert [
                x[c] for c in ("MPN", "CandidateCode", "Footprint", "QUANTITY")
            ] == [m["mpn"], m["code"], m["footprint"], "1"]
    verify_catalog(parts)
    verify_costs(parts, rows(HERE / "assembly-screen.csv"))
    pairs = {}
    names = set()
    for g in xml.findall("./nets/net"):
        full = g.get("name")
        name = full.rsplit("/", 1)[-1]
        ns = g.findall("node")
        assert ns
        if len(ns) == 1:
            assert full.startswith("unconnected-") and "no_connect" in ns[0].get(
                "pintype", ""
            ), full
            name = "NC"
        else:
            assert name not in names and name != "NC"
            names.add(name)
        for node in ns:
            key = node.get("ref"), node.get("pin")
            assert key not in pairs
            pairs[key] = name
    verify(pairs)
    bugs = [
        ("J2", "18", "NC"),
        ("J2", "10", "CARD_CS_N"),
        ("U2", "3", "GND"),
        ("U1", "46", "SYS_3V3"),
        ("U1", "60", "KEY_UP"),
        ("U3", "10", "GND"),
        ("TP7", "1", "SYS_3V3"),
        ("SW3", "1", "KEY_UP"),
        ("L1", "1", "CORE_LX"),
        ("U1", "61", "NC"),
    ]
    for r, p, n in bugs:
        try:
            verify({**pairs, (r, p): n})
        except AssertionError:
            continue
        raise AssertionError((r, p, n))
    print(
        f"Pocket: {len(cs)} symbols, {len(pairs)} terminals, {len(names)} wired nets, 31 open pins. 256 key states, {len(bugs)} rejected mutations. 54 fitted parts, 21 catalog entries."
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
