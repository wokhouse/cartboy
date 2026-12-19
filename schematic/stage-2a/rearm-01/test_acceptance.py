"""A clean command replay is not a pass on any of the five release rows."""

import unittest


class Outcome(unittest.TestCase):
    def test_held_release_after_change(self):
        from acceptance import evaluate

        r = evaluate()
        self.assertEqual(set(r), {"USB", "TEMP", "LEVEL", "FAULT", "CHARGE"})
        self.assertTrue(all(t["decision"] == "HOLD" for t in r.values()))
        self.assertGreater(r["USB"]["silent_V"], 2)
        self.assertLess(r["USB"]["largest_live_stop_V"], 0.001)
        self.assertLess(max(r["TEMP"]["cold_mV"], r["TEMP"]["hot_mV"]), 0)
        self.assertLess(r["CHARGE"]["ce_grounded_A"], -0.4)
        self.assertGreater(r["CHARGE"]["ce_normal_A"], 0)
        self.assertGreater(r["LEVEL"]["wrong_W"], r["LEVEL"]["commanded_W"] + 1)
        self.assertGreater(r["FAULT"]["false_edge_V"], 2)
        self.assertLess(r["FAULT"]["restart_V"], 0.001)
        self.assertGreater(r["FAULT"]["old_restart_V"], 2)
        self.assertGreater(r["FAULT"]["fresh_V"], 2)
        self.assertGreater(r["FAULT"]["missed_branch_V"], 2)
