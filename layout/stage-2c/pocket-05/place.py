"""Rebuild a scratch-only, unplugged model with a trial internal obround."""

import asyncio
import csv
import json
import uuid
from pathlib import Path

import pcbnew as k
from kicad_mcp.server import mcp

from poses import GUIDES, SLOT, targets


def pt(x, y):
    return k.VECTOR2I(round((x + 100) * 1e6), round((y + 35) * 1e6))


def extra(board):
    x, y, u, v = SLOT
    rad = (v - y) / 2
    cy = y + rad
    left = x + rad
    right = u - rad

    def new(name, layer, kind, a, b, mid=None):
        s = k.PCB_SHAPE(board)
        s.SetLayer(layer)
        s.SetShape(kind)
        s.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, "pocket-2c05/" + name))))
        s.SetWidth(50000 if layer == k.Edge_Cuts else 80000)
        if mid:
            s.SetArcGeometry(pt(*a), pt(*mid), pt(*b))
        else:
            s.SetStart(pt(*a))
            s.SetEnd(pt(*b))
        board.Add(s)

    new("north", k.Edge_Cuts, k.SHAPE_T_SEGMENT, (left, y), (right, y))
    new("south", k.Edge_Cuts, k.SHAPE_T_SEGMENT, (right, v), (left, v))
    new("west", k.Edge_Cuts, k.SHAPE_T_ARC, (left, v), (left, y), (x, cy))
    new("east", k.Edge_Cuts, k.SHAPE_T_ARC, (right, y), (right, v), (u, cy))
    new("mask", k.User_2, k.SHAPE_T_RECT, (1.49, 1.49), (33.01, 33.01))
    new("face", k.User_2, k.SHAPE_T_RECT, (-1.5, -1.5), (36, 58.266667))


def adjust(board, parts):
    dr = board.Drawings()
    moved = set()
    refs = [
        "U1",
        "J2",
        "U2",
        "SW4",
        "U3",
        "J4",
        "U105",
        "U106",
        "U103",
        "U7",
        "U104",
        "U101",
        "TP1",
    ]
    labels = {
        "flex to rear": ("fold  /  trial", 17.25, 36.3),
        "ribbon": ("ribbon", 17.25, 31.45),
        "latch": ("latch", 17.25, 24.05),
        "320 x 320": ("320 x 320", 17.25, 16.7),
        "panel  /  31.52 x 33.72": ("panel  /  31.52 x 33.72", 17.25, 19.6),
    }
    for i in range(dr.size()):
        if dr[i].Type() == k.PCB_TEXT_T:
            lab = k.Cast_to_PCB_TEXT(dr[i])
            t = lab.GetText()
            if "2c.04b" in t:
                lab.SetText(t.replace("2c.04b", "2c.05"))
            if t.isdigit() and len(t) == 2 and 1 <= int(t) <= 13:
                lab.SetPosition(parts[refs[int(t) - 1]].GetPosition())
            if t in labels:
                n, x, y = labels[t]
                lab.SetText(n)
                lab.SetPosition(pt(x, y))
        if dr[i].Type() != k.PCB_SHAPE_T:
            continue
        g = k.Cast_to_PCB_SHAPE(dr[i])
        a = g.GetStart()
        if g.GetLayer() not in (k.User_2, k.User_3) or g.GetShapeStr() != "Rect":
            continue
        key = (
            "F" if g.GetLayer() == k.User_2 else "B",
            round(k.ToMM(a.x) - 100, 6),
            round(k.ToMM(a.y) - 35, 6),
        )
        if key in GUIDES:
            x, y, u, v = GUIDES[key]
            g.SetStart(pt(x, y))
            g.SetEnd(pt(u, v))
            moved.add(key)
    if moved != GUIDES.keys():
        raise ValueError("missing placement guides")
    extra(board)


@mcp.tool()
def pocket_trial() -> dict:
    """Create a local study on a disposable copy, keeping all links and pad ids."""
    src = Path("../pocket-04")
    out = Path.cwd() / "Pocket.kicad_pcb"
    if Path.cwd().name != "pocket-05" or Path("SHA256SUMS").exists():
        raise RuntimeError("disposable pocket-05 directory required")
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    spec = targets(json.loads((src / "readback.json").read_text())["sites"])
    board = k.LoadBoard(str((src / "Pocket.kicad_pcb").resolve()))
    parts = {f.GetReference(): f for f in board.GetFootprints()}
    groups = list(csv.DictReader((src / "groups.csv").read_text().splitlines()))
    if (
        len(parts) != 135
        or len(board.GetFootprints()) != 135
        or not spec.keys() <= parts.keys()
    ):
        raise ValueError("board reference mismatch")
    if len(groups) != len(parts) or {row["ref"] for row in groups} != parts.keys():
        raise ValueError("missing or duplicate group assignment")
    for row in groups:
        r = row["ref"]
        if r not in spec:
            continue
        x, y, deg, face = spec[r]
        f = parts[r]
        if f.IsFlipped() != (face == "B"):
            f.Flip(f.GetPosition(), k.FLIP_DIRECTION_TOP_BOTTOM)
        f.SetOrientationDegrees(deg)
        f.SetPosition(pt(x, y))
        row.update(x_mm=x, y_mm=y, deg=deg, face=face)
    with open("groups.csv", "x") as stream:
        w = csv.DictWriter(stream, fieldnames=groups[0], lineterminator="\n")
        w.writeheader()
        w.writerows(groups)
    title = board.GetTitleBlock()
    title.SetRevision("2c.05")
    board.SetTitleBlock(title)
    adjust(board, parts)
    if not k.SaveBoard(str(out), board, True) or not out.is_file():
        raise OSError("native board save failed")
    return {"ok": True, "moves": len(spec)}


async def run():
    result = await mcp.call_tool("pocket_trial", {})
    if not result.structured_content["ok"]:
        raise RuntimeError(result)
    print(result.structured_content)


if __name__ == "__main__":
    asyncio.run(run())
