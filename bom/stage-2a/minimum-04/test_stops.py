"""Adversarial control histories on an inert fixture; failures are retained too."""

import unittest

import cutoff
import inventory


class Stop(unittest.TestCase):
    def active(self):
        h = cutoff.Hardware()
        self.assertFalse(h.sample(0, False, False))
        self.assertFalse(h.sample(1, True, False))
        self.assertTrue(h.sample(1, True, True))
        return h

    def test_drain_and_rebound(self):
        by_ref = {r["ref"]: r["code"] for r in inventory.read_parts()}
        self.assertEqual(by_ref["R18"], "C95204")
        h = self.active()
        self.assertFalse(h.sample(1, True, True, False))
        self.assertFalse(h.sample(0, True, True))
        self.assertEqual(h.delay, 0)
        self.assertFalse(h.sample(200, True, False))
        self.assertFalse(h.sample(1, True, True))
        self.assertFalse(h.sample(1, False, False))
        self.assertFalse(h.sample(1, True, False))
        self.assertTrue(h.sample(1, True, True))
        h.sample(40, True, True, False)
        h.sample(0, False, False)
        self.assertGreater(h.delay, 8)
        self.assertFalse(h.sample(1, True, False))
        self.assertFalse(h.sample(100, True, True))

    def test_countdown_with_stopped_cpu(self):
        h = self.active()
        self.assertTrue(h.sample(h.pulse_ms - 1, True, True))
        self.assertFalse(h.sample(1, True, True))
        self.assertEqual(h.bits(), (True, True, False))
        for en in [False, True] * 4:
            self.assertFalse(h.sample(1000, True, en))
        h.sample(1, False, True)
        self.assertFalse(h.sample(1, True, True))
        self.assertEqual(h.bits(), (True, False, False))

    def test_known_failure_and_release(self):
        h = self.active()
        self.assertTrue(h.sample(1, True, False))  # window is NOT a mirror of EN
        self.assertTrue(h.sample(1, True, True))  # premature restart remains possible
        self.assertEqual(h.remaining, h.pulse_ms - 2)
        self.assertFalse(h.sample(0, False, True))
        self.assertFalse(h.sample(0, True, True))
        self.assertFalse(h.sample(0, False, False, powered=False))
        self.assertFalse(h.sample(0, True, True))
        self.assertFalse(h.sample(1000, True, True))

    def test_frozen_rail_and_mutations(self):
        import faults

        rows = {r["event"]: r for r in faults.execute()}
        for key in ("cc1", "cc2", "vbus", "release", "expired", "held-after-cc1"):
            row = rows[key]
            self.assertGreater(row["en_V"], 3)
            self.assertGreater(row["before_switch_V"], 2)
            self.assertLess(row["tip_V"], 0.001)
        for key in (
            "active",
            "silent-plug-equivalent",
            "restart-in-window",
            "bypassed",
            "deadline-absent",
        ):
            self.assertGreater(rows[key]["tip_V"], 2)
        self.assertLess(rows["ce-short"]["cell_A"], -0.1)
        self.assertGreater(rows["ce-normal"]["cell_A"], 0)
