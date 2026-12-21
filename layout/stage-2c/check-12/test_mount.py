"""Exercise the native mechanical contract, independently of the routing generator."""

import math
import unittest
from pathlib import Path

import pcbnew as k
from extract import mm as raw


def mm(x):
    return tuple(raw(x))


points = {
    "H1": (2.75, 2.75),
    "H2": (31.75, 2.75),
    "H3": (2.75, 53.75),
    "H4": (31.75, 53.75),
}


class Mechanics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
        cls.fp = {f.GetReference(): f for f in cls.b.GetFootprints()}

    def test_pattern(self):
        self.assertEqual({k for k in self.fp if k.startswith("H")}, set(points))
        self.assertEqual(len(self.fp), 139)
        for r, xy in points.items():
            f = self.fp[r]
            (p,) = list(f.Pads())
            self.assertTrue(
                f.IsExcludedFromBOM()
                and f.IsExcludedFromPosFiles()
                and f.GetAttributes() & k.FP_BOARD_ONLY
            )
            self.assertTrue(p.IsNPTHWithNoCopper())
            self.assertEqual(k.ToMM(p.GetDrillSize()), (3.4, 3.4))
            self.assertEqual(mm(p.GetPosition()), xy)
            self.assertEqual(p.GetNetCode(), 0)
            self.assertFalse(p.GetNumber())
            self.assertFalse(p.IsOnLayer(k.F_Paste) or p.IsOnLayer(k.B_Paste))

    def test_rear_post_diameter(self):
        for ref in points:
            f = self.fp[ref]
            g = f.GraphicalItems()
            circles = [
                k.Cast_to_PCB_SHAPE(g[i])
                for i in range(g.size())
                if g[i].GetLayer() == k.User_3 and g[i].Type() == k.PCB_SHAPE_T
            ]
            self.assertEqual(len(circles), 1)
            self.assertEqual(circles[0].GetRadius(), 3700000)
            self.assertEqual(mm(circles[0].GetCenter()), points[ref])

    def test_sensor(self):
        f = self.fp["U104"]
        (p,) = [t for t in f.Pads() if t.IsNPTHWithNoCopper()]
        self.assertEqual(mm(p.GetPosition()), (17.25, 53.40))
        self.assertEqual(k.ToMM(p.GetDrillSize()), (0.5, 0.5))
        self.assertTrue(f.IsFlipped())
        self.assertLess(
            math.dist(
                mm(f.FindPadByNumber("3").GetPosition()),
                mm(self.fp["C109"].FindPadByNumber("1").GetPosition()),
            ),
            2.92,
        )

    def test_copper_guards(self):
        self.assertEqual(
            sum(
                1
                for z in self.b.Zones()
                if z.GetIsRuleArea()
                and z.GetDoNotAllowZoneFills()
                and z.GetDoNotAllowTracks()
                and z.GetDoNotAllowVias()
            ),
            4,
        )

    def test_outline(self):
        d = self.b.Drawings()
        edges = [
            k.Cast_to_PCB_SHAPE(d[i])
            for i in range(d.size())
            if d[i].GetLayer() == k.Edge_Cuts
        ]
        self.assertEqual(len(edges), 5)
        (out,) = [q for q in edges if q.GetShape() == k.SHAPE_T_RECT]
        self.assertEqual(mm(out.GetStart()), (0.0, 0.0))
        self.assertEqual(mm(out.GetEnd()), (34.5, 56.733333))
        self.assertEqual(out.GetCornerRadius(), 1200000)
        self.assertEqual(
            sorted(mm(q.GetArcMid()) for q in edges if q.GetShape() == k.SHAPE_T_ARC),
            [(5.95, 37.75), (28.55, 37.75)],
        )


if __name__ == "__main__":
    unittest.main()
