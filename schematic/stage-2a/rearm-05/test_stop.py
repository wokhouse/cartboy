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
            # Fault insertion during a live window can itself extend it.
            # Separate that escape from recovery with stale request high.
            for g in (used, 0, 1):
                b.step(g, 1, drive={"U11.1": 1})
            self.assertEqual((b.step(1, 1), b.triggers), ("00", 2 * int(used)))
            self.assertEqual(b.step(1, 0), "00")
            self.assertEqual((b.step(1, 1), b.triggers), ("00", 2 * int(used)))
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
        self.assertEqual((b.step(1, 1, drive={"U11.1": 1}), b.triggers), ("11", 2))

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
                min(result[k] for k in ("fresh", "overlap", "expiry", "retry")), 0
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
        previous = {(x["trial"], x["step"]): x for x in rows(PRIOR / "load.csv")}
        for trial in ("frozen-3", "idle-unused", "idle-used"):
            self.assertGreater(float(previous[trial, "back"]["tip"]), 2)

    def test_second_trigger_mask(self):
        for expired in (False, True):
            b = Board(self.p)
            self.fresh(b)
            expected = "10" if expired else "11"
            self.assertEqual(b.step(1, 1, expire=expired, force_low="U15.9"), expected)
            self.assertEqual((b.step(1, 1), b.triggers), (expected, 1))
