"""Accept changes only at the five stale U2 text sites. No copper credit."""

import csv
import sys
from pathlib import Path

old, new = map(Path, sys.argv[1:])
old_text = b"3.211 V nominal, forced PWM"
new_text = b"3.307 V nominal, forced PWM"
fields = {"Rails.kicad_sch": 2, "Pocket.kicad_pcb": 2, "parts.csv": 1}


def inventory(p):
    entries = list(p.rglob("*"))
    assert all(
        not x.is_symlink() and (x.is_dir() or (x.is_file() and x.stat().st_nlink == 1))
        for x in entries
    )
    return {x.relative_to(p) for x in entries if x.is_file()}


assert inventory(old) == inventory(new)
for path in inventory(old):
    orig = (old / path).read_bytes()
    dst = (new / path).read_bytes()
    assert orig.count(old_text) == fields.get(str(path), 0), path
    assert dst == orig.replace(old_text, new_text), (
        f"{path}: U2 description stale or extra change"
    )
parts = {
    r["ref"]: r for r in csv.DictReader((new / "parts.csv").read_text().splitlines())
}
assert (
    parts["U2"]["mpn"] == "TPS63020DSJR"
    and parts["R17"]["value"] == "1.05M"
    and parts["R18"]["value"] == "187k"
)
assert parts["U2"]["purpose"] == f"{0.5 * (1 + 1050 / 187):.3f} V nominal, forced PWM"
print("U2 metadata only: five sites. No physical change.")
