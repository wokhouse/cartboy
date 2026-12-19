"""Cost the actual package population, not a subtotal of added orders."""

import unittest
from decimal import Decimal as D

from check import HERE, rows


class Register(unittest.TestCase):
    def test_compare_with_frozen_tiers(self):
        from register import tables, totals

        parts = rows(HERE / "parts.csv")
        offers = tables(parts)
        price = {r["code"]: r for r in offers["pricing.csv"]}
        self.assertEqual(len(price), 36)
        self.assertEqual(
            [
                price[c]["pooled_n"]
                for c in (
                    "C5212335",
                    "C19269772",
                    "C874126",
                    "C2680319",
                    "C3235557",
                    "C5217079",
                    "C1525",
                    "C25803",
                )
            ],
            [14, 14, 25, 7, 5, 7, 85, 75],
        )
        self.assertEqual(price["C95204"]["pooled_n"], 40)
        self.assertFalse({"R31", "C28"} & {r["ref"] for r in parts})
        self.assertIn("Standard Only", price["C2680319"]["service"])
        self.assertEqual(len(offers["non-passive-bom.csv"]), 22)
        self.assertEqual(
            sum(x["unit_USD"] for x in offers["non-passive-bom.csv"]), D("11.1068")
        )
        self.assertEqual(totals(offers), (D("12.1457"), D("13.76482")))
        self.assertEqual(offers["budget.csv"][-1]["positions"], 31)
        self.assertEqual(
            sum(b["cost_USD"] for b in offers["budget.csv"]), totals(offers)[0]
        )

    def test_outside_tier(self):
        from register import price

        t = [(1, 3, 3), (5, -1, 1)]
        for n in (0, -1, 4, 7):
            with self.assertRaises(ValueError):
                price(t, n, 6)
        with self.assertRaises(ValueError):
            price(t + t, 1, 6)

    def test_integer_tier(self):
        from register import price

        self.assertIsInstance(price([(1, 9, 1)], 5, 6), D)

    def test_missing_support_and_wrong_part_are_not_savings(self):
        from register import tables

        parts = rows(HERE / "parts.csv")
        for bad in (
            parts[:-1],
            [x for x in parts if x["ref"] != "U16"],
            parts + [parts[-1]],
            [{**x, "mpn": "SN74HC02"} if x["ref"] == "U11" else x for x in parts],
        ):
            with self.assertRaises(ValueError):
                tables(bad)
