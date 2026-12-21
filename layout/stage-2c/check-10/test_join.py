"""Board-level assertions for the 30-way Hong Cheng fit study (KiCad Python)."""

import csv
import os
import unittest
from pathlib import Path

import pcbnew as k

MPN = "HC-FPC-0.5-30P-FH20"
LIB = "HC_FPC_0.5_30P_FH20"


def mm(p):
    return tuple(round(u - v, 6) for u, v in zip(k.ToMM(p), (100, 35)))


class Join(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
        cls.fp = cls.b.FindFootprintByReference("J2")

    def test_mate(self):
        j = self.fp
        self.assertEqual(j.GetFieldText("MPN"), MPN)
        self.assertEqual(j.GetFieldText("CandidateCode"), "C19273934")
        self.assertEqual(j.GetFPIDAsString(), "Pocket:" + LIB)
        self.assertEqual(j.GetLayer(), k.B_Cu)
        self.assertEqual(j.GetOrientationDegrees(), 180)
        self.assertEqual(mm(j.GetPosition()), (17.25, 18.935))
        self.assertEqual(
            j.Models()[0].m_Filename, "${KIPRJMOD}/Shapes/HC30_envelope.step"
        )
        self.assertEqual(self.b.GetTitleBlock().GetRevision(), "2c.10")

    def test_contacts_and_anchors(self):
        pads = list(self.fp.Pads())
        self.assertEqual(len(pads), 32)
        for i in range(1, 31):
            p = self.fp.FindPadByNumber(str(i))
            self.assertEqual(mm(p.GetPosition()), (24.5 - 0.5 * (i - 1), 16.835))
            self.assertEqual(k.ToMM(p.GetSize()), (0.32, 1.5))
            self.assertEqual(k.ToMM(p.GetSolderPasteMargin(k.B_Paste)), (0, 0))
        self.assertEqual(
            sorted(mm(p.GetPosition()) for p in pads if p.GetNumber() == "MP"),
            [(8.3, 19.435), (26.2, 19.435)],
        )
        for p in pads:
            self.assertTrue(all(p.IsOnLayer(l) for l in (k.B_Cu, k.B_Mask, k.B_Paste)))
            if p.GetNumber() == "MP":
                self.assertEqual(k.ToMM(p.GetSize()), (2, 1.7))
                self.assertEqual(p.GetNetname(), "GND")
        self.assertEqual(
            self.fp.FindPadByNumber("28").GetNetname().split("/")[-1], "SYS_3V3"
        )
        self.assertEqual(
            self.fp.FindPadByNumber("29").GetNetname().split("/")[-1], "LED_K"
        )

    def test_library(self):
        path = Path("Pocket.pretty")
        self.assertTrue((path / (LIB + ".kicad_mod")).is_file())
        a = k.PCB_IO_KICAD_SEXPR().FootprintLoad(str(path.resolve()), LIB)
        self.assertEqual(a.GetLayer(), k.F_Cu)
        # The KiCad 10 flip implementation dereferences the owning board.
        host = k.BOARD()
        host.Add(a)
        a.Flip(a.GetPosition(), k.FLIP_DIRECTION_LEFT_RIGHT)
        a.SetOrientationDegrees(180)
        a.SetPosition(self.fp.GetPosition())

        def geom(fp):
            return sorted(
                (
                    p.GetNumber(),
                    mm(p.GetPosition()),
                    k.ToMM(p.GetSize()),
                    p.GetLayerSet().FmtHex(),
                    tuple(p.GetSolderPasteMargin(k.B_Paste)),
                )
                for p in fp.Pads()
            )

        self.assertEqual(geom(a), geom(self.fp))

    def test_baseline(self):
        b = k.LoadBoard(
            str((Path(os.environ["BASE09"]) / "Pocket.kicad_pcb").resolve())
        )

        def features(b):
            d = b.Drawings()
            return sorted(
                (
                    t.GetShapeStr(),
                    tuple(t.GetStart()),
                    tuple(t.GetEnd()),
                    tuple(t.GetArcMid())
                    if t.GetShape() == k.SHAPE_T_ARC
                    else t.GetCornerRadius()
                    if t.GetShape() == k.SHAPE_T_RECT
                    else None,
                    t.GetWidth(),
                )
                for i in range(d.size())
                if d[i].GetLayer() == k.Edge_Cuts
                for t in [k.Cast_to_PCB_SHAPE(d[i])]
            )

        self.assertEqual(features(self.b), features(b))
        self.assertEqual(self.b.GetDesignSettings().m_CopperEdgeClearance, 500000)

        def sites(b):
            return sorted(
                (
                    f.GetReference(),
                    mm(f.GetPosition()),
                    f.GetLayer(),
                    f.GetOrientationDegrees(),
                    f.GetFPIDAsString(),
                    f.GetParentGroup().GetName(),
                    sorted(
                        (
                            p.GetNumber(),
                            mm(p.GetPosition()),
                            tuple(p.GetSize()),
                            p.GetNetname(),
                        )
                        for p in f.Pads()
                    ),
                )
                for f in b.GetFootprints()
                if f.GetReference() != "J2"
            )

        self.assertEqual(sites(self.b), sites(b))

        def parts(root):
            with (root / "parts.csv").open() as f:
                return {x["ref"]: x for x in csv.DictReader(f)}

        before, after = parts(Path(os.environ["BASE09"])), parts(Path.cwd())
        self.assertEqual([r for r in before if before[r] != after[r]], ["J2"])


if __name__ == "__main__":
    unittest.main()
