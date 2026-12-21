"""Build a native KiCad review copy through a process-local bridge, never on the reference."""

import asyncio
import hashlib
import json
import subprocess
import sys
import uuid
from pathlib import Path

import pcbnew as k
from kicad_mcp.server import mcp

src = Path(sys.argv[1]).resolve()
spec = Path(sys.argv[2]).resolve()
out = Path(sys.argv[3]).absolute()


def pt(x, y):
    return k.VECTOR2I(round((100 + x) * 1e6), round((35 + y) * 1e6))


def uid(v):
    return k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, "pocket/routes/" + str(v))))


@mcp.tool()
def pocket_copper() -> dict:
    """Apply the reviewed copper and explicit placement deltas to a new board."""
    if out.exists() or out.is_symlink() or (out.parent / "SHA256SUMS").exists():
        raise FileExistsError(out)
    if (
        hashlib.sha256(src.read_bytes()).hexdigest()
        != "c9f771eec5470dcd9bfd28e1413405a259c2dcef21f54393da7069f6e602d1bb"
    ):
        raise ValueError("input board")
    for ext in (".kicad_dru", ".kicad_pro"):
        if out.with_suffix(ext).read_bytes() != src.with_suffix(ext).read_bytes():
            raise ValueError(ext)
    plan = json.loads(spec.read_text())
    b = k.LoadBoard(str(src))
    refs = {f.GetReference(): f for f in b.GetFootprints()}
    if (
        len(refs) != 135
        or b.Tracks().size()
        or len(b.Zones())
        or b.GetCopperLayerCount() != 4
    ):
        raise ValueError("base")
    for ref, (dx, dy) in plan["moves"].items():
        f = refs[ref]
        f.SetPosition(f.GetPosition() + k.VECTOR2I(round(dx * 1e6), round(dy * 1e6)))
    if plan["revision"] != "2c.08" or plan["turns"] != {"R9": -90, "R10": -90}:
        raise ValueError("series pair")
    for ref, angle in plan["turns"].items():
        refs[ref].SetOrientationDegrees(angle)
    # Hirose EDC3-150229-11 sheet 1. Paste only, not the copper,
    # openings or anchors. Keep 1.30 length by combining local margins.
    for i in range(1, 31):
        p = refs["J2"].FindPadByNumber(str(i))
        if k.ToMM(p.GetSize()) != (0.30, 1.30) or not p.IsOnLayer(k.B_Paste):
            raise ValueError("wrong J2 land")
        p.SetLocalSolderPasteMargin(-32500)
        p.SetLocalSolderPasteMarginRatio(0.025)
        if k.ToMM(p.GetSolderPasteMargin(k.B_Paste)) != (-0.025, 0):
            raise ValueError("J2 paste")
    items = b.Drawings()
    for i in range(items.size()):
        if items[i].Type() == k.PCB_TEXT_T:
            t = k.Cast_to_PCB_TEXT(items[i])
            old = t.GetText()
            if "2c.05" in old:
                t.SetText(old.replace("2c.05", plan["revision"]))
            if old.startswith("PLACEMENT ONLY"):
                t.SetText("ROUTED STUDY  /  DO NOT BUILD OR POWER")
            if old == "02":
                t.SetPosition(refs["J2"].GetPosition())
            if old == "latch":
                t.SetText("latch / trial")
                t.SetPosition(pt(17.25, 25.085))
            if old == "ribbon":
                t.SetPosition(pt(17.25, 32.0))
        elif items[i].Type() == k.PCB_SHAPE_T:
            g = k.Cast_to_PCB_SHAPE(items[i])
            if (
                b.GetLayerName(g.GetLayer()) == "Rear-study"
                and g.GetShapeStr() == "Rect"
            ):
                if g.GetStart() == pt(7.3, 22.6):
                    g.SetStart(pt(7.3, 23.635))
                    g.SetEnd(pt(27.2, 26.635))
                elif g.GetStart() == pt(8.9, 25.6):
                    g.SetStart(pt(8.9, 26.635))
    codes = {}
    for full, net in b.GetNetsByName().items():
        n = str(full).split("/")[-1]
        if n in codes:
            raise ValueError(n)
        codes[n] = net.GetNetCode()
    layers = [k.F_Cu, k.B_Cu, k.In2_Cu, k.In1_Cu]
    seen = set()
    for n, z, w, ps in plan["paths"]:
        if not n or n.startswith("unconnected-") and n != "unconnected-(J3-MT-PadMP)":
            raise ValueError(n)
        for i, (a, c) in enumerate(zip(ps, ps[1:] + [None])):
            if z == 4:
                if len(ps) != 1 or w != 0.6:
                    raise ValueError(ps)
                item = k.PCB_VIA(b)
                item.SetViaType(k.VIATYPE_THROUGH)
                item.SetLayerPair(k.F_Cu, k.B_Cu)
                item.SetPosition(pt(*a))
                item.SetDrill(300000)
            else:
                if c is None or pt(*a) == pt(*c):
                    continue
                item = k.PCB_TRACK(b)
                item.SetStart(pt(*a))
                item.SetEnd(pt(*c))
                item.SetLayer(layers[z])
            ident = (n, z, w, tuple(a), tuple(c or ()))
            if ident in seen:
                raise ValueError(ident)
            seen.add(ident)
            item.SetUuid(uid(ident))
            item.SetWidth(round(w * 1e6))
            item.SetNetCode(codes[n])
            b.Add(item)
    zones = k.ZONES()
    for i, (n, z, points) in enumerate(plan["zones"]):
        layer = layers[z]
        o = k.ZONE(b)
        o.SetLayer(layer)
        o.SetNetCode(codes[n])
        o.SetLocalClearance(165000)
        o.SetMinThickness(160000)
        o.SetPadConnection(k.ZONE_CONNECTION_FULL)
        o.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
        o.SetAssignedPriority(i)
        o.SetUuid(uid(("zone", i)))
        p = k.VECTOR_VECTOR2I()
        for xy in points:
            p.push_back(pt(*xy))
        o.AddPolygon(p)
        b.Add(o)
        zones.push_back(o)
    tb = b.GetTitleBlock()
    tb.SetCompany("gameyboy-cart / disconnected review")
    tb.SetTitle("Pocket / routing study")
    tb.SetRevision(plan["revision"])
    tb.SetComment(0, "Layout review only / no assembly or power")
    b.SetTitleBlock(tb)
    b.BuildConnectivity()
    if not k.ZONE_FILLER(b).Fill(zones):
        raise RuntimeError("zone fill")
    if not k.SaveBoard(str(out), b, True):
        raise OSError("native board save")
    # Serializing rounds footprint geometry. Resolve fills on the persisted file
    # with project rules loaded; replay checks a second independent refill.
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--refill-zones",
            "--save-board",
            "--all-track-errors",
            "--schematic-parity",
            "--severity-all",
            "--exit-code-violations",
            "--format",
            "json",
            "-o",
            str(out.parent / "build-drc.json"),
            str(out),
        ],
        check=True,
    )
    b2 = k.LoadBoard(str(out))
    if b2.Tracks().size() != len(seen) or len(b2.Zones()) != len(plan["zones"]):
        raise ValueError("lossy save")
    return {
        "ok": True,
        "tracks": len(seen),
        "fills": [
            (
                b2.GetLayerName(z.GetLayer()),
                z.GetNetname(),
                z.GetFilledPolysList(z.GetLayer()).OutlineCount(),
            )
            for z in b2.Zones()
        ],
    }


async def run():
    r = await mcp.call_tool("pocket_copper", {})
    if not r.structured_content["ok"]:
        raise RuntimeError(r)
    print(r.structured_content)


if __name__ == "__main__":
    asyncio.run(run())
