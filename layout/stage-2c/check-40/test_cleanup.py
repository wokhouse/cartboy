"""Acceptance on actual 39R or 40R KiCad films, never on a route proposal."""

import csv
import json
import math
import sys
import unittest
from pathlib import Path

from shapely import Point, get_parts

stage = Path(sys.argv[1])
results = Path(sys.argv[2])
sys.path.insert(0, str(Path("../tools").resolve()))
import foil


def rows(name):
    with (results / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


class Cleanup(unittest.TestCase):
    def test_forks(self):
        self.assertEqual([r["net"] for r in rows("gaps") if r["type"] == "TT"], [])

    def test_small_ring_gaps(self):
        self.assertEqual(
            sorted(
                {
                    r["net"]
                    for r in rows("gaps")
                    if r["type"] != "TT" and float(r["gap_mm"]) < 0.09
                }
            ),
            [],
        )

    def test_retraced(self):
        self.assertEqual(len(rows("overlap")), 0)

    def test_stubs(self):
        self.assertEqual(len(rows("in-drill")), 0)

    def test_bypass(self):
        parts = json.loads(Path("scene.json").read_bytes())["parts"]
        c = parts["C113"]
        self.assertGreater(min(c["body"][:2]), 2.5)
        p = {r[0]: r[-1] for r in foil.load("saved-pads.json")["pads"]}
        for pin, end in [("1", "5"), ("2", "3")]:
            self.assertLess(math.dist(p["C113." + pin], p["U106." + end]), 2)

    def test_ground(self):
        g, ph, nh = foil.board()
        self.assertEqual(g.circuits(foil.load("saved-pads.json")["pads"]), ({}, []))
        seat = Point(1.86, 37.65)
        window = foil.plot("F", "Mask")[0]
        self.assertTrue(
            window.covers(seat.buffer(0.535)), "no local exposed UPDI return"
        )
        (actual,) = [p for p in get_parts(window) if p.contains(seat)]
        self.assertLess(actual.area, 1.0)
        self.assertGreater(actual.distance(foil.plot("F", "Paste")[0]), 0.25)
        self.assertGreater(min(actual.distance(o) for o, _, _ in ph + nh), 0.25)
        (i,) = g.locate("F", seat)
        self.assertEqual(g.owners[g.root(i)], {"GND"})
        self.assertTrue(g.objs["F"][i[1]].covers(actual.buffer(0.08)))
        for ref in ["TP108.1", "TP109.1"]:
            (pad,) = [a for a in foil.load("saved-pads.json")["pads"] if a[0] == ref]
            self.assertLess(math.dist(seat.coords[0], pad[-1]), 4)


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
