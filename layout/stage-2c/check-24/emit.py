import collections
import itertools
import json
import shutil
import sys
import uuid
from pathlib import Path

import pcbnew as k

if not hasattr(k.SwigPyIterator, "next"):
    k.SwigPyIterator.next = k.SwigPyIterator.__next__


def pt(q):
    return [round(q.x * 1e-6 - 100, 6), round(q.y * 1e-6 - 35, 6)]


def vec(q):
    return k.VECTOR2I(round((q[0] + 100) * 1e6), round((q[1] + 35) * 1e6))


def box(o):
    a = o.GetBoundingBox()
    return pt(a.GetOrigin()) + pt(a.GetEnd())


def uid(t, key):
    t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, "pocket-2c24:" + key))))


def read(b):
    pads = []
    relief = []
    names = {}
    for f in b.GetFootprints():
        r = f.GetReference()
        for p in f.Pads():
            if not p.IsOnLayer(k.F_Cu) and not p.IsOnLayer(k.B_Cu):
                continue
            n = p.GetNetname()
            short = n.split("/")[-1]
            assert names.setdefault(short, n) == n
            a = box(p)
            h = p.GetDrillSize()
            side = "*" if h.x else "F" if p.IsOnLayer(k.F_Cu) else "B"
            rad = {
                0: (a[2] - a[0]) / 2,
                4: p.GetRoundRectCornerRadius() / 1e6,
                2: min(a[2] - a[0], a[3] - a[1]) / 2,
            }.get(p.GetShape(), 0)
            ex = (
                max(
                    0,
                    p.GetSolderMaskExpansion(k.F_Mask),
                    p.GetSolderMaskExpansion(k.B_Mask),
                    *p.GetSolderPasteMargin(k.F_Paste),
                    *p.GetSolderPasteMargin(k.B_Paste),
                )
                / 1e6
            )
            pads.append(
                [
                    r + "." + p.GetNumber(),
                    short,
                    side,
                    a,
                    round(rad, 6),
                    ex,
                    h.x / 1e6,
                    pt(p.GetPosition()),
                ]
            )
    for z in b.Zones():
        if z.GetZoneName() == "L1 LX relief F.Cu":
            loop = z.Outline().Outline(0)
            relief = [pt(loop.CPoint(i)) for i in range(loop.PointCount())]
    return {"pads": sorted(pads), "lx": relief, "names": names}


if __name__ == "__main__":
    src = Path(sys.argv[1]).resolve()
    path = src / "Pocket.kicad_pcb"
    b = k.LoadBoard(str(path))
    assert b.GetTitleBlock().GetRevision() == "2c.23"
    poses = json.loads((Path(__file__).parent / "moves.json").read_text())
    for ref, (side, x, y, rot) in poses.items():
        f = b.FindFootprintByReference(ref)
        assert not f.IsLocked() and f.IsFlipped() == (side == "B")
        o = (
            next(g for g in b.Groups() if g.GetName() == f.GetParentGroup().GetName())
            if f.GetParentGroup()
            else f
        )
        if rot != f.GetOrientationDegrees():
            o.Rotate(
                f.GetPosition(),
                k.EDA_ANGLE(rot - f.GetOrientationDegrees(), k.DEGREES_T),
            )
        o.Move(vec([x, y]) - f.GetPosition())
        assert pt(f.GetPosition()) == [x, y]
    data = read(b)
    if sys.argv[2] == "info":
        Path("pads.json").write_text(json.dumps(data))
        sys.exit()
    dest = Path(sys.argv[2])
    shutil.copytree(src, dest)
    assert not len(b.GetTracks()) and len(b.Zones()) == 14
    routes = json.loads(Path(sys.argv[3]).read_text())
    layers = {"F": k.F_Cu, "B": k.B_Cu, "I": k.In2_Cu, "J": k.In3_Cu}

    def net(n):
        return b.FindNet(data["names"][n])

    ctr = collections.Counter()
    seen = set()
    for idx, (n, s, w, pts) in enumerate(routes):
        if s == "V":
            (a,) = pts
            obj = k.PCB_VIA(b)
            obj.SetViaType(k.VIATYPE_THROUGH)
            obj.SetPosition(vec(a))
            obj.SetLayerPair(k.F_Cu, k.B_Cu)
            obj.SetWidth(600000)
            obj.SetDrill(300000)
            obj.SetNet(net(n))
            uid(obj, "V" + str(idx))
            b.Add(obj)
            ctr[s] += 1
            continue
        for i, (a, c) in enumerate(itertools.pairwise(pts)):
            key = (n, s, w, *sorted((tuple(a), tuple(c))))
            if a == c or key in seen:
                continue
            seen.add(key)
            obj = k.PCB_TRACK(b)
            obj.SetStart(vec(a))
            obj.SetEnd(vec(c))
            obj.SetWidth(round(w * 1e6))
            obj.SetLayer(layers[s])
            obj.SetNet(net(n))
            uid(obj, f"T{idx}/{i}")
            b.Add(obj)
            ctr[s] += 1
    for l in (k.F_Cu, k.In1_Cu, k.In2_Cu, k.In3_Cu, k.In4_Cu, k.B_Cu):
        z = k.ZONE(b)
        z.SetLayer(l)
        z.SetNet(net("SYS_3V3" if l == k.In3_Cu else "GND"))
        z.SetLocalClearance(165000)
        z.SetMinThickness(160000)
        z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
        z.Outline().NewOutline()
        for a in [(0, 0), (34.5, 0), (34.5, 56.5), (0, 56.5)]:
            z.Outline().Append(vec(a))
        uid(z, "Z" + str(l))
        b.Add(z)
    b.GetTitleBlock().SetRevision("2c.24")
    b.GetTitleBlock().SetTitle(
        "Pocket / six-layer routing study / DO NOT BUILD OR POWER"
    )
    for o in b.GetDrawings():
        if o.GetClass() == "PCB_TEXT" and o.GetText() == "POCKET  23P":
            o.SetText("POCKET  24R")
        if o.GetClass() == "PCB_TEXT" and "2c.23 " in o.GetText():
            o.SetText(o.GetText().replace("2c.23 ", "2c.24 "))
    k.SaveBoard(str(dest / path.name), b, True)
    print(dict(ctr))
