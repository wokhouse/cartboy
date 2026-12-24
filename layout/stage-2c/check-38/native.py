"""Run the sealed electrical reader with only the expected board revision updated."""

import sys
from pathlib import Path

root = Path(sys.argv[1]) / "check-36"
source = (root / "native.py").read_text()
rev = 'b.GetTitleBlock().GetRevision() == "2c.36"'
assert source.count(rev) == 1
exec(
    compile(
        source.replace(rev, rev.replace("2c.36", "2c.38")),
        str(root / "native.py"),
        "exec",
    )
)
