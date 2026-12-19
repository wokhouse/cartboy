"""Circuit-specific controls: fail if the study hides a known escape."""

import unittest

from check import HERE, PREV
from edges import Board, export


class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins = export(HERE)
        cls.prev = export(PREV)

    def test_signals_with_overlap(self):
        from challenges import explore

        for fault in (None, "U11.10", "U10.13-open"):
            result = explore(self.pins, fault)
            self.assertEqual(result["violations"], [])
            for k in ("transitions", "overlap", "starts", "expired", "retry", "fresh"):
                self.assertGreater(result[k], 0)
        self.assertTrue(explore(self.prev, "U11.10")["violations"])

    def test_individual_stop_and_counterexample(self):
        from challenges import limits

        z = limits(self.pins)
        for key in (
            "logic_only",
            "comparator_only",
            "pickup_sees_drop",
            "lost_nor_memory",
        ):
            self.assertEqual(z[key], "10")
        for key in (
            "both_blind",
            "timer_reset",
            "clamp_open_port",
            "accept_glitch_active",
        ):
            self.assertEqual(z[key], "11")
        self.assertEqual(z["accept_glitch_after_drop"], "10")

    def test_margin_not_a_guarantee(self):
        from challenges import corners

        result = corners(self.pins)
        self.assertGreater(result["min_loss_margin_mV"], 0)
        self.assertGreater(result["min_quiet_margin_mV"], 0)
        self.assertLess(result["minimum_full_en_V"], 3)
        self.assertGreater(result["minimum_full_en_V"], 1)
        self.assertLess(result["open_drive_en_V"], 0.4)

    def test_review_glitches(self):
        b = Board(self.pins)
        self.assertEqual(b.step(0, 1), "10")
        self.assertEqual(b.step(0, 1, force_low="U8.8"), "11")
        self.assertEqual(b.triggers, 1)
        for expired in (False, True):
            b = Board(self.pins)
            b.step(0, 0)
            b.step(1, 0)
            self.assertEqual(b.step(1, 1), "11")
            if expired:
                self.assertEqual(b.step(1, 1, expire=True), "10")
            self.assertEqual(b.step(1, 1, force_low="U11.13"), "10")
            self.assertEqual(b.step(1, 1), "11")
            self.assertEqual(b.triggers, 2)
        for p in ("cc1", "cc2", "usb"):
            b = Board(self.pins)

            def act(g, e, port="", board=b):
                return board.step(g, e, port, open_clamp=True)

            act(0, 0)
            act(1, 0)
            self.assertEqual([act(1, 1), act(1, 1, p), act(1, 1)], ["11", "11", "11"])
            self.assertEqual([act(1, 0), act(1, 1)], ["00", "10"])
            self.assertEqual(b.triggers, 1)

    def test_spurious_second_clear_during_draw(self):
        # A transient at accept during the active interval, not a port veto.
        b = Board(self.pins)
        b.step(0, 0)
        b.step(1, 0)
        self.assertEqual(b.step(1, 1), "11")
        self.assertEqual(b.step(1, 1, force_low="U8.13"), "10")
        self.assertEqual(b.step(1, 1), "10")
        self.assertEqual(b.step(1, 0), "00")
        self.assertEqual(b.step(1, 1), "11")
        self.assertEqual(b.triggers, 2)

    def test_comparator_arrives_late(self):
        b = Board(self.pins)

        def command(g, e, waiting=False):
            return b.step(g, e, force_low="U11.10", open_loss=waiting)

        command(0, 0)
        command(1, 0)
        self.assertEqual(
            [command(1, 1), command(1, 0, True), command(1, 0), command(1, 1)],
            ["11", "01", "00", "10"],
        )
        self.assertEqual(b.triggers, 1)

    def test_pulses(self):
        from challenges import transients

        t = transients(self.pins)
        self.assertEqual(len(t), 24)
        self.assertTrue(
            all(0 <= v <= 3.301 for a in t for k, v in a.items() if k.endswith("_V"))
        )
        fine = transients(self.pins, step_ns=0.5)
        for r, s in zip(t, fine, strict=True):
            self.assertEqual(r["min_clear_V"] < 0.4, s["min_clear_V"] < 0.4)
            for k in ("min_loss_V", "min_clear_V", "return_V"):
                self.assertLess(abs(r[k] - s[k]), 0.002)
        for c in {a["load_pF"] for a in t}:
            x = [r for r in t if r["load_pF"] == c]
            self.assertTrue(all(r["initial_V"] > 1.1 for r in x))
            self.assertGreater(x[0]["min_loss_V"], 1.1)
            self.assertLess(x[-1]["min_loss_V"], 1.1)
            self.assertLess(x[-1]["min_clear_V"], 0.45)

    def test_fault_fixture(self):
        from fault_dc import trials

        data = trials()
        for r in data:
            v = r["tip_V"]
            if r["event"] in ("draw", "fresh"):
                self.assertGreater(v, 2)
            if r["event"] in ("challenge", "recover"):
                self.assertEqual(r["starts"], 1)
                self.assertEqual(
                    r["command"],
                    "01"
                    if r["revision"] == "01" and r["fault"] == "feedback"
                    else "00",
                )
            if r["event"] == "retry":
                self.assertGreater(r["out_V"], 2)
                if r["revision"] == "01":
                    self.assertGreater(v, 2)
                else:
                    self.assertLess(v, 0.001)
                    self.assertEqual(r["starts"], 1)
        self.assertEqual(
            {(r["fault"], r["revision"]) for r in data if r["event"] == "retry"},
            {(c, d) for c in ("feedback", "drain") for d in ("01", "02")},
        )
