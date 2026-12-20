"""Acceptance checks against the reopened KiCad document, in the front view."""

import csv
import math
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pcbnew as k


def pos(x):
    p = k.ToMM(x.GetPosition())
    return round(p[0] - 100, 6), round(p[1] - 35, 6)


def board():
    p = Path("Pocket.kicad_pcb")
    assert p.exists(), "no game PCB"
    return k.LoadBoard(str(p.resolve()))


class Physical(unittest.TestCase):
    def setUp(self):
        if not hasattr(Physical, "active"):
            Physical.active = board()
        self.b = Physical.active
        parts = list(self.b.GetFootprints())
        self.p = {f.GetReference(): f for f in parts}
        self.assertEqual(len(parts), len(self.p))

    def test_mounts(self):
        # 3787 drawing: the card faces left, X2 exits south, screen faces the player.
        holes = sorted(
            pos(f) for r, f in self.p.items() if r in ("H1", "H2", "H3", "H4")
        )
        want = [
            (round(48 + x - 16.8275, 6), round(26 + y - 15.875, 6))
            for x in (-2.54, 36.195)
            for y in (-2.54, 34.29)
        ]
        self.assertEqual(holes, want)
        self.assertEqual(len([f for f in self.p if f.startswith("H")]), 8)
        self.assertEqual(pos(self.p["J2"]), (54.223, 81.0))
        self.assertEqual(abs(self.p["J2"].GetOrientationDegrees()), 180)
        pin = self.p["J2"].FindPadByNumber("18")
        self.assertEqual(pos(pin)[0], round(48 + 23.0505 - 16.8275 - 4.25, 6))
        self.assertEqual(pin.GetNetname(), "SYS_3V3")
        self.assertEqual(pos(self.p["J3"]), (80.5, 94))

    def test_keys(self):
        up, down, left, right, a, b, sel, start = [
            pos(self.p["SW" + str(i)]) for i in range(2, 10)
        ]
        self.assertEqual(up[0], down[0])
        self.assertEqual(left[1], right[1])
        self.assertGreater(right[0] - left[0], 18)
        self.assertGreater(down[1] - up[1], 18)
        self.assertTrue(a[0] > b[0] > right[0] and a[1] < b[1] and sel[0] < start[0])
        self.assertGreater(min(sel[1], start[1]), down[1])
        self.assertGreater(math.dist(a, b), 14)

    def test_ownership(self):
        with open("parts.csv") as s:
            parts = {p["ref"]: p for p in csv.DictReader(s)}
        self.assertEqual(len(parts), 62)
        self.assertEqual(
            {r for r, f in self.p.items() if not f.IsExcludedFromBOM()},
            {r for r, p in parts.items() if p["fit"] == "fit"},
        )
        for r, f in self.p.items():
            self.assertEqual(f.GetLayer(), k.F_Cu)
            self.assertEqual(f.IsExcludedFromPosFiles(), f.IsExcludedFromBOM())
            if r.startswith("H"):
                self.assertTrue(f.GetAttributes() & k.FP_BOARD_ONLY)
            else:
                self.assertEqual(f.GetFPIDAsString(), parts[r]["footprint"])
                self.assertEqual(f.GetValue(), parts[r]["value"])
                self.assertEqual(f.GetFieldText("MPN"), parts[r]["mpn"])
                self.assertEqual(f.GetFieldText("CandidateCode"), parts[r]["code"])

    def test_terminal_map(self):
        src = ET.parse("actual.xml")
        pins = {
            (e.get("ref"), e.get("pin")): n.get("name")
            for n in src.findall("./nets/net")
            for e in n.findall("node")
        }
        seen = Counter()
        for r, f in self.p.items():
            for a in f.Pads():
                if not a.GetNumber():
                    continue
                key = (r, a.GetNumber())
                name = pins[key]
                if key[0] == "U1" and key[1] in ("40", "41", "42", "43"):
                    self.assertTrue(
                        name.startswith("unconnected-") and name.count("/") == 1
                    )
                    name = name.replace("/", "{slash}")
                self.assertEqual(a.GetNetname(), name, key)
                seen[key] += 1
        self.assertEqual(set(seen), set(pins))
        self.assertEqual(len(pins), 237)
        multiple = {
            ("U2", "15"): 9,
            **{("J" + str(i), "MP"): 2 for i in range(1, 4)},
            **{("SW" + str(i), str(j)): 2 for i in range(2, 10) for j in (1, 2)},
        }
        self.assertEqual({p: q for p, q in seen.items() if q > 1}, multiple)

    def test_routed(self):
        self.assertEqual(self.b.GetCopperLayerCount(), 4)
        self.assertEqual(
            {
                (self.b.GetLayerName(z.GetLayer()), z.GetNetname())
                for z in self.b.Zones()
                if z.IsFilled()
            },
            {("In1.Cu", "GND"), ("In2.Cu", "SYS_3V3")},
        )
        tt = self.b.Tracks()
        names = {tt[i].GetNetname() for i in range(tt.size())}
        self.assertEqual(
            {n for n in names if n.startswith("unconnected-")},
            {self.p[j].FindPadByNumber("MP").GetNetname() for j in ("J1", "J3")},
        )
        names = {n for n in names if not n.startswith("unconnected-")}
        self.assertEqual(
            names,
            {
                p.GetNetname()
                for f in self.p.values()
                for p in f.Pads()
                if p.GetNetname() and not p.GetNetname().startswith("unconnected-")
            },
        )
        self.assertEqual(len(names), 43)


if __name__ == "__main__":
    unittest.main(verbosity=2)
