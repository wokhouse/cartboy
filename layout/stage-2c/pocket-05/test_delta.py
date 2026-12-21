"""Native readback acceptance, against the frozen baseline rather than requested poses."""

import csv
import json
import math
import unittest
from collections import Counter
from pathlib import Path


def load(name=""):
    return json.loads(Path(name + "readback.json").read_text())


def span(s, a, b):
    def point(tag):
        r, p = tag.split(".")
        (pad,) = [q for q in s[r]["pads"] if q["pin"] == p]
        return pad

    x, y = point(a), point(b)
    assert x["net"] == y["net"]
    return math.dist(x["pos"], y["pos"])


class Pocket(unittest.TestCase):
    def setUp(self):
        self.data = load()
        self.s = self.data["sites"]
        self.old = load("../pocket-04/")["sites"]

    def test_direction(self):
        for key in ("R111", "R112"):
            self.assertEqual(self.s[key]["deg"] % 360, 180)
        self.assertEqual(self.s["R111"]["xy"][1], self.s["R112"]["xy"][1])
        self.assertEqual(self.s["R5"]["deg"] % 180, self.s["C18"]["deg"] % 180)
        for r, p in [("R111", "U105.7"), ("R112", "U105.8"), ("R5", "U2.12")]:
            self.assertLess(span(self.s, r + ".1", p), span(self.old, r + ".1", p))
        for a, b in [("C20.2", "U2.2"), ("C114.1", "U106.8")]:
            self.assertLessEqual(span(self.s, a, b), span(self.old, a, b) + 1e-6)

    def test_sensor(self):
        self.assertGreater(self.s["U104"]["xy"][1], 35.65)
        for t in ("U103.20", "RN109.4"):
            self.assertLess(span(self.s, "U104.2", t), span(self.old, "U104.2", t))

    def test_sources(self):
        for a, b in [("J102.1", "U2.10"), ("J102.3", "U2.2"), ("J102.1", "U105.2")]:
            self.assertLess(span(self.s, a, b), span(self.old, a, b))
        for a, b in [("C102.1", "P101.1"), ("C102.2", "P102.1")]:
            self.assertLess(span(self.s, a, b), 4)

    def test_face(self):
        for x, y, z, w in [
            (1.49, 1.93, 33.01, 35.65),
            (3.38, 3.38, 31.12, 31.12),
            (1.49, 1.49, 33.01, 33.01),
        ]:
            self.assertIn(["Face-study", "Rect", [x, y], [z, w]], self.data["guides"])
        self.assertEqual(self.s["J2"]["deg"] % 360, 180)

    def test_freeze(self):
        self.assertEqual(len(self.s), 135)
        self.assertEqual(self.s.keys(), self.old.keys())
        for r, s in self.s.items():
            t = self.old[r]
            for field in ["group", "subgroup", "fit", "model"]:
                self.assertEqual(s[field], t[field], r)

            def identity(site):
                return Counter((p["id"], p["net"], p["pin"]) for p in site["pads"])

            self.assertEqual(identity(s), identity(t), r)
            if (
                r.startswith("SW")
                or r == "J5"
                or r == "J4"
                or (t["group"].startswith("01 ") and r != "R3")
            ):
                self.assertEqual(s, t, r)
        pairs = list(
            csv.DictReader(Path("../pocket-04/pairs.csv").read_text().splitlines())
        )
        self.assertEqual(len(pairs), 60)
        for row in pairs:
            a, b = row["from_pin"], row["to_pin"]
            self.assertLessEqual(
                span(self.s, a, b), span(self.old, a, b) + 0.000001, (a, b)
            )
