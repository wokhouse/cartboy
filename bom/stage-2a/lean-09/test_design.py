import unittest
from decimal import Decimal as D
from pathlib import Path


class Inventory(unittest.TestCase):
    def test_pin_graph_and_pool(self):
        self.assertTrue(Path("design.py").is_file(), "no inventory transformation yet")
        import design as d

        base, sel, port = [d.candidate(v) for v in d.VERSIONS]
        self.assertEqual(d.cost(base)[0]["each"], D("11.22332"))
        self.assertEqual(set(base) - set(sel), {"U2", "C5", "R2", "R3"})
        self.assertEqual(set(sel) - set(port), {"U11", "C22"})
        self.assertEqual(set(port) - set(sel), {"Q3"})
        for v, items, total in zip(
            d.VERSIONS, (base, sel, port), (65, 61, 60), strict=True
        ):
            self.assertEqual(len(items), total)
            d.check(items, v)
            self.assertEqual(
                items["U14"]["pins_by_number"], "usb 0 feed nc_slew vinchg vinchg"
            )
            summary, quotes = d.cost(items)
            self.assertEqual(sum(row["demand"] for row in quotes), 5 * total)
            self.assertEqual(summary["placements"], total)
            self.assertEqual(len(items["U3"]["pins_by_number"].split()), 28)
            if v != d.VERSIONS[0]:
                self.assertEqual(
                    items["RN1"]["pins_by_number"], "want window a b fb fb 0 0"
                )
                self.assertEqual(
                    items["U3"]["pins_by_number"].split()[1],
                    "sense_n" if v == "select" else "spent_n",
                )
                self.assertEqual(items["R1"]["code"], "C861536")
            for k in ("U5", "U6", "U7", "U10", "U12", "U13", "U14", "R32", "Q2"):
                self.assertEqual(items[k], base[k])
        self.assertEqual(port["Q3"]["pins_by_number"], "deny 0 accept")
        self.assertEqual(
            port["RN10"]["pins_by_number"], "lead lead_s gate hot_b 0 accept 0 lead_s"
        )
        self.assertTrue(
            d.cost(port)[0]["each"] < d.cost(sel)[0]["each"] < d.cost(base)[0]["each"]
        )

    def test_corrupt_variants_rejected(self):
        import design as d

        for ref, field, value in [
            ("U3", "pins_by_number", "clk " * 28),
            ("U7", "pins_by_number", "out out want pack 0 nc_ct lead lead 0"),
            ("RN1", "pins_by_number", "want window a b 0 0 0 0"),
            ("R1", "mpn", "RT0603BRD076K49L"),
            ("U14", "qty", "2"),
        ]:
            items = d.candidate("mcu")
            items[ref][field] = value
            with self.assertRaises(ValueError):
                d.check(items, "mcu")
        for demand, stock, prices in [
            (10, 9, [[1, -1, D(1)]]),
            (1, 1, []),
            (1, 2, [[1, -1, D(1)], [1, 2, D(2)]]),
        ]:
            with self.assertRaises(ValueError):
                d.price(demand, stock, prices)
        self.assertEqual(d.price(9, 9, [[1, 9, D(1)], [10, -1, D(".7")]]), D(1))
        self.assertEqual(d.price(10, 10, [[1, 9, D(1)], [10, -1, D(".7")]]), D(".7"))

    def test_sense_never_directly_loads_live_cancellation_input(self):
        import design as d

        p = d.check(d.candidate("select"), "select")
        self.assertEqual(set(p["spent_n"]), {("U8", "8"), ("U11", "3"), ("RN10", "3")})
        self.assertEqual(set(p["sense_n"]), {("U3", "2"), ("RN10", "6")})
        self.assertEqual(set(p["kill"]), {("U11", "5"), ("U3", "27"), ("RN8", "1")})
        self.assertEqual(
            set(d.check(d.candidate("mcu"), "mcu")["spent_n"]),
            {("U8", "8"), ("U3", "2")},
        )
