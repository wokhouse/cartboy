"""Pocket 2c.09: round only the outside profile of the verified 2c.08 PCB."""

import asyncio
import hashlib
import sys
import uuid
from pathlib import Path

import pcbnew as k
from kicad_mcp.server import mcp

SOURCE = "250cd0c7b9912830ecf54ed7708ee18a09659751573f77137fb03a13028907cb"
REV = "2c.09"
R = 1_200_000  # nm
CORNERS = [
    (100000000, 35000000),
    (134500000, 35000000),
    (134500000, 91733333),
    (100000000, 91733333),
]


@mcp.tool()
def pocket_round() -> dict:
    """Create a new scratch PCB, keeping the display slot and all routing."""
    source = Path(sys.argv[1]).resolve(strict=True)
    out = Path.cwd() / "Pocket.kicad_pcb"
    if out.exists() or out.is_symlink() or Path("SHA256SUMS").exists():
        raise FileExistsError(out)
    if hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Not the frozen 2c.08 board")
    for ext in (".kicad_dru", ".kicad_pro"):
        if source.with_suffix(ext).read_bytes() != out.with_suffix(ext).read_bytes():
            raise ValueError(ext)
    b = k.LoadBoard(str(source))
    drawing = b.Drawings()
    sides, captions = {}, []
    for i in range(drawing.size()):
        item = drawing[i]
        if item.GetLayer() == k.Edge_Cuts:
            line = k.Cast_to_PCB_SHAPE(item)
            if tuple(line.GetStart()) in CORNERS:
                assert line.GetShape() == k.SHAPE_T_SEGMENT
                sides[tuple(line.GetStart())] = line
        elif item.Type() == k.PCB_TEXT_T:
            text = k.Cast_to_PCB_TEXT(item)
            if "2c.08" in text.GetText():
                captions.append(text)
    assert set(sides) == set(CORNERS) and len(captions) == 1
    assert b.GetTitleBlock().GetRevision() == "2c.08"
    assert b.GetDesignSettings().m_CopperEdgeClearance == 500000
    for side in sides.values():
        b.Delete(side)
    border = k.PCB_SHAPE(b, k.SHAPE_T_RECT)
    border.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, f"pocket/{REV}/edge"))))
    border.SetLayer(k.Edge_Cuts)
    border.SetWidth(50_000)
    border.SetStart(k.VECTOR2I(*CORNERS[0]))
    border.SetEnd(k.VECTOR2I(*CORNERS[2]))
    border.SetCornerRadius(R)
    b.Add(border)
    captions[0].SetText(captions[0].GetText().replace("2c.08", REV))
    title = b.GetTitleBlock()
    title.SetRevision(REV)
    b.SetTitleBlock(title)
    if not k.SaveBoard(str(out), b, True):
        raise OSError(out)
    return {"ok": True, "radius_mm": k.ToMM(R), "revision": REV}


async def run():
    result = await mcp.call_tool("pocket_round", {})
    if not result.structured_content["ok"]:
        raise RuntimeError(result)
    print(result.structured_content)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("requires normal Python")
    asyncio.run(run())
