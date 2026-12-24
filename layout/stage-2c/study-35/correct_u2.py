"""KiCad MCP: update U2's explanatory fields only, in a private copy."""

import asyncio
import hashlib
import os
import shutil
import sys
from pathlib import Path

from kicad_mcp import sexpr as sx
from kicad_mcp.server import mcp

source = Path(sys.argv[1]).resolve() / "pocket-33"
assert (
    hashlib.sha256((source / "Pocket.kicad_pcb").read_bytes()).hexdigest()
    == "a625645672702e8fd8fffad62ec3f42c6cd2dec3151c6716cd999cc44905e168"
)
assert Path.cwd().is_relative_to(Path(os.environ["TMPDIR"]).resolve())


@mcp.tool()
def correct_u2() -> dict:
    folder = Path("pocket-35")
    shutil.copytree(source, folder)
    stale = "3.211 V nominal, forced PWM"
    nominal = f"{0.5 * (1 + 1050 / 187):.3f} V nominal, forced PWM"
    for name, kind in [
        ("Rails.kicad_sch", "symbol"),
        ("Pocket.kicad_pcb", "footprint"),
    ]:
        p = folder / name
        obj = sx.load_file_checked(p)
        candidates = []
        for item in sx.get_all(obj, kind):
            props = {str(r[1]): r for r in sx.get_all(item, "property")}
            if "Reference" in props and str(props["Reference"][2]) == "U2":
                candidates.append(props)
        (props,) = candidates
        for key in ("Purpose", "Description"):
            assert str(props[key][2]) == stale
            props[key][2] = sx.Quoted(nominal)
        # Preserve the original serialization, UUIDs, exact copper and format.
        raw = p.read_bytes()
        assert raw.count(stale.encode()) == 2
        p.write_bytes(raw.replace(stale.encode(), nominal.encode()))
        assert sx.load_file_checked(p) == obj
    csv = folder / "parts.csv"
    raw = csv.read_bytes()
    assert raw.count(stale.encode()) == 1
    csv.write_bytes(raw.replace(stale.encode(), nominal.encode()))
    return {"status": "HOLD", "changed": "U2 descriptions only"}


if __name__ == "__main__":
    print(asyncio.run(mcp.call_tool("correct_u2", {})).structured_content)
