"""Stop and recovery tests with the same raw controller pin at both latches."""

import unittest

from check import HERE, PRIOR, export, rows
from stop import Board, explore

PORTS = ("cc1", "cc2", "usb")
FROZEN = {"U8.5": 0, "U8.6": 1, "U8.8": 0, "U8.9": 1}


class Grant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = export(HERE)

    def fresh(self, b, **opts):
        count = b.triggers
        self.assertEqual(b.step(0, 0, **opts), "00")
        self.assertEqual(b.step(1, 0, **opts), "00")
        self.assertEqual(b.step(1, 1, **opts), "11")
        self.assertEqual(b.triggers, count + 1)

    def test_no_idle_repair_clock(self):
        for used in (False, True):
            b = Board(self.p)
            if used:
                self.fresh(b)
            else:
                self.assertEqual(b.step(0, 1), "00")
            # A false rest must not extend an active main pulse.
            # Separate that escape from recovery with stale request high.
            for g in (used, 0, 1):
                b.step(g, 1, drive={"U11.1": 1})
            self.assertEqual((b.step(1, 1), b.triggers), ("00", int(used)))
            self.assertEqual(b.step(1, 0), "00")
            self.assertEqual((b.step(1, 1), b.triggers), ("00", int(used)))
            self.fresh(b)

    def test_independent_stop(self):
        for port in (*PORTS, ""):
            for drive, expect in [
                ({}, "00"),
                ({"U8.8": 0}, "00"),
                (FROZEN, "10"),
                ({"U8.9": 1}, "10"),
                ({"U16.11": 1}, "01"),
                ({"U9.5": 1}, "01"),
            ]:
                with self.subTest(stop=port, drive=drive):
                    b = Board(self.p)
                    self.fresh(b)
                    self.assertEqual(b.step(1, 1, drive=drive), "11")
                    self.assertEqual(b.step(bool(port), 1, port, drive=drive), expect)
                    self.assertNotEqual(b.step(1, 1, drive=drive), "11")
                    self.assertEqual((b.step(1, 1), b.triggers), ("00", 1))
                    for request in (0, 1):
                        self.assertNotEqual(b.step(1, request), "11")
                    self.assertEqual(b.triggers, 1)
                    self.fresh(b)

    def test_clear_first_or_later(self):
        for expired in (False, True):
            for miss in (False, True):
                b = Board(self.p)
                b.step(0, 0)
                b.step(1, 0)
                start = b.step(1, 1, force_low="U16.11" if miss else None)
                self.assertEqual(start, "10" if miss else "11")
                if expired:
                    self.assertEqual(b.step(1, 1, expire=True), "10")
                self.assertEqual(b.step(1, 1, force_low="U16.11"), "10")
                self.assertFalse(b.v[self.p["U15.9"]])
                self.assertEqual((b.step(1, 1), b.triggers), ("10", int(not miss)))
                b.step(1, 0)
                self.assertNotEqual(b.step(1, 1), "11")
                self.fresh(b)

    def test_withdrawal_before_expiry_and_after(self):
        for expired in (False, True):
            for opts, expected in (
                ({}, "00"),
                ({"open_loss": True}, "10"),
                ({"force_low": "U11.4"}, "00"),
            ):
                b = Board(self.p)
                self.fresh(b, **opts)
                if expired:
                    self.assertEqual(b.step(1, 1, expire=True, **opts), "10")
                self.assertEqual(b.step(1, 0, **opts), "00")
                self.assertEqual(b.step(1, 1, **opts), expected)
                self.assertEqual(b.triggers, 1)
                self.fresh(b, **opts)

    def test_post_expiry_rest_fault(self):
        b = Board(self.p)
        self.fresh(b)
        self.assertEqual(b.step(1, 1, expire=True), "10")
        self.assertEqual((b.step(1, 1, drive={"U11.1": 1}), b.triggers), ("10", 1))

    def test_denial_sink_failed(self):
        b = Board(self.p)
        self.fresh(b)
        self.assertEqual(b.step(1, 1, "usb", open_backup=True), "10")
        self.assertEqual(b.step(1, 1, open_backup=True), "10")
        self.assertEqual(b.triggers, 1)
        self.assertEqual(b.step(1, 1), "00")
        self.assertGreater(explore(self.p, open_backup=True)["miss"], 0)
        self.assertGreater(explore(self.p, open_loss=True)["miss"], 0)

    def test_reachable(self):
        for opts in (
            {},
            {"open_clamp": True},
            {"force_low": "U11.4"},
        ):
            result = explore(self.p, **opts)
            self.assertEqual(result["miss"], 0, result)
            self.assertGreater(
                min(
                    result[k] for k in ("fresh", "overlap", "expiry", "retry", "close")
                ),
                0,
            )

    def test_receiver_loss(self):
        for fault in ({"local_clear": True}, {"force_low": "U15.9"}):
            # A suppressed first pulse is possible late while proof remains valid.
            b = Board(self.p)
            b.step(0, 0)
            b.step(1, 0)
            self.assertEqual((b.step(1, 1, **fault), b.triggers), ("10", 0))
            self.assertEqual((b.step(1, 1), b.triggers), ("11", 1))
            self.assertEqual(b.step(1, 1, local_clear=True), "10")
            self.assertEqual((b.step(1, 1), b.triggers), ("10", 1))
            self.fresh(b)

    def test_package_before_repair(self):
        for port in (*PORTS, ""):
            b = Board(self.p)
            self.fresh(b)
            self.assertEqual(b.step(1, 1, drive=FROZEN), "11")
            self.assertEqual(b.step(bool(port), 1, port, drive=FROZEN), "10")
            for request in (1, 0, 1):
                self.assertEqual(
                    (b.step(1, request, drive=FROZEN), b.triggers), ("10", 1)
                )
            self.fresh(b)

    def test_enable_recovery_in_window(self):
        b = Board(self.p)
        self.fresh(b)
        self.assertEqual(b.step(1, 1, force_low="U8.9"), "01")
        self.assertEqual((b.step(1, 1), b.triggers), ("11", 1))

    def test_old_controls(self):
        previous = {
            (x["trial"], x["step"]): x
            for x in rows(PRIOR.with_name("rearm-05") / "load.csv")
        }
        for trial in ("wire", "expires", "token-low-early"):
            self.assertGreater(float(previous[trial, "back"]["tip"]), 2)
        self.assertEqual(previous["idle-used", "inverted"]["starts"], "2")

    def test_second_trigger_mask(self):
        for expired in (False, True):
            b = Board(self.p)
            self.fresh(b)
            expected = "10" if expired else "11"
            self.assertEqual(b.step(1, 1, expire=expired, force_low="U15.9"), expected)
            self.assertEqual((b.step(1, 1), b.triggers), (expected, 1))

    def test_actual_deadlines(self):
        for fault in ({"U9.5": 1}, {"U9.5": 1, "U9.13": 1}, FROZEN, {}):
            b = Board(self.p)
            self.fresh(b)
            self.assertEqual(b.step(1, 1, drive=fault), "11")
            b.step(1, 1, drive=fault, close=True)
            self.assertEqual(
                b.step(1, 1, drive=fault, aged=True),
                "01" if "U9.5" in fault else "10" if fault else "00",
            )
            self.assertNotEqual(b.step(1, 1, drive=fault), "11")
            self.assertEqual((b.step(1, 1), b.triggers), ("00", 1))
            self.fresh(b)

    def test_aperture_and_history_are_distinct(self):
        for loose in ("U15.9", "U8.9", "U16.6", "U9.5", "U9.11"):
            for within in (True, False):
                with self.subTest(pin=loose, within=within):
                    b = Board(self.p)
                    b.step(0, 0)
                    b.step(1, 0)
                    held = (
                        {"local_clear": True}
                        if loose == "U9.11"
                        else {"force_low": loose}
                    )
                    self.assertNotEqual(b.step(1, 1, **held), "11")
                    self.assertEqual(b.triggers, int(loose == "U9.5"))
                    if not within:
                        b.step(1, 1, close=True, **held)
                    # A timer *output* stuck low can hide an internal pulse;
                    # the launch window alone cannot catch its return.
                    self.assertEqual(b.step(1, 1) == "11", within or loose == "U9.5")
                    self.assertEqual(b.triggers, int(within or loose == "U9.5"))

    def test_launch_is_a_real_pulse(self):
        b = Board(self.p)
        self.fresh(b)
        self.assertEqual(b.step(1, 1, drive={"U11.1": 1}), "11")
        self.assertEqual(b.triggers, 1)
        self.assertTrue(b.v["/early"])
        self.assertEqual(b.step(1, 1, close=True), "11")
        self.assertFalse(b.v["/early"])
        self.assertFalse(b.v["/start"])
        self.assertEqual(b.step(1, 1, expire=True), "10")
        self.assertEqual((b.step(1, 1, drive={"U11.1": 1}), b.triggers), ("10", 1))

    def test_raw_pulse_is_not_a_grant(self):
        b = Board(self.p)
        b.step(0, 0)
        self.assertEqual(b.step(0, 1), "00")
        self.assertTrue(b.v["/early"])
        self.assertEqual(b.step(1, 1), "00")
        self.assertEqual(b.triggers, 0)
        self.assertEqual(b.step(1, 1, close=True), "00")
        self.assertEqual(b.step(1, 0), "00")
        self.assertEqual(b.step(1, 1), "00")
        self.fresh(b)

    def test_bad_driver(self):
        for bad in ("U9.4", "U9.9", "U9.11", "U9.12", "U17.2", "absent"):
            with self.assertRaises(ValueError):
                Board(self.p).step(1, 1, drive={bad: 1})
