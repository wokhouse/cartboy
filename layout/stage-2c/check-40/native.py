"""Replay the circuit reader with 39R as reference and only C113 moved."""

import sys
from pathlib import Path


def adapt(source, changes):
    for a, b in changes:
        assert source.count(a) == 1, a
        source = source.replace(a, b)
    return source


root = Path(sys.argv[1]) / "check-36"
source = adapt(
    (root / "native.py").read_text(),
    [
        ("2c.36", "2c.40"),
        ("pocket-35", "pocket-39"),
        ('set(new) - set(old) == {"J103"}', "set(new) == set(old)"),
        ('{"J102"}', '{"C113"}'),
        ('for x in old if x != "J102"', "for x in old"),
    ],
)
exec(compile(source, str(root / "native.py"), "exec"))
