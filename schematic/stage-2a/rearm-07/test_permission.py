"""Grant at U15.3, spend at U18.11, then enable at U18.3. No firmware."""

import unittest

from analog import Rig
from charge import Charge, ntc


class Permission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Rig()

    def trial(self, fault=""):
        c = Charge(self.r, 3.6, "case", fault)
        c.event("rest", request=False)
        c.event("prepare", prime=True)
        return c

    def test_enable_must_follow_feed(self):
        for early in (False, True):
            c = self.trial()
            if early:
                c.event("early", prime=True, chg=True)
            c.event("both", grant=True, chg=True, prime=True)
            c.event("held", grant=True, chg=True)
            for p in c.log[-2:]:
                self.assertGreater(p["cell_A"], 0)
                self.assertLess(p["ce_ok"], 0.1)
                self.assertGreater(p["feed"], 3)
            c.event("low", grant=True)
            c.event("again", grant=True, chg=True)
            self.assertLess(c.log[-1]["cell_A"], -0.4)

    def test_unqualified_clock_spent_even_if_no_feed(self):
        c = self.trial("ce")
        c.event("bad", prime=True, grant=True, ohms=0.1)
        c.event("restore", prime=True)
        c.event("attempt", prime=True, grant=True)
        self.assertTrue(c.log[-1]["pre_ok"])
        self.assertLess(c.log[-1]["feed"], 0.01)
        self.assertGreater(c.log[-1]["cell_A"], 0)
        c.event("reset", request=False)
        c.event("arm", prime=True)
        c.event("clock", prime=True, grant=True)
        self.assertLess(c.log[-1]["cell_A"], -0.4)

    def test_enable_clears_even_if_feed_is_stuck(self):
        for fault in ("weld", "feed-high"):
            c = Charge(self.r, 3.6, "check", fault)
            c.event("idle", request=False)
            c.event("prepare")
            c.event("grant", grant=True)
            c.event("on", grant=True, chg=True)
            self.assertLess(c.log[-1]["cell_A"], -0.4)
            c.event("trip", grant=True, chg=True, ohms=ntc(45))
            c.event("back", grant=True, chg=True)
            for p in c.log[-2:]:
                self.assertGreater(p["vinchg"], 4.6)
                self.assertGreater(p["ce_n"], 1.8)
                self.assertGreater(p["cell_A"], 0)

    def test_spend_clock_capture_is_not_guaranteed(self):
        for miss in (False, True):
            c = self.trial("ce")
            c.event("grant", prime=True, grant=True, miss_spend=miss)
            self.assertLess(c.log[-1]["cell_A"], -0.4)
            c.event("trip", grant=True, ohms=ntc(45))
            c.event("recover", prime=True)
            c.event("raw", prime=True, grant=True)
            self.assertEqual(c.log[-1]["cell_A"] < -0.4, miss)

    def test_cold_recovery_can_still_retry_after_request_cycle(self):
        c = self.trial()
        c.event("feed", prime=True, grant=True)
        c.event("go", grant=True, chg=True)
        c.event("cold", grant=True, chg=True, ohms=ntc(10))
        self.assertGreater(c.log[-1]["cell_A"], 0)
        c.event("reset", request=False)
        c.event("prepare", prime=True)
        c.event("feed", prime=True, grant=True)
        c.event("go", grant=True, chg=True)
        self.assertLess(c.log[-1]["cell_A"], -0.4)
