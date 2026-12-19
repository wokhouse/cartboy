"""Pin-level command histories. ON means both commands, not measured power."""

import unittest
from pathlib import Path

from edges import Board, export

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[2] / "layout/stage-2a/route-03"


def draw(b):
    return [b.step(0, 0), b.step(1, 0), b.step(1, 1)]


class Control(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins = export(OLD)

    def test_control_reproduces_restart_not_retrigger(self):
        b = Board(self.pins)
        self.assertEqual(draw(b), ["00", "00", "11"])
        self.assertEqual(b.step(1, 0), "01")
        self.assertEqual(b.step(1, 1), "11")
        self.assertEqual(b.triggers, 1)
        self.assertEqual(b.step(1, 1, expire=True), "10")
        self.assertEqual(b.step(1, 0), "00")
        self.assertEqual(b.step(1, 1), "10")
        self.assertEqual(draw(b), ["00", "00", "11"])
        self.assertEqual(b.triggers, 2)

    def test_native_release_and_veto(self):
        for event in ("cc1", "cc2", "usb", "release"):
            b = Board(self.pins)
            self.assertEqual(draw(b)[-1], "11")
            self.assertEqual(
                b.step(event != "release", 1, port=event if event != "release" else ""),
                "10",
            )
            self.assertEqual(b.step(1, 1), "10")
            self.assertEqual(draw(b)[-1], "11")


class Revised(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins = export(HERE)

    def test_populated_pin_delta(self):
        from check import validate

        validate(self.pins)
        for pin, wrong in (("U8.11", "/en"), ("U9.3", "/v33"), ("C22.2", "/en")):
            with self.subTest(pin=pin), self.assertRaisesRegex(ValueError, pin):
                validate({**self.pins, pin: wrong})

    def test_cancel_and_retry(self):
        b = Board(self.pins)
        self.assertEqual(draw(b), ["00", "00", "11"])
        stop = b.step(1, 0)
        retry = b.step(1, 1)
        self.assertEqual((stop, retry), ("00", "10"))
        for _ in range(8):
            self.assertEqual(b.step(1, 0), "00")
            self.assertEqual(b.step(1, 1), "10")
        self.assertEqual(b.triggers, 1)
        self.assertEqual(draw(b), ["00", "00", "11"])
        self.assertEqual(b.triggers, 2)

    def test_held_enable_at_pressure_edge(self):
        b = Board(self.pins)
        self.assertEqual(draw(b)[-1], "11")
        self.assertEqual(b.step(0, 1), "10")
        self.assertEqual(b.step(1, 1), "10")
        self.assertEqual(b.step(1, 0), "00")
        self.assertEqual(b.step(1, 1), "10")
        self.assertEqual(draw(b)[-1], "11")

    def test_expiry_has_no_new_edge(self):
        b = Board(self.pins)
        self.assertEqual(draw(b)[-1], "11")
        self.assertEqual(b.step(1, 1, expire=True), "10")
        self.assertEqual(b.step(1, 1), "10")
        self.assertEqual(b.step(1, 0), "00")
        self.assertEqual(b.step(1, 1), "10")
        self.assertEqual(b.triggers, 1)
        self.assertEqual(draw(b)[-1], "11")

    def test_port_cancels_used_and_unused_grants(self):
        for port in ("cc1", "cc2", "usb"):
            for enabled in (False, True):
                b = Board(self.pins)
                b.step(0, 0)
                b.step(1, 0)
                self.assertEqual(b.step(1, enabled), "11" if enabled else "00")
                self.assertEqual(
                    b.step(1, enabled, port=port), "10" if enabled else "00"
                )
                self.assertEqual(b.step(1, 0), "00")
                self.assertEqual(b.step(1, 1), "10")
                self.assertEqual(draw(b)[-1], "11")


if __name__ == "__main__":
    unittest.main()
