"""Do not call an early dropout a successful stop or a retry a new demand."""

import unittest
from collections import Counter

from check import HERE, export


class Sweep(unittest.TestCase):
    def test_failure_population(self):
        from vectors import sweep

        rows = sweep(export(HERE))
        self.assertEqual(len(rows), 296)
        self.assertEqual(len({(r["pins"], r["value"], r["stop"]) for r in rows}), 296)
        self.assertEqual(Counter(r["scope"] for r in rows), {"pin": 96, "package": 200})
        self.assertTrue(all(r["idle"] == "00" and r["fresh"] == "11" for r in rows))
        self.assertNotIn("11", {r["cut"] for r in rows})
        self.assertEqual({r["cut"] for r in rows}, {"00", "01", "10"})
        self.assertEqual(
            [(r["pins"], r["value"], r["stop"]) for r in rows if r["held"] == "11"],
            [("U8.5 U8.6 U8.8 U8.9", "1001", "release")],
        )
        restored = [r for r in rows if r["restored"] == "11"]
        self.assertEqual(len(restored), 9)
        self.assertTrue(
            all(
                r["pins"].split()[0] == "U11.1"
                and r["value"][0] == "1"
                and r["stop"] == "release"
                for r in restored
            )
        )
        self.assertTrue(all(r["retry"] == "00" for r in rows))
        self.assertTrue(any(r["failed"] != "11" for r in rows))
