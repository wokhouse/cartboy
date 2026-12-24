"""Acceptance invariants for the exact KiCad XML and six-layer pilot. Run on control first."""

import csv, sys, unittest
from pathlib import Path
from xml.etree import ElementTree as E

board, xml = map(Path, sys.argv[1:3])
sys.argv = sys.argv[:1]
tree = E.parse(xml)
pins = {}
for net in tree.findall(".//nets/net"):
    for p in net.findall("node"):
        key = p.get("ref") + "." + p.get("pin")
        assert key not in pins, key
        pins[key] = (
            "NC"
            if net.get("name").startswith("unconnected-")
            else net.get("name").split("/")[-1]
        )
components = {c.get("ref"): c for c in tree.findall(".//components/comp")}


class Design(unittest.TestCase):
    def expect(self, net, keys, exact=False):
        group = {k for k, x in pins.items() if x == net}
        want = set(keys.split())
        if exact:
            self.assertEqual(group, want)
        self.assertFalse(want - group, (net, want - group))

    def test_1578(self):
        self.assertEqual(
            {k: v for k, v in pins.items() if k.startswith(("J102.", "J103."))},
            {"J102.1": "PACK", "J102.2": "GND", "J103.1": "TS", "J103.2": "GND"},
        )
        self.assertEqual(components["J102"].findtext("value"), "B2B-PH-SM4-TB(LF)(SN)")
        self.assertEqual(components["J103"].findtext("value"), "103JT-025 lands")
        self.assertEqual(components["R124"].findtext("value"), "47k")
        self.assertEqual(components["R112"].findtext("value"), "820Ω")

    def test_supply(self):
        self.assertEqual(
            [components[k].findtext("value") for k in ("R17", "R18")], ["1.05M", "187k"]
        )
        self.expect("SYS_3V3", "R17.1 U2.4 U2.5 R2.1 U1.53")
        self.expect("SYS_FB", "U2.3 R17.2 R18.1", True)

    def test_filters(self):
        self.expect("VINA_GAME", "U2.1 C20.1", True)
        self.expect("VINA_CTRL", "U106.8 C114.1", True)
        self.expect("SYS", "U106.7 U106.6 U106.5 C113.1")
        self.expect("PACK", "U2.10 U2.11 U2.13")

    def test_charge_isolation(self):
        self.expect("VBUS", "U119.1 Q101.3 J4.2 J4.11 R13.1 D102.2")
        self.expect("VIN_CHG", "U119.5 U119.6 C110.1 U105.10", True)
        self.expect("FEED", "Q102.3 U119.3 R114.2 R115.1", True)
        self.expect("REG_EN", "SW1.2 Q102.1 R5.1 R113.1 R116.1")
        self.expect("GAME_EN", "U2.12 R113.2 C116.1", True)
        self.expect("CE_N", "Q101.6 U105.4 RN104.1", True)

    def test_cutoff(self):
        self.expect("PACK", "U120.1 U120.2 U120.4 J102.1 U105.2")
        self.expect("PROTECTED", "U120.7 U120.8 U101.6 C101.1", True)
        self.expect("ISO", "U120.3 R118.1 U118.12", True)
        self.expect("ARM", "U103.4 U118.15 R119.1", True)
        self.expect("PULSE", "U118.13 U103.24 RN103.4")
        self.expect("GATE", "U118.14 U103.20 U104.2")
        self.expect("CTRL_3V3", "D102.1 U103.6")
        self.expect("VG", "D102.3 U118.4 TP109.1 C117.1")
        self.expect("GUARD_IO", "TP108.1 U118.19", True)

    def test_temperature(self):
        self.expect("TS", "J103.1 U105.6 R120.1 R124.2", True)
        self.expect("TS_HI", "R120.2 U121.1", True)
        self.expect("TS_BUF", "U121.3 U121.4 U117.12 U118.6", True)
        self.expect("TS_ADC", "U117.11 RN113.3 U103.15", True)

    def test_bus(self):
        self.expect("CC1", "J4.4 R121.1 RN111.1")
        self.expect("CC2", "J4.10 R122.1 RN111.4")
        self.expect("BUS_ADC", "U118.7 U103.13 RN113.5 RN111.2")
        self.expect("CE_GATE", "U118.2 U103.21 Q101.1")
        self.expect("CHARGE_OK", "U118.11 R114.1", True)
        self.expect("GAME_MON", "R116.2 R117.1 U118.10", True)

    def test_trip(self):
        self.expect("INHIBIT", "U118.5 Q103.1 R123.2", True)
        self.expect("VG", "R123.1 U118.4")
        self.expect("GND", "Q103.2 Q101.5")
        self.expect("BUCK_EN", "Q103.3 Q101.4 U101.1 RN103.5 RN109.3", True)
        self.expect("CC1_G", "R121.2 U118.8", True)
        self.expect("CC2_G", "R122.2 U118.9", True)
        self.expect("PROBE", "R124.1 U118.1", True)
        for key, code in (("Q103", "C20917"), ("R123", "C25744"), ("R124", "C25792")):
            self.assertEqual(
                components[key].findtext("fields/field[@name='CandidateCode']"), code
            )

    def test_pin_map(self):
        with (board / "pins.csv").open() as file:
            rows = list(csv.DictReader(file))
        expected = {r["ref"] + "." + r["pin"]: r["net"] for r in rows}
        self.assertEqual(len(expected), len(rows))
        self.assertEqual(expected, pins)
        with (board / "parts.csv").open() as file:
            parts = list(csv.DictReader(file))
        self.assertEqual(len(parts), len(components))
        self.assertEqual({r["ref"] for r in parts}, set(components))
        for r in parts:
            c = components[r["ref"]]
            self.assertEqual(c.findtext("value"), r["value"], r["ref"])
            self.assertEqual(c.findtext("footprint"), r["footprint"])
            if r["fit"] == "fit":
                for k, col in [("CandidateCode", "code"), ("MPN", "mpn")]:
                    self.assertEqual(
                        c.findtext(f"fields/field[@name='{k}']"), r[col], r["ref"]
                    )


if __name__ == "__main__":
    unittest.main()
