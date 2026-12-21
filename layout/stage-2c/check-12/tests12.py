"""Retain 2c.05 circuit tests and 2c.11 axis tests on the appropriate populations."""

import os
import unittest
from pathlib import Path

import pcbnew as k
from test_axis import Axis as OldAxis
from test_board import Study as Control

from test_mount import Mechanics, points


class Circuit(Control):
    def setUp(self):
        super().setUp()
        self.assertEqual(len(self.all), 139)
        self.all = [f for f in self.all if f.GetReference() not in points]
        self.fp = {f.GetReference(): f for f in self.all}

    def test_only_mechanical_ungrouped(self):
        self.assertEqual(
            {
                f.GetReference()
                for f in self.b.GetFootprints()
                if not f.GetParentGroup()
            },
            set(points),
        )
        self.assertTrue(
            all(self.b.FindFootprintByReference(r).IsLocked() for r in points)
        )


class Axis(OldAxis):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.old = k.LoadBoard(
            str(Path(os.environ["PREV"]).parent / "pocket-10/Pocket.kicad_pcb")
        )


if __name__ == "__main__":
    suite = unittest.TestSuite(
        [
            cls("test_" + name)
            for cls, names in [
                (
                    Circuit,
                    "parts links spacing move_each_group only_mechanical_ungrouped",
                ),
                (Axis, "centers profile contacts_and_anchors library backlight audio"),
                (Mechanics, "pattern sensor outline copper_guards rear_post_diameter"),
            ]
            for name in names.split()
        ]
    )
    res = unittest.TextTestRunner().run(suite)
    if not res.wasSuccessful():
        raise SystemExit(1)
