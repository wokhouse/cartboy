"""Independent electrical expectations. Run on a fresh, hierarchy-resolved KiCad XML."""

import csv
import json
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verify_catalog(parts):
    demand = Counter(row["code"] for row in parts.values() if row["fit"] == "fit")
    data = [json.loads(l) for l in (HERE / "catalog.jsonl").read_text().splitlines()]
    assert len(demand) == len(data) == 34 and sum(demand.values()) == 84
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


def netlist():
    schema = ET.parse("actual.xml")
    pin = {}
    for n in schema.findall("./nets/net"):
        for a in n.findall("node"):
            k = a.get("ref") + "." + a.get("pin")
            assert k not in pin
            name = n.get("name")
            pin[k] = (
                "NC" if name.startswith("unconnected-") else name.rsplit("/", 1)[-1]
            )
    return pin


def orient(p, side):
    dp, dm, cc = ("6", "7", "4") if side == "A" else ("8", "5", "10")
    for a, b, c, d, e in [(dp, "7", "3", "R10", "52"), (dm, "6", "4", "R9", "51")]:
        assert p["J4." + a] == p["U4." + b] != "NC", "receptacle pair"
        assert p["U4." + c] == p[d + ".2"] != "NC", "switch pair"
        assert p[d + ".1"] == p["U1." + e] != "NC", "processor pair"
    assert len({p[k] for k in ("J4.6", "J4.7", "U4.3", "U4.4", "U1.51", "U1.52")}) == 6
    assert p["J4." + cc] == p[("R11" if side == "A" else "R12") + ".1"]


