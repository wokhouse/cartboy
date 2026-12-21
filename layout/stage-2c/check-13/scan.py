"""Read native placement, holes and terminal landmarks from an unmodified board."""

import json
from pathlib import Path

import pcbnew as k

if not hasattr(k.SwigPyIterator, "next"):
    k.SwigPyIterator.next = k.SwigPyIterator.__next__


def mm(n):
    return round(k.ToMM(n), 6)


def xy(a):
    return [round(mm(a.x) - 100, 6), round(mm(a.y) - 35, 6)]


def scan():
    b = k.LoadBoard(str(Path("Pocket.kicad_pcb").absolute()))
    assert len(b.Groups()) == 26 and not b.GroupsSanityCheck(False)
    f = {}
    vias = []
    silk = []
    for p in b.GetFootprints():
        ref = p.GetReference()
        assert ref not in f
        pads = []
        for a in p.Pads():
            dx, dy = a.GetSize()
            hx, hy = a.GetDrillSize()
            deg = a.GetOrientationDegrees()
            assert deg % 90 == 0
            if deg % 180:
                dx, dy = dy, dx
                hx, hy = hy, hx
            pads.append(
                [
                    a.GetNumber(),
                    a.GetNetname(),
                    *xy(a.GetPosition()),
                    mm(dx),
                    mm(dy),
                    mm(hx),
                    mm(hy),
                    k.PAD.ShowPadShape(a.GetShape()),
                    a.GetLayerSet().Contains(k.F_Paste),
                    a.GetLayerSet().Contains(k.B_Paste),
                ]
            )
        f[ref] = {
            "model": next((Path(t.m_Filename).name for t in p.Models()), ""),
            "value": p.GetValue(),
            "mpn": "" if ref.startswith(("H", "P", "TP")) else p.GetFieldText("MPN"),
            "code": ""
            if ref.startswith(("H", "P", "TP"))
            else p.GetFieldText("CandidateCode"),
            "face": "B" if p.IsFlipped() else "F",
            "xy": xy(p.GetPosition()),
            "rot": p.GetOrientationDegrees(),
            "id": p.GetFPIDAsString(),
            "pads": sorted(pads),
        }
        items = p.GraphicalItems()
        for i in range(len(items)):
            q = items[i]
            if q.GetLayer() in (k.F_SilkS, k.B_SilkS):
                silk.append([ref, q.GetClass(), mm(k.Cast_to_PCB_SHAPE(q).GetWidth())])
    for t in b.GetTracks():
        if type(t) == k.PCB_VIA:
            vias.append([*xy(t.GetPosition()), mm(t.GetDrillValue())])
    ink = []
    for t in b.GetDrawings():
        if t.GetLayer() not in (k.F_SilkS, k.B_SilkS):
            continue
        if type(t) == k.PCB_SHAPE:
            assert mm(t.GetWidth()) == 0.48
            continue
        assert type(t) == k.PCB_TEXT
        ink.append(
            [
                "F" if t.GetLayer() == k.F_SilkS else "B",
                t.GetText(),
                *xy(t.GetPosition()),
                t.GetTextAngleDegrees(),
                mm(t.GetTextWidth()),
                mm(t.GetTextHeight()),
                mm(t.GetTextThickness()),
                t.IsMirrored(),
            ]
        )
    assert len(f) == 139 and vias
    return {
        "parts": f,
        "vias": sorted(vias),
        "stock": sorted(silk),
        "legend": sorted(ink),
    }


if __name__ == "__main__":
    Path("scan.json").write_text(json.dumps(scan(), sort_keys=True, indent=1))
