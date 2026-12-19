"""Sensitivity to an open thermistor at admission, not physical charger latency."""

import unittest

from analog import Rig
from charge import Charge


class Entry(unittest.TestCase):
    def test_open_after_preflight(self):
        r = Rig()
        c = Charge(r, 3.6, "late-open", "")
        c.event("idle", request=False)
        c.event("pre", prime=True)
        prior = c.log[-1]["ts"]
        c.event("admit", prime=True, grant=True, ohms=1e10, ts_hold=prior)
        self.assertGreater(c.log[-1]["feed"], 3)
        self.assertLess(c.log[-1]["ce_ok"], 0.1)
        c.event("settled", grant=True, chg=True, ohms=1e10)
        self.assertLess(c.log[-1]["feed"], 0.1)

    def test_timing_is_conditional(self):
        from entry import histories

        data = histories(Rig())
        self.assertEqual(len(data), len({(r["trial"], r["event"]) for r in data}))
        for key, trip in [
            ("at-grant", True),
            ("late-enable", True),
            ("healthy", False),
            ("early-prime", True),
            ("ce-short", True),
        ]:
            p = {x["event"]: x for x in data if x["trial"] == key}
            self.assertGreater(p["granted"]["feed"], 3)
            self.assertEqual(p["granted"]["cell_A"] < -0.4, key == "ce-short")
            self.assertEqual(p["enabled"]["cell_A"] < -0.4, key != "late-enable")
            self.assertEqual(p["later"]["cell_A"] > 0, trip)
            if trip:
                self.assertGreater(p["later"]["ts"], p["later"]["cold"])
                self.assertLess(p["later"]["feed"], 0.1)
                self.assertGreater(p["recovered"]["cell_A"], 0)
            else:
                self.assertLess(p["later"]["cell_A"], -0.4)
        x = next(
            row
            for row in data
            if row["trial"] == "early-prime" and row["event"] == "granted"
        )
        self.assertAlmostEqual(x["ts"], 0.36624, places=4)

    def test_gap_discriminator(self):
        from entry import segment

        a = segment(True, 0.3473423, 0, 38)
        b = segment(True, 0.3473423, 1, 38)
        self.assertGreater(a["duration_ms"], 3)
        self.assertLess(a["duration_ms"], 4)
        self.assertLess(b["initial"], a["initial"])
        self.assertGreater(b["duration_ms"], a["duration_ms"])
        self.assertIsNone(segment(False, 0.3473423, 0, 38)["duration_ms"])
        for x in (-1.0, float("nan")):
            with self.assertRaises(ValueError):
                segment(True, 0.34, x, 38)

    def test_shared_sink_loss_alone_masks_a_hot_thermistor(self):
        r = Rig()
        for fault in ("", "shared-hot-miss"):
            c = Charge(r, 3.6, "thermal", fault)
            c.admit()
            self.assertLess(c.log[-1]["cell_A"], -0.4)
            c.event("trip", grant=True, chg=True, ohms=4700.0)
            p = c.log[-1]
            expect = bool(fault)
            self.assertAlmostEqual(
                p["pre_ts"], 38e-6 / (1 / 4700 + 1 / 1e5 + 1 / 470000), places=6
            )
            self.assertLess(0.125, p["pre_ts"])
            self.assertLess(p["pre_ts"], p["hot"])
            self.assertEqual(p["feed"] > 2.7, expect)
            self.assertEqual(p["ce_ok"] > 2.7, expect)
            self.assertEqual(p["ce_n"] < 0.1, expect)
            self.assertEqual(p["cell_A"] < -0.4, expect)

    def test_missed_spend_without_ce_fault(self):
        r = Rig()
        for miss in (False, True):
            c = Charge(r, 3.6, "miss", "")
            c.event("reset", request=False)
            c.event("prepare", prime=True)
            c.event("clock", grant=True, prime=True, miss_spend=miss)
            c.event("active", grant=True, chg=True)
            self.assertLess(c.log[-1]["cell_A"], -0.4)
            c.event("trip", grant=True, chg=True, ohms=4700.0)
            self.assertGreater(c.log[-1]["cell_A"], 0)
            c.event("prepare", prime=True)
            c.event("retry", prime=True, grant=True)
            self.assertGreater(c.log[-1]["cell_A"], 0)
            c.event("again", grant=True, chg=True)
            self.assertEqual(c.log[-1]["cell_A"] < -0.4, miss)

    def test_loaded_bias_gap(self):
        import math

        from entry import BIAS, HOT
        from timing import par

        prime = 3.3 * 7000 / (7000 + BIAS + 2551)
        low = par(7000, BIAS)
        self.assertGreater(38e-6 * low, HOT)
        self.assertAlmostEqual(0.001 * low * math.log(prime / HOT), 0.407145, places=5)
