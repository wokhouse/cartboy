"""Move the lower edge, not the hole pattern. Only the H1 feed changes."""

import json
import sys
import uuid
from itertools import pairwise
from pathlib import Path

base = Path(sys.argv[1])
s = (base / "Pocket.kicad_pcb").read_text()
d = json.loads((base / "copper.json").read_text())
assert (
    d["revision"] == "2c.13"
    and s.count("(radius 1.2)") == s.count("(end 134.5 91.733333)") == 1
)
s = (
    s.replace("(radius 1.2)", "(radius 2.75)")
    .replace("(end 134.5 91.733333)", "(end 134.5 91.5)")
    .replace("2c.13", "2c.14")
    .replace("2C.13", "2C.14")
    .replace("assembly identification", "concentric M3 corners")
)
d["revision"] = "2c.14"
net, layer, width, path = d["paths"][964]
assert (net, layer, width) == ("SYS_3V3", 2, 0.16)
assert path[1:5] == [[0.6, 5.25], [0.6, 1.9], [1.9, 0.6], [3.6, 0.6]]
if "--control" not in sys.argv:
    # Four chords of a 2.13 mm centerline arc; keep width and both endpoints.
    start = path[1]
    end = path[4]

    def xy(a):
        return f"{100 + a[0]:g} {35 + a[1]:g}"

    for p, q in pairwise(path[1:5]):
        prefix = "\t(segment\n\t\t(start " + xy(p) + ")\n\t\t(end " + xy(q) + ")\n"
        assert s.count(prefix) == 1
        i = s.index(prefix)
        j = s.index("\n\t)\n", i) + 4
        old = s[i:j]
        assert (
            "(width 0.16)" in old
            and '(layer "In2.Cu")' in old
            and '(net "SYS_3V3")' in old
        )
        s = s[:i] + s[j:]
    path[2:4] = [
        [0.6, 2.95],
        [0.62, 2.75],
        [0.782, 1.935],
        [1.244, 1.244],
        [1.935, 0.782],
        [2.75, 0.62],
        [2.95, 0.6],
    ]
    chunks = []
    for a, b in pairwise(path[1:10]):
        uid = uuid.uuid5(uuid.NAMESPACE_URL, "pocket14:In2.SYS_3V3:" + xy(a))
        chunks.append(
            f'(segment (start {xy(a)})(end {xy(b)})(width 0.16)(layer "In2.Cu")(net "SYS_3V3")(uuid "{uid}"))'
        )
    assert a == path[8] and b == end and path[1] == start
    s = s.replace("\t(segment\n", "\n".join(chunks) + "\n\t(segment\n", 1)
Path("Pocket.kicad_pcb").write_text(s)
Path("copper.json").write_text(json.dumps(d, separators=(",", ":")) + "\n")