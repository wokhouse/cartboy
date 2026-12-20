"""Run with the KiCad 10 system Python against a disposable project."""

import json
import math
from pathlib import Path

import pcbnew as k
from contract import bare, compare, parts


def mm(v):
    return round(k.ToMM(v), 6)


def xy(p):
    return [round(mm(p.x) - 130, 6), round(mm(p.y) - 85, 6)]


def read():
    b = k.LoadBoard(str(Path("Minimum.kicad_pcb").resolve()))
    assert b.GetCopperLayerCount() == 4 and b.GetAreaCount() == 2
    assert mm(b.GetDesignSettings().GetBoardThickness()) == 1.6
    zones = [b.GetArea(i) for i in range(2)]
    assert {z.GetLayer() for z in zones} == {k.In1_Cu, k.In2_Cu}
    assert all(
        z.GetNetname() == "/0"
        and z.IsFilled()
        and z.GetIslandRemovalMode() == k.ISLAND_REMOVAL_MODE_ALWAYS
        and mm(z.GetLocalClearance()) == 0.2
        for z in zones
    )
    drawings = b.Drawings()
    corners = []
    for i in range(drawings.size()):
        if drawings[i].GetLayer() != k.Edge_Cuts:
            continue
        edge = k.Cast_to_PCB_SHAPE(drawings[i])
        assert edge.GetShape() in (k.SHAPE_T_SEGMENT, k.SHAPE_T_ARC)
        corners.extend([xy(edge.GetStart()), xy(edge.GetEnd())])
        if edge.GetShape() == k.SHAPE_T_ARC:
            assert abs(mm(edge.GetRadius()) - 1.6) < 0.001
    assert sorted(corners) == sorted(
        [
            [0, 1.6],
            [0, 42.4],
            [1.6, 0],
            [1.6, 44],
            [48.4, 0],
            [48.4, 44],
            [50, 1.6],
            [50, 42.4],
        ]
        * 2
    )
    pins, geometry = {}, {}
    for f in b.GetFootprints():
        ref = f.GetReference()
        assert f.GetLayer() == k.F_Cu and ref not in geometry
        assert bool(f.GetAttributes() & k.FP_EXCLUDE_FROM_POS_FILES) == (ref in bare)
        assert bool(f.GetAttributes() & k.FP_EXCLUDE_FROM_BOM) == (ref in bare)
        assert not f.IsDNP()
        tag = str(f.GetFPID().GetLibItemName())
        rec = {
            "at": xy(f.GetPosition()),
            "rotation": f.GetOrientationDegrees(),
            "value": f.GetValue(),
            "footprint": tag,
            "pads": [],
            "paste": [],
        }
        geometry[ref] = rec
        g = f.GraphicalItems()
        for i in range(g.size()):
            obj = k.Cast_to_PCB_SHAPE(g[i])
            if obj.GetShape() != k.SHAPE_T_RECT:
                continue
            if obj.GetLayer() in (k.F_CrtYd, k.F_Fab):
                key = "body" if obj.GetLayer() == k.F_Fab else "yard"
                a, t = xy(obj.GetStart()), xy(obj.GetEnd())
                rec[key] = [
                    min(a[0], t[0]),
                    min(a[1], t[1]),
                    max(a[0], t[0]),
                    max(a[1], t[1]),
                ]
        assert "yard" in rec and (ref in bare or "body" in rec), ref
        for pad in f.Pads():
            assert not pad.IsOnLayer(k.B_Paste)
            p = xy(pad.GetPosition())
            if pad.IsOnLayer(k.F_Paste):
                rec["paste"].append(p)
            if not pad.IsOnLayer(k.F_Cu) or pad.GetAttribute() == k.PAD_ATTRIB_NPTH:
                continue
            no = pad.GetNumber()
            if no:
                assert (ref, no) not in pins
                pins[ref, no] = pad.GetNetname()
            else:
                assert ref == "J2"
            rec["pads"].append(
                [no, p, list(map(mm, (pad.GetSize().x, pad.GetSize().y)))]
            )
        assert bool(rec["paste"]) == (ref in parts), ref
    compare(pins)
    assert len(geometry) == 89 and set(geometry) == parts.keys() | bare.keys()
    assert geometry["J1"]["at"] == [11.6, 40.85] and geometry["J1"]["rotation"] == 0
    assert [(i, xy, wh) for i, xy, wh in sorted(geometry["U9"]["pads"])] == [
        (
            str(i + 1),
            [
                round(geometry["U9"]["at"][0] + x, 5),
                round(geometry["U9"]["at"][1] + y, 5),
            ],
            [1.1, 0.6],
        )
        for i, (x, y) in enumerate(
            [(-1.3, -0.95), (-1.3, 0), (-1.3, 0.95), (1.3, 0.95), (1.3, -0.95)]
        )
    ]
    for ref, dx, dy, sizes in [
        ("U17", 2.90, 0.65, [1.5, 0.45]),
        ("U14", 1.3, 0.95, [1.1, 0.6]),
        ("U18", 1.3, 0.95, [1.1, 0.6]),
        ("R22", 2.645, 0, [2.11, 3.68]),
        ("R32", 2.645, 0, [2.11, 3.68]),
    ]:
        r = geometry[ref]
        a = math.radians(r["rotation"])
        count = len(r["pads"])
        for key, p, wh in r["pads"]:
            i = int(key) - 1
            x = -dx if i < count // 2 else dx
            y = dy * (min(i, count - 1 - i) - (count // 2 - 1) / 2)
            pred = [
                r["at"][0] + x * math.cos(a) + y * math.sin(a),
                r["at"][1] - x * math.sin(a) + y * math.cos(a),
            ]
            assert wh == sizes and math.dist(pred, p) < 1e-5, (ref, key)
    return geometry


if __name__ == "__main__":
    assert __debug__
    Path("geometry.json").write_text(json.dumps(read(), indent=2, sort_keys=True))
