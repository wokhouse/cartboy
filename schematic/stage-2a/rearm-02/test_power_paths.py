"""Reject a feed-only charge repair, a synthetic bypass, and stale permission."""

import unittest

from power_paths import study


class Supply(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = study()
        cls.points = {(x["trial"], x["case"]): x for x in rows}
        assert len(rows) == len(cls.points)

    def test_current_and_cold_control(self):
        for label, charge in [("low", -0.08), ("normal", -0.4)]:

            def point(key, trial=label):
                return self.points[trial, key]

            self.assertGreater(point("attached-off")["logic_V"], 3.1)
            self.assertGreater(point("attached-off")["cell_A"], 0)
            self.assertLess(point("fresh-charge")["cell_A"], charge)
            self.assertLess(point("enable-short")["cell_A"], charge)
            self.assertLess(point("upstream-only")["ts_V"], 0.01)
            self.assertGreater(point("upstream-only")["logic_V"], 3.1)
            self.assertGreater(point("upstream-only")["cell_A"], 0)
            self.assertGreater(point("feed-open")["cell_A"], 0)
            self.assertLess(point("feed-open")["in_V"], 0.01)
            self.assertGreater(point("feed-open")["usb_V"], 4.8)
            self.assertGreater(point("feed-closed-short")["logic_V"], 3.1)
            self.assertLess(point("feed-closed-short")["cell_A"], charge)
            self.assertGreater(point("feed-weld-off")["cell_A"], 0)
            self.assertGreater(point("feed-weld-off")["ce_n_V"], 3)
            self.assertGreater(point("feed-weld-off")["in_V"], 4.8)
            self.assertLess(abs(point("attached-off")["ts_V"] - 0.38), 0.001)
            for (trial, _), p in self.points.items():
                if trial == label:
                    self.assertLess(p["tip_V"], 0.001)
        self.assertLess(self.points["low", "feed-open"]["logic_V"], 0.01)
        self.assertGreater(self.points["normal", "feed-open"]["logic_V"], 3.1)

    def test_held_after_local_interruption(self):
        for trial in ("unsensed", "watched"):
            rise, low, back, again = [
                self.points[trial, tag]
                for tag in ("active", "low", "restored", "fresh")
            ]
            self.assertGreater(min(rise["tip_V"], again["tip_V"]), 2)
            self.assertLess(low["tip_V"], 0.001)
            self.assertGreater(low["en_V"], 3)
            self.assertLess(low["buck_en_V"], 0.01)
            self.assertEqual(low["starts"], 1)
            self.assertEqual(back["starts"], 1)
            self.assertGreater(back["out_V"], 2)
            self.assertEqual(again["starts"], 2)
        self.assertGreater(self.points["unsensed", "restored"]["tip_V"], 2)
        self.assertLess(self.points["watched", "restored"]["tip_V"], 0.001)

    def test_supply_interruption_with_logic_retained(self):
        for evt in ("active", "low", "restored", "fresh"):
            row = self.points["buck-supply", evt]
            self.assertGreater(row["en_V"], 3)
            self.assertGreater(row["logic_V"], 3)
            self.assertGreater(row["window_V"], 3)
            self.assertEqual(row["starts"], 2 if evt == "fresh" else 1)
            if evt == "low":
                self.assertLess(row["vin_V"], 0.01)
                self.assertLess(row["tip_V"], 0.001)
            else:
                self.assertGreater(row["vin_V"], 3)
                self.assertGreater(row["tip_V"], 2)

    def test_port_under_clamp_open(self):
        for port in ("cc1", "cc2", "bus"):
            for kind in ("intact", "open"):
                s = port + "-" + kind
                pre, hit, held = [
                    self.points[s, k] for k in ("active", "veto", "detach")
                ]
                self.assertGreater(pre["tip_V"], 2)
                self.assertLess(hit["clear_V"], 0.1)
                self.assertLess(hit["armed_V"], 0.1)
                self.assertGreater(hit["out_V"], 2)
                self.assertEqual(held["starts"], 1)
                if kind == "intact":
                    self.assertLess(max(hit["tip_V"], held["tip_V"]), 0.001)
                else:
                    self.assertGreater(min(hit["tip_V"], held["tip_V"]), 2)
