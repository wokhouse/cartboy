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
        self.assertEqual(len(price), 35)
        self.assertEqual(
            [
                price[c]["pooled_n"]
                for c in (
                    "C5212335",
                    "C19269772",
                    "C874126",
                    "C2680319",
                    "C3235557",
                    "C1525",
                    "C25803",
                )
            ],
            [14, 14, 25, 7, 5, 85, 75],
        )
        self.assertIn("Standard Only", price["C2680319"]["service"])
        self.assertEqual(len(offers["non-passive-bom.csv"]), 21)
        self.assertEqual(
            sum(x["unit_USD"] for x in offers["non-passive-bom.csv"]), D("10.9482")
        )
        self.assertEqual(totals(offers), (D("12.0106"), D("13.56628")))
        self.assertEqual(offers["budget.csv"][-1]["positions"], 31)

    def test_missing_support_and_wrong_part_are_not_savings(self):
        from register import tables

        parts = rows(HERE / "parts.csv")
        for bad in (
            parts[:-1],
            parts + [parts[-1]],
            [{**x, "mpn": "SN74HC02"} if x["ref"] == "U11" else x for x in parts],
        ):
            with self.assertRaises(ValueError):
                tables(bad)
