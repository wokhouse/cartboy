"""Counterexamples use pin coordinates reopened from the placement."""

import copy
import json
import unittest
from pathlib import Path


class Mechanical(unittest.TestCase):
    def setUp(self):
        self.board = json.loads(Path("readback.json").read_text())

    def test_pose(self):
        from flex import check

        m = check(self.board)
        self.assertEqual(m["corners"], 64)
        self.assertGreater(m["slot_gap"], 0)
        self.assertGreater(m["component_gap"], 0)
        self.assertLess(m["miss_wide"], 0)
        self.assertLess(m["old_top"], 0.4)
        self.assertLess(m["contacts"], 0)
        self.assertEqual(m["pin1_x"], 24.5)
        self.assertEqual(m["pin30_x"], 10)
        self.assertGreater(m["fold_mm"][0], m["front_straight_min"])
        self.assertEqual(m["top_mm"], m["side_mm"])

    def test_old_footprint_and_reversed_pin(self):
        from flex import check

        with self.assertRaises(AssertionError):
            check(json.loads(Path("../pocket-04/readback.json").read_text()))
        for change in ["pin", "edge", "body", "barrel"]:
            bad = copy.deepcopy(self.board)
            if change == "pin":
                bad["sites"]["J2"]["pads"][0]["pos"][0] += 0.5
            if change == "edge":
                next(i for i in bad["guides"] if i[1] == "Arc")[2][0] += 0.7
            if change == "body":
                bad["sites"]["J3"]["court"] = [17, 25, 20, 32]
            if change == "barrel":
                bad["sites"]["J4"]["holes"].append([[17, 37.75], [17, 37.75], 0.6])
            with self.assertRaises(AssertionError, msg=change):
                check(bad)

    def test_leads(self):
        from carrier import examine

        m = examine(self.board)
        self.assertGreater(m["low_axis_overlap"], 0)
        self.assertAlmostEqual(m["gap"], 1.75)
        self.assertGreater(m["clear"], 0.05)
        self.assertLess(m["shorter"]["total"], m["wire_total"])
        self.assertGreater(m["shorter"]["minimum"], 0)
        self.assertGreater(m["shorter"]["socket_margin"], 0)
        self.assertLess(m["turns"][0], 0)
        self.assertGreater(m["turns"][1], 0)
        for ref in ["SW10", "J3"]:
            bad = copy.deepcopy(self.board)
            bad["sites"][ref]["court"] = [1, 17, 11, 26]
            if ref == "SW10":
                bad["sites"][ref]["xy"] = [10, 26]
            with self.assertRaises(AssertionError):
                examine(bad)

    def test_insertion(self):
        from flex import stroke

        m = stroke(self.board)
        self.assertLess(m["locked_gap"], 0)
        self.assertGreater(m["free_gap"], 0.10)
        self.assertGreater(m["min_straight"], 0)
        self.assertEqual(m["samples"], 64 * 15)
        self.assertLess(m["old_cap_margin"], 0)
        self.assertEqual(m["stencil_width_delta"], 0.02)
        bad = copy.deepcopy(self.board)
        bad["sites"]["C26"]["court"] = [22.505, 26.155, 25.995, 28.205]
        with self.assertRaises(AssertionError):
            stroke(bad)
