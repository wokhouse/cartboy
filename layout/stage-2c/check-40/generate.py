"""Local FastMCP revision tool; index edits refer only to the pinned 39R native route inventory."""

import asyncio
import hashlib
import itertools
import json
import os
import shutil
import sys
import uuid
from pathlib import Path

import pcbnew as k
from kicad_mcp.server import mcp

if not hasattr(k.SwigPyIterator, "next"):
    k.SwigPyIterator.next = k.SwigPyIterator.__next__


def xy(p):
    return [round(p.x / 1e6 - 100, 6), round(p.y / 1e6 - 35, 6)]


def pos(x, y):
    return k.VECTOR2I(round((x + 100) * 1e6), round((y + 35) * 1e6))


def key(t, tag):
    t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, "cartboy:40:" + tag))))


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


@mcp.tool()
def cleanup() -> dict:
    inp, out = (Path(z).resolve() for z in sys.argv[1:])
    assert (
        __debug__
        and not out.exists()
        and out.is_relative_to(Path(os.environ["TMPDIR"]).resolve())
    )
    path = "Pocket.kicad_pcb"
    assert (
        digest(inp / path)
        == "4f5dac546e250dc67fc2d3afee9d84f69d1c7e15239bffdedbbe11102180f28d"
    )
    shutil.copytree(inp, out)
    b = k.LoadBoard(str(out / path))
    b.GetTitleBlock().SetRevision("2c.40")
    layers = dict(
        zip("FXIJYB", [k.F_Cu, k.In1_Cu, k.In2_Cu, k.In3_Cu, k.In4_Cu, k.B_Cu])
    )
    names = {v: a for a, v in layers.items()}
    inventory = []
    nets = {}
    for t in b.GetTracks():
        n = t.GetNetname().split("/")[-1]
        nets[n] = t.GetNet()
        if t.Type() == k.PCB_VIA_T:
            row = [n, "V", t.GetWidth(k.F_Cu) / 1e6, [xy(t.GetPosition())]]
        else:
            assert t.Type() == k.PCB_TRACE_T
            row = [
                n,
                names[t.GetLayer()],
                t.GetWidth() / 1e6,
                sorted([xy(t.GetStart()), xy(t.GetEnd())]),
            ]
        inventory.append((row, t))
    inventory.sort(key=lambda a: a[0])
    rows, items = zip(*inventory)
    assert (
        hashlib.sha256(json.dumps(rows).encode()).hexdigest()
        == "d583de39f47a27664bc07916dbec2b19b9dfe9fe03b1e217946082a33ad33466"
    )
    removed = set()
    created = []

    def cut(*ids):
        for i in ids:
            assert i not in removed
            b.Delete(items[i])
            removed.add(i)

    def line(n, l, width, *pts):
        for a, z in itertools.pairwise(pts):
            assert a != z
            t = k.PCB_TRACK(b)
            t.SetNet(nets[n])
            t.SetLayer(layers[l])
            t.SetWidth(k.FromMM(width))
            t.SetStart(pos(*a))
            t.SetEnd(pos(*z))
            key(t, str((n, l, width, a, z)))
            b.Add(t)
            created.append((n, l, width, a, z))

    def replace(i, *pts):
        cut(i)
        line(*rows[i][:3], *pts)

    # Single shared trunk at the clock via; the three receivers stay connected.
    cut(698, 699, 700)
    line("BUS_SCK", "J", 0.16, (9.4, 7.9), (9.4, 7.25), (9.9, 6.75))
    # Merge returning branches at the first intersection, not after doubling back.
    cut(4412)
    replace(4411, (12.15, 26), (13.10, 25.05))
    cut(2756, 2759, 2760, 2761, 2762, 2763, 2764)
    replace(2754, (16.65, 10.55), (17.3, 9.9))
    cut(613, 614)
    replace(617, (19.95, 20.2), (24.1, 20.2))
    # Join STAT2 on one through barrel; no second fork under U103.
    cut(3813, 3799, 3800)
    replace(3777, (23.5, 32.55), (23.55, 32.55), (25.8, 30.3))
    # ARM fan-in, GATE junction, PULSE and comparator branch.
    cut(114, 115, 116, 117)
    line("ARM", "F", 0.11, (19.8, 35.25), (20.75, 34.25))
    replace(121, (19.8, 35.25), (20.25, 34.8))
    replace(122, (20.25, 34.8), (21.2, 34.8), (21.35, 34.65), (24.8, 34.65))
    # Land directly at the second GATE barrel. A detour below it cuts the FB reference.
    replace(1541, (25.15, 41.4), (26.10, 41.4), (26.25, 41.25), (26.4, 41.25))
    replace(1542, (26.4, 41.25), (26.4, 41.65), (30.1, 45.35))
    cut(3323)
    replace(3330, (23.15, 26.85), (23.9, 27.60), (23.9, 28.05))
    replace(3331, (23.9, 28.05), (25.05, 28.05))
    replace(489, (6.35, 11.4), (6.35, 10.95))
    # Keep both guard and charger returns. Give their tight pairs a continuous waist.
    line("GND", "J", 0.45, (19.12, 39.395), (19.585, 39.395))
    line("GND", "J", 0.45, (11.9, 32.2), (12.45, 32.25))
    for l in "BXIY":
        line("PACK", l, 0.45, (14.3, 32.8), (14.9, 32.8))
    cut(2935, 2936)
    line("PACK", "F", 0.24, (14.3, 31.49), (14.3, 32))
    # U1 escapes. Preserve separate solder openings and both high-current paths.
    cut(4139, 4140, 4113, 4149)
    replace(4125, (16.65, 17.49), (16.85, 17.69))
    replace(4112, (17.05, 17.49), (16.85, 17.69))
    line("SYS_3V3", "F", 0.24, (16.85, 17.69), (16.65, 17.89), (16.65, 18.955))
    line("SYS_3V3", "F", 0.36, (16.85, 17.69), (17.09, 17.69), (17.45, 18.05))
    replace(4116, (19.38, 18.87), (20.12, 18.87))
    cut(1094, 1095, 1097, 1098)
    replace(1096, (16.19, 8.385), (16.19, 9.09), (16.19, 9.29))
    line("CORE_1V1", "F", 0.20, (16.19, 9.29), (16.65, 9.75))
    cut(1108)
    replace(1093, (15.5, 8.6), (15.7, 8.6), (16.19, 9.09))
    # Remove only contained runs. Retain the wider part of stepped overlaps.
    cut(326, 717, 1712, 1776, 2096, 3950, 4098)
    replace(1102, (15.45, 17.8), (15.45, 18.18))
    replace(4002, (29.75, 36.35), (30, 36.6))
    replace(4220, (25.2, 17), (25.45, 17))
    replace(2091, (11.95, 55.9), (19.6, 55.9))
    cut(363, 595, 618, 1768, 2863, 3643)
    # Land the surviving strokes at via centers rather than leaving off-center ends.
    replace(360, (24.55, 17.2), (25.2, 17.8))
    replace(594, (20.5, 17.6), (21, 18.05))
    replace(616, (20.4, 18.6), (21, 18.05))
    replace(1769, (14.4, 20.8), (14.915, 21.28))
    replace(2862, (6.45, 17.2), (7.15, 16.55))
    replace(3641, (9.95, 7.55), (10.15, 7.3))

    # C113 on the incoming SYS barrel opposite U106. Return at the end of PGND.
    cap = b.FindFootprintByReference("C113")
    cap.Flip(cap.GetPosition(), k.FLIP_DIRECTION_TOP_BOTTOM)
    cap.SetPosition(pos(7.065, 6.105))
    assert not cap.IsFlipped() and cap.GetOrientationDegrees() == 0
    cut(1613, 3858, 3859, 3860)
    line("SYS", "F", 0.44, (5.9, 7.25), (6.115, 7.035), (6.115, 6.105))
    line("GND", "F", 0.44, (8.015, 6.105), (8.015, 7.345), (7.47, 7.89), (7.47, 8.1))
    # The key and indicator escapes go above the two pads, not between them.
    for i, x, y in [(323, 5.68, 4.42), (1995, 6.14, 3.82)]:
        v = items[i]
        v.SetPosition(pos(x, y))
        v.SetWidth(k.FromMM(0.45))
        v.SetDrill(k.FromMM(0.15))
    replace(306, (5.68, 4.42), (5.68, 5.0), (5.35, 5.33), (5.35, 18.65))
    replace(1970, (6.14, 3.82), (7.1, 4.78), (7.1, 5.65))
    replace(1966, (6.14, 3.82), (7.01, 2.95), (7.1, 2.95))
    replace(300, (5.68, 4.42), (6.23, 4.42), (7.2, 3.45))
    cut(3395, 3396, 3397)
    line(
        "RED_A",
        "F",
        0.16,
        (3.5, 6.5),
        (3.66, 6.5),
        (5.285, 4.875),
        (8.375, 4.875),
        (9.65, 3.6),
    )
    cut(2443, 2444, 2445, 2446, 2447)
    line(
        "KEY_SELECT",
        "F",
        0.16,
        (3.45, 7.55),
        (3.45, 7.27),
        (5.565, 5.155),
        (8.55, 5.155),
        (9.295, 5.9),
        (12, 5.9),
    )
    # Paste-free mask-defined fixture contact. Do not rely on an untented via.
    window = k.PCB_SHAPE(b, k.SHAPE_T_CIRCLE)
    window.SetLayer(k.F_Mask)
    window.SetCenter(pos(1.86, 37.65))
    window.SetEnd(pos(2.41, 37.65))
    window.SetFilled(True)
    window.SetWidth(0)
    key(window, "UPDI:ground")
    b.Add(window)

    def legend(label):
        (t,) = [
            q
            for q in b.GetDrawings()
            if q.Type() == k.PCB_TEXT_T and q.GetText() == label
        ]
        return t

    stamp = legend("39R")
    stamp.SetText("40R")
    stamp.SetPosition(pos(25.2, 1.015))
    legend("UPDI").SetPosition(pos(1.0, 39.35))
    g = k.PCB_TEXT(legend("UPDI"))
    g.SetText("G")
    g.SetPosition(pos(0.80, 37.61))
    key(g, "ground cue")
    b.Add(g)
    legend("UPDI").SetTextAngle(k.EDA_ANGLE(90, k.DEGREES_T))
    tag = legend("C113")
    tag.SetLayer(k.F_SilkS)
    tag.SetMirrored(False)
    tag.SetPosition(pos(9.97, 5.65))
    assert k.SaveBoard(str(out / path), b, True)
    info = {"removed": [rows[i] for i in sorted(removed)], "created": created}
    (out.parent / "edits.json").write_text(json.dumps(info, indent=1) + "\n")
    return {"removed": len(removed), "created": len(created)}


if __name__ == "__main__":
    result = asyncio.run(mcp.call_tool("cleanup", {}))
    print(result.structured_content)
    assert result.structured_content
