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


if __name__ == "__main__":
    unittest.main()
