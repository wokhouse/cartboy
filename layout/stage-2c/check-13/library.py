"""Generate local copies: strip only ink graphics, not Fab/Courtyard, properties or lands."""

import hashlib
import json
import os
import re
import sys
from pathlib import Path

src = Path(sys.argv[1])
scan = json.loads((src / "scan.json").read_text())
table = (src / "fp-lib-table").read_text()
std = Path(os.environ.get("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
ids = {r: p["id"] for r, p in scan["parts"].items()}
keys = {ids[r] for r, t, z in scan["stock"]}
local = {k.split(":")[0] for k in keys}
changes = {}
for name in sorted(set(ids.values())):
    lib, n = name.split(":")
    d = Path(lib + ".pretty")
    dest = d / (n + ".kicad_mod")
    if lib not in local:
        continue
    source = src / dest if (src / d).is_dir() else std / dest
    old = source.read_text()
    new = old
    if name in keys:

        def strip(m):
            return "" if re.search(r'\(layer "[FB]\.SilkS"', m[0]) else m[0]

        new = re.sub(
            r"^\t\(fp_(?:line|arc|poly|circle|rect)\n.*?^\t\)\n",
            strip,
            old,
            flags=re.DOTALL | re.MULTILINE,
        )
        assert old != new and new.count("(pad ") == old.count("(pad "), name
    if (src / d).is_dir() and new == old:
        continue
    table = table.replace("${KICAD10_FOOTPRINT_DIR}/" + str(d), "${KIPRJMOD}/" + str(d))
    changes[name] = hashlib.sha256(old.encode()).hexdigest()
    d.mkdir(exist_ok=True)
    dest.write_text(new)
Path("fp-lib-table").write_text(table)
Path("templates.json").write_text(json.dumps(changes, indent=2) + "\n")
print(len(changes), "local template checks")
