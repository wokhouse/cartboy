"""Negative controls on placement screens, never on a real board."""

import json
import unittest
from pathlib import Path

from shapely import box

from power import LEGS, Screen, variant


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trials = {k: variant(k) for k in ("origin", "a", "b")}

    def test_paired(self):
        b = self.trials["b"]
        for key in ("out", "return"):
            self.assertLess(b[key]["span"], 2)
            self.assertGreaterEqual(b[key]["width"], 1.2)
            self.assertGreater(b[key]["surface"], b[key]["span"])
            self.assertGreater(
                self.trials["origin"][key]["span"], self.trials["a"][key]["span"]
            )
        for key in ("pack", "negative"):
            self.assertEqual(self.trials["origin"][key]["span"], b[key]["span"])

    def test_saved_windows(self):
        from margins import assess

        saved = json.loads(Path("windows.json").read_text())
        self.assertEqual(saved, self.trials)
        findings = assess(saved["b"])
        self.assertTrue(
            all(item["pad_mm"] > 0.20 and item["window_mm"] > 0.20 for item in findings)
        )
        saved["b"]["return"]["width"] = 2.1
        with self.assertRaises(AssertionError):
            assess(saved["b"])

    def test_plate(self):
        trial = json.loads(Path("b/readback.json").read_text())["sites"]
        key = LEGS["out"]
        self.assertTrue(Screen(trial).search(key, 1.2))
        wall = box(6, 13, 25, 35)
        for face in ("F", "B"):
            limit = Screen(trial)
            limit.reserve[face].append(wall)
            self.assertFalse(limit.search(key, 1.2))

    def test_wrong_net(self):
        trial = json.loads(Path("b/readback.json").read_text())["sites"]
        trial["P102"]["pads"][0]["net"] = "OUT"
        with self.assertRaises(AssertionError):
            Screen(trial).search(LEGS["return"], 1.2)
