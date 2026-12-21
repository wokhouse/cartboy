"""Mechanical contract against saved native data. Old placement is a collision control."""

import json
import unittest
from pathlib import Path


class FitTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(
            Path("integration.json").is_file(), "missing physical clearances"
        )
        self.d = json.loads(Path("integration.json").read_text())

    def test_mounts(self):
        self.assertEqual(set(self.d["mounts"]), {"H1", "H2", "H3", "H4"})
        for k, t in self.d["mounts"].items():
            for v in (
                "head",
                "spacer",
                "boss",
                "sweep",
                "rim",
                "F_Cu",
                "B_Cu",
                "In1_Cu",
                "In2_Cu",
            ):
                self.assertGreater(t[v], 0, (k, v))
            self.assertGreaterEqual(t["rim"], 1.0)
        self.assertLess(self.d["flush_boss_control"], 0)

    def test_wires(self):
        self.assertGreater(self.d["wire"]["clearance"], 0)
        self.assertLess(self.d["wire"]["old_riser_control"], 0)

    def test_motion(self):
        self.assertEqual(self.d["ribbon"]["samples"], 1920)
        self.assertGreater(self.d["ribbon"]["to_bore"], 14)
        self.assertTrue(all(t[0] > 0 for t in self.d["clearance"].values()))

    def test_no_release(self):
        self.assertEqual(self.d["order"], "HOLD")
        self.assertFalse(self.d["sample_verified"])


if __name__ == "__main__":
    unittest.main()
