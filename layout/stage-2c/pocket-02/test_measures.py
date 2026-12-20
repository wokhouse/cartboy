"""Check the measured handoff, not just the input table."""

import csv
import json
import unittest
from pathlib import Path


class Measures(unittest.TestCase):
    def test_screen(self):
        self.assertTrue(Path("measures.json").is_file(), "missing measured placement")
        d = json.loads(Path("measures.json").read_text())
        self.assertEqual(d["placement_clashes"], [])
        self.assertEqual(d["uncut_opens"], 441)
        self.assertEqual(d["shorter"] + d["unchanged"] + d["longer"], 60)
        self.assertEqual(d["longer"], 2)
        self.assertGreater(d["shorter"], 0)
        self.assertGreater(d["worst_initial_mm"], d["worst_study_mm"])
        self.assertEqual(d["air_bore_xy_mm"], [18, 5.41])
        self.assertEqual(d["nondefault_gaps"], 8)
        self.assertGreater(d["min_box_gap_mm"], 0)
        self.assertGreater(d["min_body_land_gap_mm"], 0)
        self.assertLess(d["footprints_mm2"], d["trial_area_mm2"])
        self.assertEqual(len(d["trial_lanes"]), 10)
        for r in d["trial_lanes"]:
            self.assertGreater(r["gap_mm"], 0, r)

    def test_dimensions(self):
        self.assertTrue(
            Path("dimensions.csv").exists(), "missing measured group dimensions"
        )
        with open("dimensions.csv") as f:
            blocks = list(csv.DictReader(f))
        self.assertEqual(len(blocks), 13)
        self.assertEqual(sum(int(r["fit"]) for r in blocks), 118)
        self.assertEqual(sum(int(r["bare"]) for r in blocks), 17)
        with open("groups.csv") as f:
            want = list(csv.DictReader(f))
        for r in blocks:
            self.assertEqual(
                sorted(r["refs"].split()),
                sorted(p["ref"] for p in want if p["group"] == r["name"]),
            )
            self.assertAlmostEqual(
                float(r["right"]) - float(r["left"]), float(r["width_mm"]), 4
            )
            self.assertAlmostEqual(
                float(r["bottom"]) - float(r["top"]), float(r["height_mm"]), 4
            )


if __name__ == "__main__":
    unittest.main()
