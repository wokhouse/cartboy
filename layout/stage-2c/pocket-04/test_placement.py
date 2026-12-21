"""Run on the saved 2c.04 candidate, not on a table of requested positions."""

import csv
import json
import math
import unittest
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def csvrows(path):
    return list(csv.DictReader(Path(path).read_text().splitlines()))


class Placement(unittest.TestCase):
    def setUp(self):
        self.old = read("../origin/readback.json")["sites"]
        self.now = read("readback.json")["sites"]

    def test_only_translate(self):
        self.assertEqual(len(self.old), 135)
        self.assertEqual(self.now.keys(), self.old.keys())
        for r, s in self.now.items():
            orig = self.old[r]
            for key in ("ref", "face", "deg", "fit", "model", "group", "subgroup"):
                self.assertEqual(orig[key], s[key], r)

            def local(obj):
                return {
                    p["id"]: (
                        p["pin"],
                        p["net"],
                        p["faces"],
                        tuple(round(v - a, 6) for v, a in zip(p["pos"], obj["xy"])),
                    )
                    for p in obj["pads"]
                }

            self.assertEqual(local(orig), local(s), r)
            if r.startswith(("TP", "J", "SW")) or r in [
                "U104",
                "C109",
                "D101",
                "U101",
                "C101",
                "C102",
                "L101",
                "U1",
                "L1",
                "Y1",
                "U2",
                "U105",
                "U106",
            ]:
                self.assertEqual(orig, s, r)

    def test_project_knobs(self):
        for key in ["Pocket.kicad_pro", "Pocket.kicad_dru", "pins.csv", "parts.csv"]:
            self.assertEqual(
                Path(key).read_bytes(), Path("../pocket-03", key).read_bytes()
            )

    def test_both_legs(self):
        def pad(sites, r, p):
            (point,) = [v["pos"] for v in sites[r]["pads"] if v["pin"] == p]
            return point

        for p, r in [("1", "P101"), ("2", "P102")]:
            dist = [
                math.dist(pad(s, "C102", p), pad(s, r, "1"))
                for s in [self.old, self.now]
            ]
            self.assertLess(dist[1], dist[0] * 0.60, (r, dist))

    def test_not_02(self):
        rows = csvrows("pairs.csv")
        baseline = csvrows("../pocket-03/pairs.csv")
        self.assertEqual(len(rows), 60)
        for r, b in zip(rows, baseline, strict=True):
            for k in ["from_pin", "to_pin", "net"]:
                self.assertEqual(r[k], b[k])
            self.assertEqual(float(r["prior_mm"]), float(b["new_mm"]))
            self.assertLessEqual(float(r["change_mm"]), 0, r)

    def test_axis(self):
        for r, t, i in [
            ("C18", "C19", 0),
            ("R19", "R20", 1),
            ("R21", "Q1", 1),
            ("C24", "R22", 1),
        ]:
            self.assertEqual(self.now[r]["xy"][i], self.now[t]["xy"][i], r)

    def test_edge(self):
        def band(path):
            return {
                s["ref"]
                for s in csvrows(path + "setbacks.csv")
                if s["inside_2_5"] == "True"
            }

        self.assertEqual(band(""), band("../pocket-03/"))
        self.assertGreaterEqual(read("measures.json")["gap_body_land"][0], 0.57)
