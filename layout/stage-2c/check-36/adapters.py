"""Use .24's calibrated reader on the mixed-drill inventory. No CAD edits."""

import sys
from pathlib import Path

stage = Path(sys.argv[1]).resolve()
target = Path(sys.argv[2]).resolve()
target.mkdir(exist_ok=True)


def sub(s, a, b):
    assert a in s, a
    return s.replace(a, b)


f = (stage / "check-24/foil.py").read_text()
for a, b in [
    ("int(t[1] != 0.3)", "int(t[1] not in (0.15,0.3))"),
    ("if d == 0.30", "if d in (0.15,0.30)"),
    ("557", "644"),
    ("544", "631"),
    ("128", "151"),
]:
    f = sub(f, a, b)
# J4 shell tails are horizontal obrounds. A bounding rectangle contains
# adjacent routes outside the copper. Use the physical land inset 25 um.
f = sub(
    f,
    "box(*b).buffer(-0.025)",
    "LineString([(b[0]+c,pt[1]), (b[2]-c,pt[1])]).buffer(c-0.025, quad_segs=48)",
)
(target / "foil.py").write_text(f)
