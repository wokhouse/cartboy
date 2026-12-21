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
    shape = f.GetCourtyard(k.B_CrtYd if f.IsFlipped() else k.F_CrtYd)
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
            self.assertIn(f.GetLayer(), (k.F_Cu, k.B_Cu))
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
        self.assertEqual(len(pairs), 557)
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
            if self.fp[r].GetLayer() == self.fp[s].GetLayer()
            and not clear(boxes[r], boxes[s])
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
        self.assertEqual(len(edge), 8)
        inner = [t for t in edge if 133.0 > k.ToMM(t.GetStart().x) > 100.0]
        self.assertEqual(len(inner), 4)
        arcs = [t for t in inner if t.GetShapeStr() == "Arc"]
        self.assertEqual(len(arcs), 2)
        self.assertEqual(
            sorted(tuple(k.ToMM(a.GetArcMid())) for a in arcs),
            [(107.65, 72.75), (129.1, 72.75)],
        )
        self.assertEqual(
            Counter(
                tuple(k.ToMM(p)) for a in inner for p in (a.GetStart(), a.GetEnd())
            ),
            Counter({(x, y): 2 for x in (108.55, 128.2) for y in (71.85, 73.65)}),
        )
        self.assertTrue(all(abs(a.GetArcAngle().AsDegrees()) == 180 for a in arcs))
        edge = [t for t in edge if t not in inner]
        self.assertEqual(
            Counter(tuple(k.ToMM(t)) for s in edge for t in [s.GetStart(), s.GetEnd()]),
            Counter({(x, y): 2 for x in [100, 134.5] for y in [35, 91.733333]}),
        )

    def test_side(self):
        for r in ("SW8", "SW9"):
            f = self.fp[r]
            self.assertEqual(f.GetFieldText("MPN"), "B3U-3000P")
            self.assertEqual(f.GetLayer(), k.F_Cu)
            self.assertEqual(f.GetOrientationDegrees() % 360, 90)
            self.assertAlmostEqual(xy(f)[0], 1.65)
        self.assertGreaterEqual(xy(self.fp["SW9"])[1] - xy(self.fp["SW8"])[1], 8)

    def test_recess(self):
        for r in ("SW10", "SW11"):
            f = self.fp[r]
            self.assertTrue(f.IsFlipped())
            self.assertEqual(f.GetFieldText("MPN"), "B3U-1000P")
            self.assertTrue(28.5 < xy(f)[0] < 33)
        self.assertGreaterEqual(math.dist(xy(self.fp["SW10"]), xy(self.fp["SW11"])), 6)

    def test_front(self):
        front = [self.fp["SW" + str(i)] for i in range(2, 8)]
        self.assertTrue(
            all(
                not f.IsFlipped() and f.GetFieldText("MPN") == "B3U-1000P"
                for f in front
            )
        )
        u, d, l, r, a, b = map(xy, front)
        self.assertTrue(u[0] == d[0] and l[1] == r[1])
        self.assertEqual(
            {round(x, 4) for x in (r[0] - u[0], u[0] - l[0], l[1] - u[1], d[1] - l[1])},
            {4.65},
        )
        self.assertTrue(
            38 < u[1] < l[1] < d[1] < 55 and r[0] < b[0] < a[0] and a[1] < b[1]
        )

    def test_omron(self):
        for i in range(2, 12):
            f = self.fp[f"SW{i}"]
            pins = list(f.Pads())
            self.assertEqual(len(pins), 2)
            for p in pins:
                self.assertEqual(k.ToMM(p.GetSize()), (0.8, 1.7))
                self.assertEqual(k.ToMM(p.GetDrillSize()), (0, 0))
                v = p.GetPosition() - f.GetPosition()
                a = math.radians(f.GetOrientationDegrees())
                z = 1.7 if p.GetNumber() == "1" else -1.7
                self.assertAlmostEqual(k.ToMM(v.x), z * math.cos(a))
                self.assertAlmostEqual(k.ToMM(v.y), -z * math.sin(a))

    def test_fold(self):
        j = self.fp["J2"]
        self.assertTrue(j.IsFlipped())
        self.assertAlmostEqual(xy(j)[0], 17.25)
        self.assertEqual(j.GetOrientationDegrees() % 360, 180)
        for i in range(1, 31):
            p = j.FindPadByNumber(str(i))
            self.assertEqual(xy(p), (24.5 - (i - 1) * 0.5, round(xy(j)[1] - 1.85, 6)))
        for i in range(1, 31):
            pad = j.FindPadByNumber(str(i))
            self.assertTrue(pad.GetLayerSet().Contains(k.B_Paste))
            self.assertEqual(tuple(k.ToMM(pad.GetSize())), (0.30, 1.30))
            self.assertEqual(tuple(k.ToMM(pad.GetSolderPasteMargin(k.B_Paste))), (0, 0))
        pts = [xy(f) for r, f in self.fp.items() if r.startswith("TP")]
        self.assertEqual(len(pts), 15)
        self.assertGreaterEqual(
            min(math.dist(a, b) for a, b in itertools.combinations(pts, 2)), 2.5
        )

    def test_exact_change(self):
        def circuit(path):
            return Counter(
                (
                    node.get("ref"),
                    node.get("pin"),
                    net.get("name"),
                    node.get("pintype"),
                    node.get("pinfunction"),
                )
                for net in ET.parse(path).findall("nets/net")
                for node in net.findall("node")
            )

        self.assertEqual(
            circuit(os.environ["NET_XML"]), circuit("../pocket-02/map.xml")
        )
        old = {p["ref"]: p for p in rows("../pocket-02/parts.csv")}
        keys = {f"SW{i}" for i in range(2, 12)}
        self.assertEqual({p["ref"] for p in self.parts if p != old[p["ref"]]}, keys)
        self.assertEqual(
            Path("pins.csv").read_bytes(), Path("../pocket-02/pins.csv").read_bytes()
        )
        import json

        orders = {
            t["componentModelEn"]: t
            for t in json.loads(Path("switches.json").read_text())
        }
        for r in keys:
            f = self.fp[r]
            m = orders[f.GetFieldText("MPN")]
            self.assertEqual(m["componentCode"], f.GetFieldText("CandidateCode"))
            self.assertEqual(m["assemblyProcess"], "SMT")
        self.assertEqual(
            Counter(
                ("B" if f.IsFlipped() else "F", not f.IsExcludedFromBOM())
                for f in self.all
            ),
            Counter(
                {("F", True): 66, ("B", True): 52, ("F", False): 8, ("B", False): 9}
            ),
        )

    def test_chords(self):
        # Only electrical closures. R3 is a resistor, not a short to BOOT_CS_N.
        def net(r, i):
            return self.fp[r].FindPadByNumber(str(i)).GetNetname()

        keynames = [
            "KEY_" + i
            for i in ["UP", "DOWN", "LEFT", "RIGHT", "A", "B", "SELECT", "START"]
        ] + ["BOOT_N", "RUN_N"]
        self.assertEqual(
            [net("U1", i) for i in (4, 5, 7, 8, 9, 10, 14, 15, 26)],
            keynames[:8] + ["RUN_N"],
        )
        self.assertEqual([net("R3", i) for i in (1, 2)], ["/BOOT_CS_N", "BOOT_N"])
        self.assertEqual([net("R4", i) for i in (1, 2)], ["SYS_3V3", "RUN_N"])
        for i in range(8):
            base = "RN1" if i < 4 else "RN2"
            self.assertEqual(
                [net(base, n) for n in (i % 4 + 1, 8 - i % 4)], ["SYS_3V3", keynames[i]]
            )
        links = [(net(f"SW{i}", 1), net(f"SW{i}", 2)) for i in range(2, 12)]
        self.assertEqual(links, [(v, "GND") for v in keynames])
        for pressed in itertools.product((False, True), repeat=len(links)):
            closure = {"GND"}
            for on, (u, v) in zip(pressed, links):
                if on and (u in closure or v in closure):
                    closure.update([u, v])
            self.assertEqual(
                closure, {"GND"} | set(itertools.compress(keynames, pressed))
            )

    def test_edge_datum(self):
        for r, pose, angle, back in [
            ("SW1", (32.05, 36.85), 90, False),
            ("J4", (3.15, 31.45), 90, True),
            ("J5", (27.05, 24.7), 270, False),
        ]:
            f = self.fp[r]
            self.assertEqual(
                (xy(f), f.GetOrientationDegrees() % 360, f.IsFlipped()),
                (pose, angle, back),
            )
        self.assertEqual(xy(self.fp["J4"].FindPadByNumber("1")), (6.89, 34.65))
        self.assertEqual(xy(self.fp["J5"].FindPadByNumber("1")), (32.5, 21.595))
        self.assertEqual(k.ToMM(self.b.GetDesignSettings().GetBoardThickness()), 1.6)

    def test_shoulder(self):
        # Require the separate speaker and the whole rectangular rear reservation, not just a cell symbol.
        dr = self.b.Drawings()
        rects = []
        for i in range(dr.size()):
            if dr[i].Type() != k.PCB_SHAPE_T:
                continue
            t = k.Cast_to_PCB_SHAPE(dr[i])
            if t.GetShapeStr() == "Rect":
                rects.append(
                    (
                        t.GetLayer(),
                        tuple(k.ToMM(t.GetStart())),
                        tuple(k.ToMM(t.GetEnd())),
                    )
                )
        self.assertIn((k.User_3, (100.6, 36.2), (126.6, 69.2)), rects)
        self.assertIn((k.User_3, (122.5, 73.0), (133.5, 88.0)), rects)
        self.assertEqual(xy(self.fp["J2"]), (17.25, 17.55))
        self.assertGreaterEqual(xy(self.fp["SW1"])[1] - 4.5 - 31.7, 0.6)

    def test_clearances(self):
        import json

        path = Path("measures.json")
        self.assertTrue(path.exists(), "missing measured access checks")
        m = json.loads(path.read_text())
        self.assertEqual((m["land_count"], m["numbered"], m["opens"]), (563, 557, 421))
        self.assertGreater(m["gap_box"][0], 0)
        self.assertGreater(m["gap_body_land"][0], 0)
        self.assertGreaterEqual(m["gap_edge"][0], 0.5)
        self.assertGreater(m["diagonal_bound"], 0.4)
        for key in [
            "cross vs keys",
            "cross vs panel",
            "action vs parts",
            "pinholes vs tray",
            "menu vs plug",
            "sd vs game",
            "flex entry",
            "air",
            "vent",
            "light",
            "pack vs speaker",
            "load leads",
        ]:
            self.assertGreater(m["access"][key][0], 0, key)
        self.assertLess(m["contact_margin"], 0)
        self.assertGreater(m["tail_range"][0], 36.85)
        self.assertLess(m["tail_range"][1], 38.65)
        self.assertAlmostEqual(m["panel_side"], 1.49)
        self.assertGreater(m["panel_reserve"][0], 0)
        self.assertGreater(m["rear_pack_reserve"][0], 0)
        self.assertEqual(len(rows("pairs.csv")), 60)
        self.assertEqual(len(rows("access.csv")), 11)


if __name__ == "__main__":
    unittest.main()
