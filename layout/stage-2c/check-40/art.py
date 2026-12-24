"""Use 39R's print and locator tools; add the single G glyph for the fixture."""

import sys
from pathlib import Path

base = Path(sys.argv.pop(1)) / "check-39"
name = sys.argv.pop(1)
assert name in ("render", "glyphs", "locate")
p = base / (name + ".py")
source = p.read_text()
if name == "glyphs":
    before = "len(alpha) == 555 and g > 0 and len(out) == 560"
    assert source.count(before) == 1
    source = source.replace(before, "len(alpha) == 556 and g > 0 and len(out) == 561")
else:
    source = source.replace("2c.39", "2c.40")
    sys.argv.insert(1, str(base.parent))
exec(compile(source, str(p), "exec"))
