"""Independent readback. Run in the scratch copy with the fresh XML export."""

import csv
import itertools
import math
import os
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pcbnew as k


def rows(name):
    with open(name, newline="") as f:
        return list(csv.DictReader(f))


def xy(x):
    v = x.GetPosition()
    return (round(k.ToMM(v.x) - 100, 6), round(k.ToMM(v.y) - 35, 6))


def compare(actual, expected):
    if Counter(actual) != Counter(expected):
        raise ValueError("changed pad or net")


def box(f):
    f.BuildCourtyardCaches()
    shape = f.GetCourtyard(k.F_CrtYd)
    assert shape.OutlineCount() == 1, f.GetReference()
    b = shape.BBox()
    return (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())


def clear(a, b):
    return max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3]) > 0


class Study(unittest.TestCase):
    def setUp(self):
        filename = Path("Pocket.kicad_pcb").resolve()
        self.assertTrue(filename.is_file(), "missing placement study")
        if not hasattr(Study, "board"):
            Study.board = k.LoadBoard(str(filename))
        self.b = self.board
        self.all = list(self.b.GetFootprints())
        self.fp = {f.GetReference(): f for f in self.all}
        self.parts = rows("parts.csv")

    def test_parts(self):
        self.assertEqual(len(self.all), 135)
        self.assertEqual(
            Counter(f.GetReference() for f in self.all),
            Counter(r["ref"] for r in self.parts),
        )
        self.assertEqual(len(self.fp), 135)
        for p in self.parts:
            r = p["ref"]
            f = self.fp[r]
            self.assertEqual(f.GetFPIDAsString(), p["footprint"], r)
            self.assertEqual(f.GetValue(), p["value"], r)
            for field, key in [("MPN", "mpn"), ("CandidateCode", "code")]:
                self.assertEqual(f.GetFieldText(field), p[key], r)
            self.assertEqual(f.GetLayer(), k.F_Cu)
            self.assertFalse(f.IsDNP() or f.IsLocked())
            self.assertEqual(f.IsExcludedFromBOM(), p["fit"] == "bare", r)
            self.assertEqual(f.IsExcludedFromPosFiles(), p["fit"] == "bare", r)
            models = list(f.Models())
            self.assertEqual(len(models), int(p["qty"]), r)
            for m in models:
                self.assertTrue(
                    Path(m.m_Filename.replace("${KIPRJMOD}/", "")).is_file(), r
                )

    def test_links(self):
        root = ET.parse(os.environ["NET_XML"])
        expected = {}
        for net in root.findall("nets/net"):
            for n in net.findall("node"):
                key = n.get("ref"), n.get("pin")
                self.assertNotIn(key, expected)
                expected[key] = net.get("name")
        self.assertEqual(len(expected), 544)
        pairs = [
            (f.GetReference(), p.GetNumber(), p.GetNetname())
            for f in self.all
            for p in f.Pads()
            if p.GetNumber()
        ]
        self.assertEqual(len(pairs), 577)
        terms = [(r, i, name) for (r, i), name in expected.items()]
        compare(set(pairs), terms)
        with self.assertRaisesRegex(ValueError, "net"):
            compare(terms[1:] + [terms[0][:2] + ("wrong",)], terms)
        with self.assertRaisesRegex(ValueError, "pad"):
            compare(terms[1:] + [terms[1]], terms)
        for c in root.findall("components/comp"):
            f = self.fp[c.get("ref")]
            path = (
                "/3dc1993c-a3b2-4a86-b467-13cb5ca1e8b7"
                + c.find("sheetpath").get("tstamps")
                + c.findtext("tstamps")
            )
            self.assertEqual(f.GetPath().AsString(), path)

    def test_move_each_group(self):
        self.assertFalse(self.b.GroupsSanityCheck(False))
        gs = self.b.Groups()
        groups = [gs[i] for i in range(len(gs)) if not gs[i].GetParentGroup()]
        self.assertEqual(len(groups), 13)
        self.assertEqual(
            sorted(g.GetName()[:2] for g in groups), [f"{i:02}" for i in range(1, 14)]
        )
        want = {s["ref"]: s["group"] for s in rows("groups.csv")}
        self.assertEqual(set(want), set(self.fp))
        before = {r: xy(f) for r, f in self.fp.items()}
        for g in groups:
            self.assertFalse(g.IsLocked())
            g.Move(k.VECTOR2I_MM(1, 2))
            after = {r: xy(f) for r, f in self.fp.items()}
            g.Move(k.VECTOR2I_MM(-1, -2))
            changed = {r for r in before if after[r] != before[r]}
            self.assertEqual(
                changed, {r for r in want if want[r] == g.GetName()}, g.GetName()
            )
            for r in changed:
                self.assertAlmostEqual(after[r][0] - before[r][0], 1)
                self.assertAlmostEqual(after[r][1] - before[r][1], 2)
            self.assertEqual(before, {r: xy(f) for r, f in self.fp.items()})

    def test_spacing(self):
        boxes = {r: box(f) for r, f in self.fp.items()}
        self.assertFalse(clear(boxes["U1"], boxes["U1"]))
        clashes = [
            (r, s)
            for r, s in itertools.combinations(boxes, 2)
            if not clear(boxes[r], boxes[s])
        ]
        self.assertEqual(clashes, [])

    def test_no_route(self):
        self.assertEqual(self.b.Tracks().size(), 0)
        self.assertEqual(len(self.b.Zones()), 0)
        self.assertEqual(self.b.GetCopperLayerCount(), 4)
        dr = self.b.Drawings()
        self.assertFalse(any(dr[i].IsOnCopperLayer() for i in range(dr.size())))
        edge = [
            k.Cast_to_PCB_SHAPE(dr[i])
            for i in range(dr.size())
            if dr[i].GetLayer() == k.Edge_Cuts
        ]
        self.assertEqual(len(edge), 4)
        self.assertEqual(
            Counter(tuple(k.ToMM(t)) for s in edge for t in [s.GetStart(), s.GetEnd()]),
            Counter({(x, y): 2 for x in [100, 194] for y in [35, 167]}),
        )

    def test_access(self):
        for r, x, theta in [("J4", 3.15, 270), ("J5", 86.55, 270), ("SW1", 2.45, 270)]:
            self.assertEqual(xy(self.fp[r])[0], x, r)
            self.assertEqual(self.fp[r].GetOrientationDegrees() % 360, theta, r)
        j = self.fp["J2"]
        self.assertEqual(abs(j.GetOrientationDegrees()), 180)
        self.assertGreater(
            xy(j.FindPadByNumber("1"))[0], xy(j.FindPadByNumber("30"))[0]
        )
        pads = [xy(f) for r, f in self.fp.items() if r.startswith("TP")]
        self.assertEqual(len(pads), 15)
        self.assertGreaterEqual(
            min(math.dist(a, b) for a, b in itertools.combinations(pads, 2)), 2.5
        )
        up, down, left, right, a, b, select, start = [
            xy(self.fp["SW" + str(i)]) for i in range(2, 10)
        ]
        self.assertEqual(up[0], down[0])
        self.assertEqual(left[1], right[1])
        self.assertTrue(
            up[1] < left[1] < down[1] and left[0] < up[0] < right[0] < b[0] < a[0]
        )
        self.assertGreater(b[1], a[1])
        self.assertGreater(min(select[1], start[1]), down[1])
        self.assertGreater(start[0], select[0])


if __name__ == "__main__":
    unittest.main()
