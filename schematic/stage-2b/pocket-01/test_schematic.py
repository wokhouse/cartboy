"""Exercise the real footprint reader and the manufacturer-to-carrier mapping."""

import unittest

from check import HERE, pins, rows


class Carrier(unittest.TestCase):
    def test_cable(self):
        import land

        cable = rows(HERE / "display.csv")
        land.contact_map(cable, pins())
        swapped = [dict(v, Hirose_J2=v["EYESPI"]) for v in cable]
        with self.assertRaises(AssertionError):
            land.contact_map(swapped, pins())
        bad = [
            dict(v, display_X2="MISO") if v["display_X2"] == "VIN" else v for v in cable
        ]
        with self.assertRaises(AssertionError):
            land.contact_map(bad, pins())

    def test_local_pads(self):
        import land

        parts = {p["ref"]: p for p in rows(HERE / "parts.csv")}
        land.footprints(parts, pins())
        bad = {**parts, "J2": parts["J1"]}
        with self.assertRaises(AssertionError):
            land.footprints(bad, pins())

    def test_power_and_links(self):
        import land

        actual = pins()
        land.constraints(actual)
        for p, n in [
            (("U2", "13"), "GND"),
            (("U1", "26"), "KEY_UP"),
            (("TP7", "1"), "SWDIO"),
            (("J2", "11"), "SYS_3V3"),
        ]:
            with self.assertRaises(AssertionError):
                land.constraints({**actual, p: n})

    def test_five_board_counts(self):
        import check

        parts = {r["ref"]: r for r in rows(HERE / "parts.csv")}
        bill = rows(HERE / "assembly-screen.csv")
        self.assertTrue(hasattr(check, "verify_costs"), "screen does not replay prices")
        check.verify_costs(parts, bill)
        for key, val in [
            ("usd_5", "0"),
            ("refs", "Y1"),
            ("pooled", "1"),
            ("mpn", "wrong"),
        ]:
            bad = [{**bill[0], key: val}, *bill[1:]]
            with self.assertRaises(AssertionError):
                check.verify_costs(parts, bad)
