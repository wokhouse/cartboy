"""Apply the approved silk-only edits to the sealed 2c.36 board. Scratch destinations only."""

import asyncio
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

from kicad_mcp import sexpr as sx
from kicad_mcp.server import mcp

G = sx.get_first
WIDEN = {"L2": 0.86, "L1": 0.71, "SW3": 0.71, "SW7": 0.71, "L101": 0.64, "L102": 0.64}


def n(v):
    return f"{v:.6f}".rstrip("0").rstrip(".") or "0"


def swap(txt, tag, vals):
    txt, count = re.subn(
        r"\(" + tag + r" [^()]+\)",
        "(" + tag + " " + " ".join(n(i) for i in vals) + ")",
        txt,
    )
    assert count == 1
    return txt


@mcp.tool()
def letter37() -> dict:
    base = Path(sys.argv[1]).resolve()
    dest = Path(sys.argv[2]).resolve()
    assert (
        __debug__
        and dest.is_relative_to(Path(os.environ["TMPDIR"]).resolve())
        and not dest.exists()
    )
    board = "Pocket.kicad_pcb"
    initial = (base / board).read_bytes()
    assert (
        hashlib.sha256(initial).hexdigest()
        == "2055545be4a16f97cd95ee43fdf94eb391a5bab2bae5c3abd55034cfbb32fc1b"
    )
    plan = json.loads(Path(sys.argv[3]).read_text())
    seen = set()

    def change(m):
        s = m.group()
        (t,) = sx.parse(s)
        face = G(t, "layer")[1]
        if face not in ("F.SilkS", "B.SilkS"):
            return s
        x, y, angle = map(float, G(t, "at")[1:])
        h, w = map(float, G(G(G(t, "effects"), "font"), "size")[1:])
        uid = str(G(t, "uuid")[1])
        assert uid not in seen
        seen.add(uid)
        if h < 1:
            s = swap(s, "size", [1.0, WIDEN.get(t[1], w)])
        if t[1] == "CARTBOY  36R":
            s = s.replace("CARTBOY  36R", "CARTBOY  37R")
        if uid in plan:
            a, b, c = plan[uid]
            s = swap(s, "at", [100 + a, 35 + b, c])
        return s

    text = re.sub(r"(?ms)^\t\(gr_text .*?^\t\)", change, initial.decode())
    assert len(seen) == 191 and seen >= plan.keys() and len(plan) == 145
    assert text.count('(rev "2c.36")') == 1
    text = text.replace('(rev "2c.36")', '(rev "2c.37")')
    shutil.copytree(base, dest)
    (dest / board).write_text(text)
    return dict(labels=len(seen), position_edits=len(plan))


if __name__ == "__main__":
    print(asyncio.run(mcp.call_tool("letter37", {})).structured_content)
