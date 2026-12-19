"""Settled-state coverage and deliberate limits of the desk model."""

import unittest

from check import HERE, OLD
from edges import export


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins = export(HERE)

    def test_finite_event_language(self):
        from challenges import explore

        old = explore(export(OLD))
        self.assertTrue(old["violations"])
        new = explore(self.pins)
        self.assertEqual(new["violations"], [])
        for category in ("starts", "expiry", "stop", "retry", "fresh_after_stop"):
            self.assertGreater(new[category], 0)

    def test_memory_and_timer_fault_controls(self):
        from challenges import loss

        rows = loss(self.pins)
        self.assertEqual(rows["coherent_clear"], "10")
        self.assertEqual(rows["lost_stop_bit"], "11")
        self.assertEqual(rows["false_timer_edge"], "11")

    def test_transient_sensitivity(self):
        from challenges import transients

        rows = transients(self.pins)
        for tau in {r["pole_ns"] for r in rows}:
            group = [x for x in rows if x["pole_ns"] == tau]
            self.assertTrue(all(x["initial_V"] > 3 for x in group))
            self.assertGreater(group[0]["final_V"], 3)
            self.assertLess(group[-1]["final_V"], 0.1)
            self.assertGreater(group[-1]["blocked_V"], 3)
        self.assertGreater(len(rows), 10)