class Pocket(unittest.TestCase):
    def setUp(self):
        self.p = netlist()
        self.parts = {
            e.get("ref"): e.findtext("value")
            for e in ET.parse("actual.xml").findall("./components/comp")
        }

    def same(self, name, ids):
        for k in ids.split():
            self.assertEqual(self.p.get(k), name, k)

    def test_data(self):
        self.assertIn("J4", self.parts, "no USB-C port")
        for side in ("A", "B"):
            orient(self.p, side)
            bad = dict(self.p)
            a, b = ("J4.6", "J4.7") if side == "A" else ("J4.8", "J4.5")
            bad[a], bad[b] = bad[b], bad[a]
            self.assertRaises(AssertionError, orient, bad, side)
        self.same("USB_DM", "U1.51 R9.1")
        self.same("USB_DP", "U1.52 R10.1")
        self.same("USB_N", "J4.5 J4.7 D1.1 D1.6 U4.6")
        self.same("USB_P", "J4.6 J4.8 D1.3 D1.4 U4.7")
        self.same("NC", "U4.8 U4.9 J4.3 J4.9")
        self.same(
            "GND", "J4.1 J4.12 J4.13 J4.14 J4.15 J4.16 D1.2 U4.5 U4.2 R11.2 R12.2"
        )
        self.same("CC1", "J4.4 R11.1")
        self.same("CC2", "J4.10 R12.1")
        for i in (9, 10, 11, 12):
            self.assertEqual(self.parts["R" + str(i)], "27R" if i < 11 else "5k1")

    def test_supply(self):
        self.assertEqual(
            {k for k, n in self.p.items() if n == "VBUS"},
            {"J4.2", "J4.11", "R13.1", "D1.5", "C27.1"},
        )
        self.same("CELL_IN", "J1.1 U2.10 SW1.3")
        self.same("SYS_3V3", "U4.1 U5.5 U1.53 R15.1 R16.1 U2.4 J5.4 J2.6")
        self.same("GND", "J1.2 U5.2 C27.2 R14.2")
        self.same("BUS_400", "U5.3 U5.4 R13.2 R14.1")
        self.same("USB_EN_N", "U5.6 U4.10 R15.2")
        self.same("BUS_OK", "U5.1 U1.37 R16.2")
        self.same("SYS_FB", "U2.3 R17.2 R18.1")

    def test_recovery(self):
        self.same("RUN_N", "SW11.1 U1.26 TP5.1")
        self.same("BOOT_N", "SW10.1 R3.2 TP6.1")
        self.same("BOOT_CS_N", "U1.60 R3.1")
        self.same("GND", "SW10.2 SW11.2")
        self.same("AUX_TX", "U1.12 TP7.1")
        self.same("AUX_RX", "U1.13 TP8.1")

    def test_panel(self):
        self.same(
            "GND", "J2.5 J2.22 J2.MP " + " ".join("J2." + str(i) for i in range(7, 16))
        )
        self.same("SYS_3V3", "J2.1 J2.3 J2.4 J2.6")
        self.same("LCD_DC", "J2.16 U1.33")
        self.same("LCD_CS_N", "J2.18 U1.28 R19.2")
        self.same("LCD_RST_N", "J2.20 U1.34 R20.2")
        self.same("NC", "J2.19")
        self.same("BL_PWM", "U1.35 Q1.1 R21.1")
        self.same("LED_K", "J2.2 R22.1")
        self.same("LED_SW", "Q1.3 R22.2")

    def test_card(self):
        self.same("CARD_CS_N", "J5.2 U1.32 R23.2")
        self.same("CARD_MISO", "J5.7 U1.27 RN3.7")
        self.same("BUS_SCK", "R6.2 J2.17 J5.5")
        self.same("BUS_MOSI", "R7.2 J2.21 J5.3 RN3.6")
        self.same("GND", "J5.SH J5.6")
        self.same("NC", "J5.9 J5.10")

    def test_catalog(self):
        records = list(csv.DictReader((HERE / "parts.csv").read_text().splitlines()))
        verify_catalog({row["ref"]: row for row in records})
        schem = ET.parse("actual.xml")
        items = {node.get("ref"): node for node in schem.findall("./components/comp")}
        self.assertEqual(len(schem.findall("./design/sheet")), 6)
        self.assertEqual(len(items), len(records))
        for row in records:
            c = items[row["ref"]]
            self.assertEqual(c.findtext("value"), row["value"])
            self.assertEqual(c.findtext("footprint"), row["footprint"])
            props = {e.get("name"): e.get("value", "") for e in c.findall("property")}
            self.assertEqual(props.get("MPN", ""), row["mpn"])
            self.assertEqual(props.get("CandidateCode", ""), row["code"])

    def test_static(self):
        # No dynamic, leakage, temperature coefficient or trace drop allowance here.
        for ref, val in [
            ("R13", "91k"),
            ("R14", "10k"),
            ("R15", "4k7"),
            ("R16", "4k7"),
            ("R17", "976k"),
            ("R18", "180k"),
        ]:
            self.assertEqual(self.parts[ref], val)
        for f, h, l in product((0.495, 0.505), (0.999, 1.001), (0.999, 1.001)):
            self.assertTrue(3.135 < f * (1 + 976 * h / (180 * l)) < 3.30)
        for h, l in product((0.99, 1.01), repeat=2):
            ratio = 1 + 91 * h / (10 * l)
            self.assertLess(0.404 * ratio, 4.4)
            self.assertGreater(0.387 * ratio, 3.8)

    def test_map(self):
        panel = list(csv.DictReader((HERE / "display.csv").read_text().splitlines()))
        self.assertEqual(len(panel), 22)
        for num, row in enumerate(panel, 1):
            self.assertEqual(str(num), row["panel_pin"])
            self.assertEqual(str(num), row["J2"])
            self.assertEqual(float(row["x_mm_from_left"]), 53.25 - 0.5 * (num - 1))
            self.assertEqual(row["net"], self.p["J2." + str(num)])

    def test_table(self):
        with open("pins.csv") as h:
            records = list(csv.DictReader(h))
        self.assertEqual(len(records), len(self.p))
        self.assertEqual(
            {z["ref"] + "." + z["pin"]: z["signal"] for z in records}, self.p
        )


if __name__ == "__main__":
    unittest.main()
