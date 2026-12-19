"""Require genuine starts and test the previous failures on both pin maps."""

import unittest
from pathlib import Path

from edges import Board, export

HERE = Path(__file__).resolve().parent
PREV = HERE.with_name("rearm-01")


def replay(pins, cause, expired=False):
    b = Board(pins)

    def act(g, e, pulse=False, elapsed=False):
        fault = cause if pulse or cause == "U11.10" else None
        pair = b.step(g, e, expire=elapsed, force_low=fault)
        return pair, b.triggers

    idle, press, draw = act(0, 0), act(1, 0), act(1, 1)
    if expired:
        assert act(1, 1, elapsed=True) == ("10", 1)
    drop = act(1, 0)
    act(1, 0, pulse=True)
    act(1, 0)
    retry = act(1, 1)
    act(0, 0)
    act(1, 0)
    fresh = act(1, 1)
    return idle, press, draw, drop, retry, fresh


class Restart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = export(PREV)
        cls.pins = export(HERE)

    def test_control(self):
        self.assertEqual(replay(self.old, "U11.10")[3:5], (("01", 1), ("11", 1)))
        self.assertEqual(replay(self.old, "U10.13")[3:5], (("00", 1), ("11", 2)))
        self.assertEqual(replay(self.old, "U10.13", True)[4], ("11", 2))

    def test_stop_and_recover(self):
        for fault in (None, "U11.10", "U10.13"):
            for elapsed in (False, True):
                with self.subTest(fault=fault, elapsed=elapsed):
                    self.assertEqual(
                        replay(self.pins, fault, elapsed),
                        (
                            ("00", 0),
                            ("00", 0),
                            ("11", 1),
                            ("00", 1),
                            ("10", 1),
                            ("11", 2),
                        ),
                    )

    def test_release_and_port(self):
        for port in ("cc1", "cc2", "usb", ""):
            for enabled in (False, True):
                b = Board(self.pins)
                b.step(0, 0)
                b.step(1, 0)
                if enabled:
                    self.assertEqual(b.step(1, 1), "11")
                self.assertEqual(
                    b.step(bool(port), enabled, port), str(int(enabled)) + "0"
                )
                if not port and not enabled:
                    continue  # pressing again at idle is allowed
                self.assertEqual(b.step(1, 1), "10")
                self.assertEqual(b.step(1, 0), "00")
                self.assertEqual(b.step(1, 1), "10")
                b.step(0, 0)
                b.step(1, 0)
                self.assertEqual(b.step(1, 1), "11")
