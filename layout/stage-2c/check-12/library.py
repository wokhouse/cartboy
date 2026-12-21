"""Compare the new library template while tolerating KiCad's four automatic field UUIDs only."""

import re
import sys
from pathlib import Path

name = "Pocket_M3_3.4_clear.kicad_mod"


def fixed(f):
    text = f.read_text()
    fields, rest = text.split("(attr board_only", 1)
    assert fields.count("(property ") == 4
    fields, n = re.subn(r'\(uuid "[0-9a-f-]{36}"\)', "(field-id)", fields)
    assert n == 4
    return fields, rest


ref = Path(sys.argv[1])
assert fixed(Path("Pocket.pretty") / name) == fixed(ref / "Pocket.pretty" / name)
for lib in ["Pocket.pretty", "Trial65.pretty", "Button_Switch_SMD.pretty", "Shapes"]:

    def entries(root):
        return {
            f.name: f.read_bytes() for f in (root / lib).iterdir() if f.name != name
        }

    assert entries(Path(".")) == entries(ref)
