"""Rebuild only in empty scratch. The saved 2c.11 is an immutable input."""

import asyncio
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

import pcbnew as k
from build import copper, mcp, pt, uid

BASE = Path(sys.argv[1]).resolve()
INPUT = Path(sys.argv[2]).resolve()
NAME = "Pocket_M3_3.4_clear"


def mount(b, ref, x, y):
    f = k.FOOTPRINT(b)
    b.Add(f)
    f.SetUuid(uid(("mount", ref)))
    f.SetFPIDAsString("Pocket:" + NAME)
    f.SetReference(ref)
    f.SetValue(NAME)
    f.SetPosition(pt(x, y))
    f.SetAttributes(
        k.FP_BOARD_ONLY | k.FP_EXCLUDE_FROM_POS_FILES | k.FP_EXCLUDE_FROM_BOM
    )
    f.SetLibDescription(
        "M3 / NPTH 3.40 / front low head / rear insulated spacer. Maintain separate copper guard."
    )
    for field in f.GetFields():
        field.SetUuid(uid((ref, field.GetName())))
        field.SetVisible(False)
        field.SetPosition(pt(x, y))
    pad = k.PAD(f)
    pad.SetAttribute(k.PAD_ATTRIB_NPTH)
    pad.SetShape(k.PAD_SHAPE_CIRCLE)
    pad.SetSize(k.VECTOR2I_MM(3.4, 3.4))
    pad.SetDrillSize(k.VECTOR2I_MM(3.4, 3.4))
    pad.SetLayerSet(k.PAD.UnplatedHoleMask())
    pad.SetPosition(pt(x, y))
    pad.SetUuid(uid((ref, "npth")))
    f.Add(pad)
    for layer, rad in [
        (k.F_CrtYd, 2.78),
        (k.B_CrtYd, 2.75),
        (k.F_Fab, 2.75),
        (k.B_Fab, 2.65),
        (k.User_3, 3.70),
    ]:
        d = k.PCB_SHAPE(f, k.SHAPE_T_CIRCLE)
        d.SetLayer(layer)
        d.SetWidth(50000)
        d.SetStart(pt(x, y))
        d.SetEnd(pt(x + rad, y))
        d.SetUuid(uid((ref, layer)))
        f.Add(d)
    if ref == "H1":
        copy = k.FOOTPRINT(f)
        copy.SetReference("REF**")
        copy.SetPosition(k.VECTOR2I(0, 0))
        for h in copy.GetFields():
            h.SetUuid(uid(("library", h.GetName())))
        k.PCB_IO_KICAD_SEXPR().FootprintSave(str(Path("Pocket.pretty").resolve()), copy)
    f.SetLocked(True)
    zone = k.ZONE(b)
    zone.SetLayerSet(k.LSET.ExternalCuMask())
    zone.SetIsRuleArea(True)
    zone.SetZoneName(ref + " head + foot")
    zone.SetDoNotAllowTracks(True)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowZoneFills(True)
    zone.SetDoNotAllowFootprints(False)
    zone.SetUuid(uid((ref, "guard")))
    p = k.VECTOR_VECTOR2I()
    for j in range(96):
        a = math.tau * j / 96
        p.push_back(pt(x + 3.04 * math.cos(a), y + 3.04 * math.sin(a)))
    zone.AddPolygon(p)
    b.Add(zone)
    zone.SetLocked(True)


@mcp.tool()
def mount_pocket() -> dict:
    """Copy circuit, reposition the mechanism, add four native drills and copper guards."""
    if any(Path.cwd().iterdir()):
        raise ValueError("Use empty scratch")
    src = BASE / "Pocket.kicad_pcb"
    assert (
        hashlib.sha256(src.read_bytes()).hexdigest()
        == "6f600e53f3cbaea6d672f0ee3039fb30a9847ca4fe5f4fbc7e7226a091d04141"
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

    assert (
        old["revision"] == "2c.11"
        and plan["revision"] == "2c.12"
        and plan["slot"] == old["slot"]
        and plan["zones"] == old["zones"]
    )
    b = k.LoadBoard(str(src))
    poses = plan["poses"]
    for r, (x, y, theta) in poses.items():
        f = b.FindFootprintByReference(r)
        f.SetOrientationDegrees(theta)
        f.SetPosition(pt(x, y))
    labels = {"08": "U106", "11": "U104"}
    items = b.Drawings()
    done = []
    for j in range(items.size()):
        v = items[j]
        if v.Type() == k.PCB_TEXT_T:
            t = k.Cast_to_PCB_TEXT(v)
            s = t.GetText()
            if "2c.11" in s:
                t.SetText(s.replace("2c.11", "2c.12"))
            if s in labels and t.GetLayer() == k.User_1:
                t.SetPosition(pt(*poses[labels[s]][:2]))
        if v.Type() != k.PCB_SHAPE_T:
            continue
        g = k.Cast_to_PCB_SHAPE(v)
        a = g.GetStart()
        c = g.GetEnd()
        if g.GetLayer() == k.User_2 and g.GetShape() == k.SHAPE_T_SEGMENT:

            def arm(p):
                # A narrower vertical bar avoids the lower left head. Switch axes are fixed.
                x = {106100000: 106450000, 111300000: 110950000}.get(p.x, p.x)
                return k.VECTOR2I(x, p.y)

            g.SetStart(arm(a))
            g.SetEnd(arm(c))
        if g.GetShape() != k.SHAPE_T_RECT:
            continue
        if a == pt(0.85, -0.85):
            g.SetStart(pt(6.25, -0.85))
            g.SetEnd(pt(9.35, 3.25))
            done.append("pipe")
        if a == pt(12.5, 39.64):
            g.SetShape(k.SHAPE_T_CIRCLE)
            g.SetStart(pt(17.25, 53.4))
            g.SetEnd(pt(19.05, 53.4))
            done.append("face")
        if a == pt(12.75, 39.74):
            g.SetStart(pt(15.84, 50.90))
            g.SetEnd(pt(18.66, 54.95))
            done.append("rear")
    assert sorted(done) == ["face", "pipe", "rear"]
    for i, (x, y) in enumerate(plan["mounts"], 1):
        mount(b, f"H{i}", x, y)
    copper(b, old["paths"], plan["paths"])
    shutil.copy2(INPUT, "copper.json")
    title = b.GetTitleBlock()
    title.SetRevision(plan["revision"])
    title.SetTitle("Pocket / M3 midframe + lower port / review only")
    b.SetTitleBlock(title)
    b.BuildConnectivity()
    if not k.SaveBoard(str(Path("Pocket.kicad_pcb").absolute()), b, True):
        raise ValueError("native save")
    return {"ok": True, "revision": plan["revision"]}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("normal Python required")
    result = asyncio.run(mcp.call_tool("mount_pocket", {}))
    assert result.structured_content["ok"]
    print(result.structured_content)
