"""Check the new perimeter, the unchanged slot and the nearest fitted envelopes."""

import math
import re
from pathlib import Path

import pcbnew as k


def edge(b):
    drawings = b.Drawings()
    return [
        k.Cast_to_PCB_SHAPE(drawings[i])
        for i in range(drawings.size())
        if drawings[i].GetLayer() == k.Edge_Cuts
    ]


def slot(items):
    return sorted(
        (
            s.m_Uuid.AsString(),
            tuple(s.GetStart()),
            tuple(s.GetEnd()),
            tuple(s.GetArcMid()) if s.GetShape() == k.SHAPE_T_ARC else None,
            s.GetWidth(),
        )
        for s in items
        if 108_000_000 < s.GetStart().x < 129_000_000
    )


def profile():
    old = k.LoadBoard(str(Path("../base/Pocket.kicad_pcb").resolve()))
    b = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
    items = edge(b)
    assert len(items) == 5 and len(slot(items)) == 4 and slot(items) == slot(edge(old))
    (border,) = (s for s in items if s.GetShape() == k.SHAPE_T_RECT)
    assert tuple(border.GetStart()) == (100000000, 35000000)
    assert tuple(border.GetEnd()) == (134500000, 91733333)
    assert border.GetCornerRadius() == 1200000 and border.GetWidth() == 50000
    assert b.GetDesignSettings().m_CopperEdgeClearance == 500000
    # On this profile the corner cuts are wholly within four 1.2 mm squares.
    # Include even the pen width of each fab graphic, on either face.
    fitted = 0
    for fp in b.GetFootprints():
        if not fp.Models():
            continue
        fitted += 1
        graphics = fp.GraphicalItems()
        boxes = [
            graphics[i].GetBoundingBox()
            for i in range(graphics.size())
            if graphics[i].Type() == k.PCB_SHAPE_T
            and graphics[i].GetLayer() in (k.F_Fab, k.B_Fab)
        ]
        dx = min(min(z.GetLeft() - 100000000, 134500000 - z.GetRight()) for z in boxes)
        dy = min(min(z.GetTop() - 35000000, 91733333 - z.GetBottom()) for z in boxes)
        assert max(dx, dy) >= 1200000, fp.GetReference()
    assert fitted == 118

    # Check the plotted profile. KiCad 10 snaps I/J centres to 100 nm;
    # require *exact* endpoint closure and bound centre rounding separately.
    def paths(root):
        g = (root / "films/Pocket-Edge_Cuts.gm1").read_text()
        assert "%FSLAX46Y46*%" in g and "%MOMM*%" in g
        return g.split("D10*\n", 1)[1].split("X108550000Y-71850000D02*", 1)

    outer, inside = paths(Path("."))
    # On 08 the final two straight board edges followed the slot. On 09 the
    # exterior is one object and is plotted completely before the slot.
    stop = "X108550000Y-73650000D01*\n"
    assert inside == paths(Path("../base"))[1].split(stop, 1)[0] + stop + "M02*\n"
    ends = [
        (100000000, -36200000),
        (101200000, -35000000),
        (133300000, -35000000),
        (134500000, -36200000),
        (134500000, -90533333),
        (133300000, -91733333),
        (101200000, -91733333),
        (100000000, -90533333),
        (100000000, -36200000),
    ]
    points = []
    centers = []
    for x, y, i, j, op in re.findall(
        r"X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([12])\*", outer
    ):
        assert op == ("1" if points else "2")
        if i:
            centers.append((points[-1][0] + int(i), points[-1][1] + int(j)))
        if not points or points[-1] != (int(x), int(y)):
            points.append((int(x), int(y)))
    assert points == ends and outer.count("G02*") == len(centers) == 4
    want = [
        (101200000, -36200000),
        (133300000, -36200000),
        (133300000, -90533333),
        (101200000, -90533333),
    ]
    assert max(map(math.dist, centers, want)) <= 50
    print(
        "R1.20: four plotted arcs, exact closure, identical slot, 118 fitted envelopes outside corner cuts"
    )


if __name__ == "__main__":
    profile()
