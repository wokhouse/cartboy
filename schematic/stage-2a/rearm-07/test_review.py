"""Returned review controls: break the modeled timing and bias assumptions."""

import unittest

from analog import Rig
from charge import Charge, ntc
from check import HERE, export
from stop import Board


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = export(HERE)

    def draw(self):
        b = Board(self.p)
        self.assertEqual(
            [b.step(g, w) for g, w in [(0, 0), (1, 0), (1, 1)]], ["00", "00", "11"]
        )
        self.assertEqual(b.triggers, 1)
        return b

    def test_reverse_pulse_order(self):
        for reverse in (True, False):
            b = self.draw()
            # Expiry and aperture closure must be independent events.
            if not reverse:
                b.step(1, 1, close=True)
            self.assertEqual(b.step(1, 1, expire_main_only=True), "10")
            self.assertEqual(b.early, reverse)
            self.assertEqual(
                b.step(1, 1, drive={"U11.1": 1}), "11" if reverse else "10"
            )
            self.assertEqual(b.triggers, 1 + reverse)

    def test_different_clear_receivers(self):
        for missed, pair in [((), "10"), (("U9.11",), "11"), (("U15.13",), "10")]:
            b = self.draw()
            self.assertEqual(
                b.step(1, 1, close=True, drive={"U16.11": 0}, miss=missed), pair
            )
            self.assertEqual(b.token, "U15.13" in missed)
            self.assertEqual(b.step(1, 1), pair)
            self.assertEqual(b.triggers, 1)
        for missed, pair in [((), "00"), (("U8.4",), "10"), (("U16.1",), "00")]:
            b = self.draw()
            self.assertEqual(b.step(1, 1, low_proof=True, miss=missed), pair)
        with self.assertRaises(ValueError):
            self.draw().step(1, 1, miss=("U9.3",))

    def test_withdrawal_can_restore_without_retrigger(self):
        for missing, slow, want in [
            (False, False, "00"),
            (True, False, "00"),
            (False, True, "10"),
            (True, True, "11"),
        ]:
            b = self.draw()
            b.step(1, 1, close=True)
            before = b.step(1, 0, miss=("U9.11",) if missing else (), open_loss=slow)
            self.assertEqual(before, "01" if missing else "00")
            # Before any independent analog detector reacts.
            self.assertEqual(b.step(1, 1), want)
            self.assertEqual(b.triggers, 1)
            if missing and slow:
                self.assertEqual(b.step(1, 1, low_current=True), "00")
                self.assertEqual(b.step(1, 1), "00")

    def test_bad_contact_can_pass_a_current_window(self):
        r = Rig()
        r.start()
        x = r.event(1, 1, contact=1.0)
        self.assertEqual(x["pair"], "11")
        self.assertGreater(x["load_A"] ** 2, 0.7)
        self.assertLess(x["tip"], 1.4)
        self.assertAlmostEqual(
            x["lead"] - x["rsock"] - x["tip"], 1.02 * x["load_A"], places=5
        )

    def test_blind_start_has_finite_width(self):
        from timing import transient

        a = transient(1)
        self.assertAlmostEqual(a["return_2ms_mV"], 25.21, delta=0.08)
        self.assertLess(a["return_4ms_mV"], 18)

    def test_overlap_is_reachable_from_a_real_grant(self):
        f = Rig()
        for fault, hazard in [
            ("both-open", True),
            ("bias-open", False),
            ("q4-open", False),
            ("", False),
        ]:
            c = Charge(f, 3.6, "follow", fault, adapter_ua=36.5)
            for tag, temp, grant, chg in [
                ("prime", 36, False, False),
                ("grant", 36, True, False),
                ("run", 36, True, True),
                ("warm", 45, True, True),
            ]:
                c.event(tag, prime=True, grant=grant, chg=chg, ohms=ntc(temp))
            prime, grant, run, warm = c.log
            self.assertTrue(prime["pre_ok"])
            self.assertEqual(warm["cell_A"] < -0.4, hazard)
            if hazard:
                self.assertGreater(run["feed"], 3)
                self.assertAlmostEqual(grant["ts"], 0.463693, places=5)
                self.assertAlmostEqual(warm["ts"], 0.345375, places=5)
                self.assertGreater(warm["eligible"], 2.7)
                c.event("release", prime=False, grant=True, chg=True, ohms=ntc(45))
                self.assertGreater(c.log[-1]["cell_A"], 0)
            else:
                self.assertLess(grant["feed"], 0.1)
