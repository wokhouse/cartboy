import math
import unittest

from analog import Rig


class IndependentStop(unittest.TestCase):
    def test_stop_with_bad_spent(self):
        rig = Rig()
        for port in ("cc1", "cc2", "bus", ""):
            with self.subTest(demand=port or "release"):
                self.assertGreater(rig.start()["tip"], 2)
                self.assertEqual(rig.event(1, 1, fault="spent-low")["pair"], "11")
                stop = rig.event(bool(port), 1, port=port, fault="spent-low")
                self.assertLess(stop["tip"], 0.001, stop)
                self.assertEqual((stop["pair"], stop["starts"]), ("10", 1))

    def test_bridged_pole(self):
        rig = Rig()
        rig.start()
        stop = rig.event(1, 1, port="cc2", fault="bridge")
        self.assertLess(stop["tip"], 0.001, stop)
        self.assertEqual(stop["pair"], "00")

    def test_feedback_and_short_break(self):
        r = Rig()
        for fault in ("vin", "receiver", "switch-open", "blink", "wire"):
            r.start()
            drop = r.event(1, 1, fault=fault)
            returned = r.event(1, 1)
            missed = fault in ("blink", "wire")
            self.assertLess(drop["tip"], 0.001)
            self.assertEqual(drop["trip"], int(not missed))
            self.assertEqual(
                (returned["pair"], returned["starts"]), ("11" if missed else "00", 1)
            )
            self.assertEqual(returned["tip"] > 2, missed)
            if fault == "wire":
                self.assertGreater(drop["lead"], 2)
            if fault == "blink":
                self.assertGreater(drop["proof"], drop["cold"])
            self.assertEqual(r.fresh()["starts"], 2)
        with self.assertRaises(ValueError):
            r.event(1, 1, fault="made-up")

    def test_gate_and_switch_stuck_separately(self):
        r = Rig()
        for fault, pair in [
            ("", "00"),
            ("bridge", "00"),
            ("clamp", "00"),
            ("backup", "00"),
            ("clear-high", "01"),
            ("window-high", "01"),
            ("en-high", "10"),
            ("spent-low", "10"),
        ]:
            for port in ("cc1", "cc2", "bus", ""):
                with self.subTest(fault=fault, port=port):
                    r.start()
                    self.assertEqual(r.event(1, 1, fault=fault)["pair"], "11")
                    stopped = r.event(bool(port), 1, port=port, fault=fault)
                    self.assertEqual(stopped["pair"], pair)
                    self.assertEqual(stopped["starts"], 1)
                    self.assertLess(stopped["tip"], 0.001)
                    self.assertGreater(stopped["want"], 3)
                    self.assertEqual(stopped["out"] > 2, pair == "10")
                    self.assertEqual(stopped["window"] > 2, pair == "01")
                    self.assertEqual(stopped["time_ok"] > 2, fault == "clear-high")
                    self.assertLess(r.event(1, 1, fault=fault)["tip"], 0.001)
                    self.assertLess(r.event(1, 0, fault=fault)["tip"], 0.001)
                    self.assertLess(r.event(1, 1, fault=fault)["tip"], 0.001)
                    self.assertEqual(r.fresh()["starts"], 2)

    def test_expiry_first_then_proof(self):
        r = Rig()
        r.start()
        stop = r.event(1, 1, expire=True)
        self.assertEqual((stop["pair"], stop["trip"]), ("00", 1))
        self.assertLess(stop["before_V"], stop["cold"])
        self.assertGreater(stop["proof"], stop["cold"])
        self.assertLess(r.event(1, 1)["tip"], 0.001)

    def test_fault_inhibits_preexisting_start(self):
        r = Rig()
        for gate, want in ((0, 0), (1, 0), (1, 1)):
            row = r.event(gate, want, fault="spent-low")
            self.assertLess(row["tip"], 0.001)
            self.assertEqual(row["starts"], 0)
            self.assertLess(row["clear"], 0.1)

    def test_idle_inverter_recovery(self):
        # Ordinary pressure is not a second fault. The raw request never cycles.
        r = Rig()
        for used in (False, True):
            r.reset()
            if used:
                r.start()
            else:
                r.event(0, 0)
                r.event(0, 1)
            for g in [1, 0, 1] if used else [0, 1]:
                held = r.event(g, 1, fault="idle-high")
                self.assertEqual(held["pair"], "00")
                self.assertGreater(held["want"], 3)
            self.assertGreater(held["armed"], 3)
            self.assertLess(held["ask"], 0.1)
            back = r.event(1, 1)
            self.assertGreater(back["want"], 3)
            self.assertGreater(back["ask"], 3)
            self.assertEqual((back["pair"], back["starts"]), ("11", 1 + int(used)))
            self.assertGreater(back["tip"], 2)

    def test_frozen_package_release_width(self):
        r = Rig()
        for ms, expected in ((3, "11"), (7, "10")):
            prior = r.start()
            off = r.event(0, 1, fault="u8-active", gap_ms=ms)
            self.assertEqual((off["pair"], off["starts"]), ("10", 1))
            self.assertAlmostEqual(
                off["proof"], prior["proof"] * math.exp(-ms / 5), places=6
            )
            back = r.event(1, 1, fault="u8-active")
            self.assertEqual(back["pair"], expected)
            self.assertEqual(back["tip"] > 2, ms == 3)
            self.assertEqual(back["starts"], 2 if ms == 3 else 1)
        for bad in (0, -1, math.inf, math.nan, 0.01):
            with self.assertRaises(ValueError):
                r.event(0, 1, fault="u8-active", gap_ms=bad)
        with self.assertRaises(ValueError):
            r.event(0, 1, gap_ms=3)
