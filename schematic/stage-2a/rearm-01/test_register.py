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
        self.assertEqual(len(price), 33)
        self.assertEqual(len(offers["non-passive-bom.csv"]), 16)
        self.assertEqual(
            [price[c]["pooled_n"] for c in ("C42406136", "C1525")], [7, 65]
        )
        self.assertEqual(totals(offers), (D("10.3668"), D("11.78210")))
        self.assertEqual(offers["budget.csv"][-1]["positions"], 23)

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
