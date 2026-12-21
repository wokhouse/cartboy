"""Cross-check the delivery tables without trusting the placement targets."""

import csv
import json
import math
import unittest
from pathlib import Path


def rows(file):
    return list(csv.DictReader(Path(file).read_text().splitlines()))


class Comparison(unittest.TestCase):
    def test_inventory(self):
        sites = rows("audit.csv")
        self.assertEqual(len(sites), 135)
        self.assertEqual(
            {r["ref"] for r in sites}, {r["ref"] for r in rows("origin/groups.csv")}
        )
        self.assertEqual(len({r["owner"] for r in sites}), 13)
        self.assertTrue(all(r["reason"] and r["constraint"] for r in sites))
        self.assertTrue(
            all(r["b_move_mm"] == "0.0" for r in sites if r["constraint"] == "fixed")
        )
        self.assertEqual(len(rows("neighbours.csv")), 39)

    def test_pins(self):
        for k in ["origin", "a", "b"]:
            sites = json.loads(Path(k, "readback.json").read_text())["sites"]
            for r in rows("links.csv"):

                def pad(name):
                    ref, pin = name.split(".")
                    (p,) = [j for j in sites[ref]["pads"] if j["pin"] == pin]
                    return p["pos"]

                self.assertAlmostEqual(
                    float(r[k + "_mm"]),
                    math.dist(pad(r["from_pin"]), pad(r["to_pin"])),
                    places=4,
                )
            self.assertEqual(len(rows(k + "/pairs.csv")), 60)

    def test_alignment(self):
        by = {r["line"]: r for r in rows("lines.csv") if r["variant"] == "b"}
        for key in [
            "core north",
            "ribbon",
            "card edge",
            "game input",
            "service 1",
            "service 2",
        ]:
            self.assertEqual(float(by[key]["offset_range_mm"]), 0)
        self.assertEqual(float(by["core north"]["gap_range_mm"]), 0)
        self.assertEqual(len(rows("spans-all.csv")), len(rows("origin/spans.csv")))
