"""Direct geometry tests; check the old off-axis cut as a negative control."""

import math
import os
import unittest
from collections import Counter
from pathlib import Path

import pcbnew as k
import test_join
from test_join import mm


def datums(b):
    drawings = b.Drawings()
    ends = []
    frame = []
    for i in range(drawings.size()):
        a = drawings[i]
        if a.Type() != k.PCB_SHAPE_T:
            continue
        g = k.Cast_to_PCB_SHAPE(a)
        if g.GetLayer() == k.Edge_Cuts and g.GetShape() == k.SHAPE_T_ARC:
            ends.append(mm(g.GetArcMid()))
        if (
            b.GetLayerName(g.GetLayer()) == "Face-study"
            and g.GetShape() == k.SHAPE_T_RECT
            and mm(g.GetEnd())[1] == 35.65
        ):
            frame.extend([mm(g.GetStart()), mm(g.GetEnd())])
    j = b.FindFootprintByReference("J2")
    row = [mm(j.FindPadByNumber(str(i)).GetPosition()) for i in (1, 30)]
    assert (
        len(ends) == len(frame) == 2
        and row[0][1] == row[1][1]
        and row[0][0] > row[1][0]
    )
    assert ends[0][1] == ends[1][1] == 37.75
    return [round((a[0] + c[0]) / 2, 6) for a, c in (frame, ends, row)], round(
        abs(ends[0][0] - ends[1][0]), 6
    )


class Axis(unittest.TestCase):
    test_contacts_and_anchors = test_join.Join.test_contacts_and_anchors
    test_library = test_join.Join.test_library

    @classmethod
    def setUpClass(cls):
        cls.b = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
        cls.fp = cls.b.FindFootprintByReference("J2")
        cls.old = k.LoadBoard(
            str((Path(os.environ["PREV"]) / "Pocket.kicad_pcb").resolve())
        )

    def test_centers(self):
        self.assertEqual(datums(self.old), ([17.25, 18.375, 17.25], 21.45))
        new, w = datums(self.b)
        self.assertEqual(new, [17.25] * 3)
        self.assertEqual(w, 22.60)
        self.assertGreater(w, datums(self.old)[1])
        self.assertEqual(self.fp.GetOrientationDegrees(), 180)
        self.assertEqual(mm(self.fp.GetPosition()), (17.25, 18.935))
        self.assertEqual(self.fp.GetLayer(), k.B_Cu)
        self.assertEqual(self.fp.GetFieldText("CandidateCode"), "C19273934")
        self.assertEqual(self.fp.GetFieldText("MPN"), "HC-FPC-0.5-30P-FH20")
        self.assertEqual(self.b.GetDesignSettings().m_CopperEdgeClearance, 500000)

    def test_profile(self):
        b = self.b
        d = b.Drawings()
        cuts = []
        guides = []
        for i in range(d.size()):
            if d[i].Type() != k.PCB_SHAPE_T:
                continue
            s = k.Cast_to_PCB_SHAPE(d[i])
            a = mm(s.GetStart())
            c = mm(s.GetEnd())
            if s.GetLayer() == k.Edge_Cuts:
                self.assertEqual(s.GetWidth(), 50000)
                v = s.GetShape()
                cuts.append(
                    (
                        s.GetShapeStr(),
                        a,
                        c,
                        mm(s.GetArcMid())
                        if v == k.SHAPE_T_ARC
                        else s.GetCornerRadius()
                        if v == k.SHAPE_T_RECT
                        else None,
                    )
                )
            elif s.GetShape() == k.SHAPE_T_RECT:
                guides.append((b.GetLayerName(s.GetLayer()), a, c))
        self.assertCountEqual(
            cuts,
            [
                ("Rect", (0, 0), (34.5, 56.733333), 1200000),
                ("Line", (6.85, 36.85), (27.65, 36.85), None),
                ("Line", (27.65, 38.65), (6.85, 38.65), None),
                ("Arc", (6.85, 38.65), (6.85, 36.85), (5.95, 37.75)),
                ("Arc", (27.65, 36.85), (27.65, 38.65), (28.55, 37.75)),
            ],
        )
        for row in [
            ("Face-study", (1.49, 1.93), (33.01, 35.65)),
            ("Face-study", (3.38, 3.38), (31.12, 31.12)),
            ("Face-study", (5.95, 35.65), (28.55, 38.65)),
            ("Rear-study", (8.65, 21.635), (25.85, 37.75)),
        ]:
            self.assertIn(row, guides)
        # With a centered panel the fold and the rear lane agree at every station.
        self.assertEqual(
            {
                round((a[0] + c[0]) / 2, 6)
                for l, a, c in guides
                if l in ("Face-study", "Rear-study")
                and c[1] in (35.65, 31.12, 38.65, 37.75)
            },
            {17.25},
        )

    def test_inventory(self):
        def rows(b):
            return {
                f.GetReference(): (
                    f.GetFPIDAsString(),
                    f.GetLayer(),
                    f.GetParentGroup().GetName(),
                    f.GetValue(),
                    tuple(m.m_Filename for m in f.Models()),
                    Counter(
                        (
                            p.GetNumber(),
                            p.GetNetname(),
                            tuple(p.GetSize()),
                            p.m_Uuid.AsString(),
                        )
                        for p in f.Pads()
                    ),
                )
                for f in b.GetFootprints()
            }

        self.assertEqual(rows(self.b), rows(self.old))
        for f in self.b.GetFootprints():
            for model in f.Models():
                self.assertTrue(model.m_Filename.startswith("${KIPRJMOD}/Shapes/"))
                self.assertTrue(
                    Path(model.m_Filename.replace("${KIPRJMOD}/", "")).is_file()
                )
        prev = Path(os.environ["PREV"])
        for n in ["parts.csv", "pins.csv", "Pocket.kicad_dru", "Pocket.kicad_pro"]:
            self.assertEqual((prev / n).read_bytes(), Path(n).read_bytes())

    def test_backlight(self):
        def pin(r, i):
            return mm(
                self.b.FindFootprintByReference(r).FindPadByNumber(str(i)).GetPosition()
            )

        for a, c in [
            (("J2", 29), ("R22", 1)),
            (("Q1", 3), ("R22", 2)),
            (("R21", 1), ("Q1", 1)),
        ]:
            self.assertLess(math.dist(pin(*a), pin(*c)), 5.1)
        items = self.b.Tracks()
        lens = [
            k.ToMM(items[i].GetLength())
            for i in range(items.size())
            if items[i].GetNetname().endswith("/LED_K")
        ]
        self.assertTrue(lens)
        self.assertLess(sum(lens), 6)

    def test_audio(self):
        old, new = [
            mm(b.FindFootprintByReference("U3").GetPosition())
            for b in (self.old, self.b)
        ]
        self.assertGreater(new[1] - old[1], 0.2)


if __name__ == "__main__":
    unittest.main()
