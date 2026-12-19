"""Stop once and grant a new draw, not just an always-off model."""

import unittest

from check import HERE, PRIOR, control, export
from stop import Board

Control = control.Board


def start(board, **fault):
    assert board.step(0, 0, **fault) == "00"
    assert board.step(1, 0, **fault) == "00"
    assert board.step(1, 1, **fault) == "11"
    assert board.triggers == 1


class Stop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = export(HERE)
        cls.old = export(PRIOR)

    def test_control(self):
        b = Control(self.old)
        start(b, open_clamp=True)
        self.assertEqual(b.step(1, 1, "usb", open_clamp=True), "11")
        b = Control(self.old)
        start(b)
        self.assertEqual(b.step(1, 1, force_low="U11.13"), "10")
        self.assertEqual((b.step(1, 1), b.triggers), ("11", 2))

    def test_ports(self):
        for key in ("cc1", "cc2", "usb"):
            for opts in ({}, {"open_clamp": True}, {"open_backup": True}):
                b = Board(self.p)
                start(b, **opts)
                self.assertEqual(b.step(1, 1, key, **opts), "10")
                self.assertEqual(b.step(1, 1, **opts), "10")
                self.assertFalse(any(b.q))
                self.fresh(b, **opts)

    def fresh(self, b, **opts):
        self.assertEqual(b.step(1, 0, **opts), "00")
        self.assertEqual(b.step(1, 1, **opts), "10")
        self.assertEqual(b.triggers, 1)
        b.step(0, 0, **opts)
        b.step(1, 0, **opts)
        self.assertEqual((b.step(1, 1, **opts), b.triggers), ("11", 2))

    def test_timer_rearm(self):
        for expire in (False, True):
            for pin in ("U11.13", "U8.13", "U10.13"):
                b = Board(self.p)
                start(b)
                if expire:
                    self.assertEqual(b.step(1, 1, expire=True), "10")
                self.assertEqual(b.step(1, 1, force_low=pin), "10")
                self.assertEqual(b.step(1, 1), "10")
                self.fresh(b)

    def test_previous_escapes(self):
        for opts in ({}, {"force_low": "U11.10"}, {"open_loss": True}):
            b = Board(self.p)
            start(b, **opts)
            self.fresh(b, **opts)

    def test_negative_controls(self):
        b = Board(self.p)
        start(b)
        self.assertEqual(b.step(1, 1, "cc1", open_clamp=True, open_backup=True), "11")
        with self.assertRaises(ValueError):
            b.step(1, 1, force_low="U11.12")

    def test_seen_requires_preparation(self):
        b = Board(self.p)
        b.step(0, 0)
        b.step(1, 0, hold_memory=True)
        self.assertEqual(b.step(1, 1, hold_memory=True), "11")
        self.assertFalse(b.seen)
        b.step(1, 1)
        self.assertFalse(b.seen)
        b.step(1, 1, force_low="U11.13")
        self.assertEqual((b.step(1, 1), b.triggers), ("11", 2))

    def test_exhaust(self):
        from stop import explore

        for opts in (
            {},
            {"open_clamp": True},
            {"open_backup": True},
            {"force_low": "U11.10"},
            {"open_loss": True},
        ):
            result = explore(self.p, **opts)
            self.assertEqual(result["miss"], 0, result)
            self.assertGreater(
                min(result[k] for k in ("retry", "fresh", "expiry", "overlap")), 0
            )
        bad = explore(self.p, open_clamp=True, open_backup=True)
        self.assertGreater(bad["miss"], 0)

    def test_seen_pin_disturbance_after_expiry(self):
        b = Board(self.p)
        start(b)
        self.assertEqual(b.step(1, 1, expire=True), "10")
        self.assertTrue(b.seen)
        self.assertEqual((b.step(1, 1, force_low="U15.9"), b.triggers), ("11", 2))
