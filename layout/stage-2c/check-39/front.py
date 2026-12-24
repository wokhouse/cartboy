"""A headless MCP board edit. No changes to footprints, holes or routing."""

import asyncio, os, sys, shutil, hashlib
from pathlib import Path
from kicad_mcp import sexpr as sx
from kicad_mcp.server import mcp

G = sx.get_first
Q = sx.Quoted


@mcp.tool()
def front_ink() -> dict:
    src, dst = [Path(p).resolve() for p in sys.argv[1:]]
    assert (
        __debug__
        and dst.is_relative_to(Path(os.environ["TMPDIR"]).resolve())
        and not dst.exists()
    )
    pcb = "Pocket.kicad_pcb"
    assert (
        hashlib.sha256((src / pcb).read_bytes()).hexdigest()
        == "ee81ec2bfb7bfe36d95145729f426b711ba15912f725e2786242b75d006306a4"
    )
    b = sx.load_file_checked(src / pcb)
    title = G(G(b, "title_block"), "rev")
    assert title[1] == "2c.38"
    title[1] = Q("2c.39")
    # Work on the original strokes. Remove the row-dependent slant, then
    # tighten only the side bearings to leave room for the revision.
    count = 0
    for line in sx.get_all(b, "gr_line"):
        if (
            G(line, "layer")[1] != "F.SilkS"
            or float(G(G(line, "stroke"), "width")[1]) != 0.315
        ):
            continue
        for key in ("start", "end"):
            pt = G(line, key)
            x, y = map(float, pt[1:])
            assert 110 < x < 125 and 35.5 <= y <= 36.92
            row = round((y - 35.525) / 0.231)
            upright = x - 0.055 * (6 - row)
            letter = round((upright - 110.42 - 0.645) / 2.02)
            x = upright + 0.005 - 0.060 * letter
            y = 35.595 + 0.217 * row
            pt[1:] = [str(round(x, 6)), str(round(y, 6))]
        count += 1
    assert count == 45
    (stamp,) = [t for t in sx.get_all(b, "gr_text") if t[1] == "CARTBOY  38R"]
    stamp[1] = Q("39R")
    G(stamp, "at")[1:] = ["125.2", "35.965", "0"]
    font = G(G(stamp, "effects"), "font")
    G(font, "size")[1:] = ["1", "0.86"]
    G(font, "thickness")[1] = "0.16"
    shutil.copytree(src, dst)
    sx.dump_file(b, dst / pcb)
    assert sx.load_file_checked(dst / pcb) == b
    return dict(upright_strokes=count, superscript=str(stamp[1]))


if __name__ == "__main__":
    print(asyncio.run(mcp.call_tool("front_ink", {})).structured_content)
