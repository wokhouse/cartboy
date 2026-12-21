"""Extract the native placement, independent of the planned group origins."""

import collections
import json
from pathlib import Path

import pcbnew as k

from test_board import box, rows, xy


def mm(v):
    return [round(i - j, 6) for i, j in zip(k.ToMM(v), (100, 35))]


def ring(line):
    return [mm(line.CPoint(i)) for i in range(line.PointCount())]


def read_part(f):
    r = f.GetReference()
    g = f.GetParentGroup()
    assert g
    home = next(
        t for t in f.GetBoard().Groups() if t.GetName() == g.GetName()
    ).GetParentGroup()
    main = home.GetName() if home else g.GetName()
    sub = g.GetName() if home else ""
    assert main == f.GetFieldText("Block")
    cour = [round(k.ToMM(n) - q, 6) for n, q in zip(box(f), (100, 35, 100, 35))]
    face = "B" if f.IsFlipped() else "F"
    chip = [Path(md.m_Filename).name for md in f.Models()]
    tracks = []
    holes = []
    for p in f.Pads():
        pos = mm(p.GetPosition())
        num = p.GetNumber()
        drill = list(map(k.ToMM, (p.GetDrillSize().x, p.GetDrillSize().y)))
        if max(drill) > 0:
            hole = p.GetEffectiveHoleShape()
            holes.append(
                [mm(hole.GetStart()), mm(hole.GetEnd()), k.ToMM(hole.GetWidth())]
            )
        layers = "".join(n for n, q in [("F", k.F_Cu), ("B", k.B_Cu)] if p.IsOnLayer(q))
        if not layers or p.IsNPTHWithNoCopper():
            assert not num
            continue
        assert face in layers and (num or r in ("SW1", "J102"))
        s = k.SHAPE_POLY_SET()
        p.TransformShapeToPolygon(s, f.GetLayer(), 0, 500, k.ERROR_INSIDE)
        poly = [
            [ring(s.COutline(i)), *[ring(s.CHole(i, j)) for j in range(s.HoleCount(i))]]
            for i in range(s.OutlineCount())
        ]
        assert poly, (r, num)
        bb = p.GetBoundingBox()
        native_bounds = [
            round(k.ToMM(v) - datum, 6)
            for v, datum in zip(
                (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()),
                (100, 35, 100, 35),
            )
        ]
        tracks.append(
            {
                "pin": num,
                "net": p.GetNetname(),
                "faces": layers,
                "id": p.m_Uuid.AsString(),
                "pos": pos,
                "poly": poly,
                "native_bounds": native_bounds,
            }
        )
    return {
        "ref": r,
        "group": main,
        "subgroup": sub,
        "fit": "fit" if chip else "bare",
        "model": chip[0] if chip else "",
        "xy": xy(f),
        "face": face,
        "deg": f.GetOrientationDegrees(),
        "court": cour,
        "pads": tracks,
        "holes": holes,
    }


def extract():
    b = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
    parts = [read_part(f) for f in b.GetFootprints()]
    want = rows("groups.csv")
    assert collections.Counter(p["ref"] for p in parts) == collections.Counter(
        p["ref"] for p in want
    )
    nodes = {t["ref"]: t for t in parts}
    for p in want:
        n = nodes[p["ref"]]
        assert all(n[tag] == p[tag] for tag in ("group", "subgroup", "fit", "face"))
        assert n["xy"] == (float(p["x_mm"]), float(p["y_mm"]))
        assert (n["deg"] - float(p["deg"])) % 360 == 0
    drawings = b.Drawings()
    notes = []
    for i in range(drawings.size()):
        if drawings[i].Type() != k.PCB_SHAPE_T:
            continue
        s = k.Cast_to_PCB_SHAPE(drawings[i])
        notes.append(
            [s.GetLayerName(), s.GetShapeStr(), mm(s.GetStart()), mm(s.GetEnd())]
        )
    assert len(b.Groups()) == 26
    Path("readback.json").write_text(
        json.dumps({"sites": nodes, "guides": notes}, sort_keys=True)
    )


if __name__ == "__main__":
    extract()
