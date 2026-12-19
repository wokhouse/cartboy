"""Compare the simulated load separately from the two command pins."""

import math
import unittest

from analog import Rig


class Paths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Rig()

    def test_recovery(self):
        r = self.r
        for port in ("cc1", "cc2", "bus", ""):
            for fault, expected in (
                ("", "00"),
                ("spent-low", "00"),
                ("bridge", "00"),
                ("en-high", "10"),
                ("window-high", "01"),
                ("clear-high", "01"),
                ("clamp", "00"),
                ("backup", "10" if port else "00"),
            ):
                with self.subTest(port=port, fault=fault):
                    self.assertGreater(r.start()["tip"], 2)
                    self.assertGreater(r.event(1, 1, fault=fault)["tip"], 2)
                    stop = r.event(bool(port), 1, port=port, fault=fault)
                    self.assertEqual((stop["pair"], stop["starts"]), (expected, 1))
                    self.assertLess(stop["tip"], 0.001)
                    self.assertEqual(stop["out"] > 2, expected == "10")
                    for request in (1, 0, 1):
                        event = r.event(1, request, fault=fault)
                        self.assertLess(event["tip"], 0.001)
                        self.assertEqual(event["starts"], 1)
                    self.assertLess(r.event(1, 1)["tip"], 0.001)
                    self.assertEqual(r.fresh()["starts"], 2)

    def test_gaps(self):
        r = self.r
        for ms in (3, 7):
            before = r.start()
            r.event(1, 1, fault="u8-active")
            release = r.event(0, 1, fault="u8-active", gap_ms=ms)
            self.assertAlmostEqual(
                release["proof"], before["proof"] * math.exp(-ms / 5), places=6
            )
            self.assertEqual(release["trip"], int(ms == 7))
            for event in (release, r.event(1, 1, fault="u8-active", carry=True)):
                self.assertEqual((event["pair"], event["starts"]), ("10", 1))
                self.assertLess(event["tip"], 0.001)
            self.assertLess(r.event(1, 1)["tip"], 0.001)
            r.fresh()

    def test_idle(self):
        r = self.r
        for used in (False, True):
            r.reset()
            if used:
                r.fresh()
            else:
                r.event(0, 1)
            fault = r.event(used, 1, fault="idle-high")
            self.assertEqual(fault["starts"], int(used))
            r.event(0, 1, fault="idle-high")
            r.event(1, 1, fault="idle-high")
            for want in (1, 0, 1):
                point = r.event(1, want)
                self.assertLess(point["tip"], 0.001)
                self.assertEqual(point["starts"], fault["starts"])
            r.fresh()

    def test_cancellation_and_late_token(self):
        for fault, after in [("clear-low", 0), ("token-low", 0)]:
            r = self.r
            r.reset()
            r.event(0, 0)
            r.event(1, 0)
            drop = r.event(1, 1, fault=fault, brief=True)
            self.assertEqual((drop["pair"], drop["starts"]), ("10", 0))
            self.assertLess(drop["tip"], 0.001)
            ret = r.event(1, 1, carry=True)
            self.assertEqual(ret["starts"], after)
            self.assertEqual(ret["tip"] > 2, bool(after))
            r.start()
            r.event(1, 1, fault=fault, brief=True)
            self.assertEqual(r.event(1, 1, carry=True)["starts"], 1)

    def test_filter_blind_spots(self):
        r = self.r
        for fault in ("vin", "receiver", "switch-open", "blink", "wire", "en-low"):
            r.start()
            early = fault in ("blink", "en-low")
            off = r.event(1, 1, fault=fault, brief=early)
            back = r.event(1, 1)
            self.assertLess(off["tip"], 0.001)
            self.assertEqual(off["before_lead"] > 2, fault == "wire")
            self.assertTrue(off["low_i"])
            self.assertLess(back["tip"], 0.001)
            self.assertEqual(back["starts"], 1)
            self.assertEqual(r.fresh()["starts"], 2)

    def test_sample_limits(self):
        r = self.r
        r.reset()
        with self.assertRaises(ValueError):
            r.event(1, 1, carry=True)
        r.start()
        for bad in (0, -1, 0.1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                r.event(0, 1, fault="u8-active", gap_ms=bad)
        with self.assertRaises(ValueError):
            r.event(1, 1, fault="bogus")
        with self.assertRaises(ValueError):
            r.event(1, 1, brief=True, carry=True)

    def test_no_spurious_decay_or_mixed_stimuli(self):
        r = self.r
        before = r.start()
        row = r.event(1, 1, fault="token-low", brief=True)
        self.assertEqual(row["pair"], "11")
        self.assertAlmostEqual(row["proof"], before["proof"], places=5)
        with self.assertRaisesRegex(ValueError, "stimulus"):
            r.event(1, 1, port="cc2", stimulus=r.b.Stimulus())

    def test_original_deadline(self):
        r = self.r
        r.start()
        off = r.event(1, 1, expire=True, brief=True)
        self.assertEqual((off["pair"], off["starts"]), ("00", 1))
        raised = r.event(1, 1, fault="idle-high", carry=True)
        self.assertLess(raised["tip"], 0.001)
        self.assertEqual(raised["starts"], 1)
        r.start()
        late = r.event(1, 1, expire=True)
        self.assertTrue(late["low_i"])
        self.assertEqual(late["pair"], "00")
        self.assertLess(r.event(1, 1, fault="idle-high")["tip"], 0.001)

    def test_backstop_observes_pressure(self):
        for fault, expect in [
            ("", "00"),
            ("bridge", "00"),
            ("window-high", "01"),
            ("u8-active", "10"),
        ]:
            r = self.r
            r.start()
            self.assertGreater(r.event(1, 1, fault=fault)["tip"], 2)
            cut = r.event(1, 1, fault=fault, aged=True)
            self.assertEqual(cut["age_trip"], 1)
            self.assertEqual(cut["pair"], expect)
            self.assertLess(cut["tip"], 0.001)
            self.assertLess(r.event(1, 1, fault=fault)["tip"], 0.001)
            self.assertLess(r.event(1, 1)["tip"], 0.001)
            r.fresh()

    def test_shunt_and_terminal_voltage(self):
        for resistance in (1.3, 1.4, 1.5):
            for bits in ("11", "01", "00"):
                r = self.r
                r.reset()
                r.event(0, 0)
                r.event(1, 0)
                x = r.event(1, 1, bits=bits, stimulus=r.b.Stimulus(ohms=resistance))
                self.assertGreater(x["tip"], 2)
                self.assertAlmostEqual(x["tip"] / resistance, x["load_A"], places=6)
                self.assertAlmostEqual(
                    x["rsock"] / 0.030,
                    x["load_A"] - (x["rsock"] - x["sense"]) / 1780,
                    delta=3e-6,
                )
                self.assertAlmostEqual(
                    x["lead"] - x["rsock"] - 0.020 * x["load_A"], x["tip"], delta=2e-6
                )
                self.assertFalse(x["low_i"] or x["high_i"])

    def test_contact_startup_and_loss_of_detector(self):
        r = self.r
        r.reset()
        r.event(0, 0)
        r.event(1, 0)
        p = r.event(1, 1, fault="wire", brief=True)
        self.assertGreater(p["lead"], 2)
        self.assertLess(p["load_A"], 0.001)
        self.assertGreater(r.event(1, 1, carry=True)["tip"], 2)
        r.start()
        gap = r.event(1, 1, fault="wire", miss_low=True)
        self.assertGreater(gap["before_lead"], 2)
        self.assertLess(gap["tip"], 0.001)
        self.assertGreater(r.event(1, 1)["tip"], 2)

    def test_timer_only_not_contact_clearance(self):
        for phase in (False, True):
            r = self.r
            r.reset()
            r.event(0, 0)
            r.event(1, 0)
            x = r.event(1, 1, fault="token-low", brief=True, within=phase)
            self.assertEqual(x["starts"], 0)
            self.assertEqual(r.event(1, 1, carry=True)["tip"] > 2, phase)

    def test_over_current_trip_is_not_a_short_model(self):
        r = self.r
        r.start()
        p = r.event(1, 1, stimulus=r.b.Stimulus(ohms=0.6))
        self.assertGreater(p["before_A"], 2.8)
        self.assertTrue(p["high_i"])
        self.assertLess(p["tip"], 0.001)
        self.assertLess(r.event(1, 1)["tip"], 0.001)
        r.fresh()
