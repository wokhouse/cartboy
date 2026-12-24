"""A headless MCP board edit. No changes to footprints, holes or routing."""

import asyncio, os, sys, shutil, hashlib, math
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
        == "1e1c7158398d88bdf5904dbe765d5207177760e3bc11ea9ac58520227d4c8aac"
    )
    b = sx.load_file_checked(src / pcb)
    title = G(G(b, "title_block"), "rev")
    assert title[1] == "2c.37"
    title[1] = Q("2c.38")
    crosses = []
    rays = []
    for line in sx.get_all(b, "gr_line"):
        if G(line, "layer")[1] != "F.SilkS":
            continue
        x, y = map(float, G(line, "start")[1:])
        width = float(G(G(line, "stroke"), "width")[1])
        if (
            104 < x < 129
            and 36.95 < y < 42.55
            and width in (0.1995, 0.15, 0.2261, 0.209)
        ):
            crosses.append(line)
        if width == 0.178 and 113.5 < x < 117.9 and 85.6 < y < 89:
            rays.append(line)
    assert (len(crosses), len(rays)) == (42, 9), (len(crosses), len(rays))
    for g in crosses + rays:
        b.remove(g)
    (sensor,) = [f for f in sx.get_all(b, "footprint") if G(f, "property")[2] == "U104"]
    (port,) = [p for p in sx.get_all(sensor, "pad") if p[2] == "np_thru_hole"]
    assert G(port, "drill")[1] == "0.5"
    a = G(sensor, "at")
    x, y = map(float, a[1:3])
    angle = math.radians(float(a[3]) if len(a) > 3 else 0)
    u, v = map(float, G(port, "at")[1:3])
    cx = round(x + math.cos(angle) * u + math.sin(angle) * v, 6)
    cy = round(y + math.cos(angle) * v - math.sin(angle) * u, 6)
    assert (cx, cy) == (115.7, 87.81)
    b.append(
        [
            "gr_circle",
            ["center", str(cx), str(cy)],
            ["end", str(round(cx + 1.955, 6)), str(cy)],
            ["stroke", ["width", "0.17"], ["type", "default"]],
            ["fill", "no"],
            ["layer", Q("F.SilkS")],
            ["uuid", Q("364b1356-fe05-44d0-bf6e-03517b47c924")],
        ]
    )
    (stamp,) = [g for g in sx.get_all(b, "gr_text") if g[1] == "CARTBOY  37R"]
    # The old rays left a gap for this text. Leave daylight below the continuous ring.
    stamp[1] = Q("CARTBOY  38R")
    G(stamp, "at")[1:] = ["117.25", "90.65", "0"]
    font = G(G(stamp, "effects"), "font")
    G(font, "size")[1:] = ["1", "0.73"]
    G(font, "thickness")[1] = "0.15"
    shutil.copytree(src, dst)
    sx.dump_file(b, dst / pcb)
    assert sx.load_file_checked(dst / pcb) == b
    return dict(removed=len(crosses + rays), center=[cx, cy])


if __name__ == "__main__":
    print(asyncio.run(mcp.call_tool("front_ink", {})).structured_content)
