"""KiCad MCP in-process: apply the reviewed 11 route to 10 in empty scratch only."""

import asyncio
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pcbnew as k
from build import copper, mcp, pt

BASE = Path(sys.argv[1]).resolve()
INPUT = Path(sys.argv[2]).resolve()
POSES = {
    "U3": [25.17, 30.61, 90.0],
    "C25": [25.56, 34.04, -90],
    "R8": [23.97, 33.38, 0],
    "Q1": [13.39, 11.1, -90],
    "R22": [11.73, 14.36, 0],
    "R21": [9.41, 14.45, 180],
    "R112": [7.1, 40.34, 180.0],
    "R111": [2.38, 39.05, 180.0],
}


@mcp.tool()
def straight_return() -> dict:
    """Move only eight sites and the slot. Use the new saved path inventory."""
    if any(Path.cwd().iterdir()):
        raise ValueError("must run in fresh scratch")
    src = BASE / "Pocket.kicad_pcb"
    assert (
        hashlib.sha256(src.read_bytes()).hexdigest()
        == "79c42ea62b708f1859606392e6d8a364ff84f53aa10b557daba32584fcc2d00a"
    )
    for p in BASE.iterdir():
        if p.is_dir() and (p.suffix == ".pretty" or p.name == "Shapes"):
            shutil.copytree(p, p.name)
        if p.suffix in (
            ".kicad_sch",
            ".kicad_sym",
            ".kicad_pro",
            ".kicad_dru",
        ) or p.name in (
            "parts.csv",
            "pins.csv",
            "models.csv",
            "sym-lib-table",
            "fp-lib-table",
        ):
            shutil.copy2(p, p.name)
    old = json.loads((BASE / "copper.json").read_text())
    plan = json.loads(INPUT.read_text())
    assert old["revision"] == "2c.10" and plan["revision"] == "2c.11"
    b = k.LoadBoard(str(src))
    for ref, (x, y, deg) in POSES.items():
        f = b.FindFootprintByReference(ref)
        assert f.GetLayer() == k.B_Cu
        f.SetOrientationDegrees(deg)
        f.SetPosition(pt(x, y))
    l, r, cy, radius = plan["slot"]
    assert (l, r, cy, radius) == (6.85, 27.65, 37.75, 0.9)

    def x2(v):
        assert v.x in (108550000, 128200000)
        return pt(l if v.x == 108550000 else r, k.ToMM(v.y) - 35)

    d = b.Drawings()
    seen = []
    for i in range(d.size()):
        if d[i].Type() == k.PCB_TEXT_T:
            t = k.Cast_to_PCB_TEXT(d[i])
            s = t.GetText()
            if "2c.10" in s:
                t.SetText(s.replace("2c.10", "2c.11"))
            if s == "05" and b.GetLayerName(t.GetLayer()) == "Blocks":
                t.SetPosition(pt(*POSES["U3"][:2]))
            continue
        if d[i].Type() != k.PCB_SHAPE_T:
            continue
        g = k.Cast_to_PCB_SHAPE(d[i])
        a, c = g.GetStart(), g.GetEnd()
        layer = b.GetLayerName(g.GetLayer())
        if g.GetLayer() == k.Edge_Cuts and g.GetShape() != k.SHAPE_T_RECT:
            if g.GetShape() == k.SHAPE_T_ARC:
                g.SetArcGeometry(
                    x2(a), pt(l - radius if a.x == 108550000 else r + radius, cy), x2(c)
                )
            else:
                g.SetStart(x2(a))
                g.SetEnd(x2(c))
            seen.append("cut")
        if g.GetShape() != k.SHAPE_T_RECT:
            continue
        if layer == "Face-study" and c.y == 73650000:
            g.SetStart(pt(l - radius, 35.65))
            g.SetEnd(pt(r + radius, cy + radius))
            seen.append("front")
        if layer == "Rear-study" and c.y == 72750000:
            g.SetStart(pt(8.65, 21.635))
            g.SetEnd(pt(25.85, cy))
            seen.append("rear")
    assert sorted(seen) == ["cut"] * 4 + ["front", "rear"]
    copper(b, old["paths"], plan["paths"])
    shutil.copy2(INPUT, "copper.json")
    title = b.GetTitleBlock()
    title.SetRevision(plan["revision"])
    title.SetTitle("Pocket / straight flex trial / no build")
    b.SetTitleBlock(title)
    b.BuildConnectivity()
    if not k.SaveBoard(str(Path("Pocket.kicad_pcb").absolute()), b, True):
        raise ValueError("native save")
    return {"ok": True, "revision": plan["revision"]}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("normal Python required")
    result = asyncio.run(mcp.call_tool("straight_return", {}))
    assert result.structured_content["ok"]
    print(result.structured_content)
