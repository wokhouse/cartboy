"""Refuse skipped classes and reports that contain exceptions or exclusions."""

import json
from pathlib import Path

if not __debug__:
    raise SystemExit("requires normal Python")
for name in ("build-drc", "saved-drc", "refilled-drc", "erc"):
    d = json.loads(Path(name + ".json").read_text())
    assert d["ignored_checks"] == [] and set(d["included_severities"]) == {
        "error",
        "warning",
        "exclusion",
    }
    if name == "erc":
        assert d["sheets"] and not any(s["violations"] for s in d["sheets"])
    else:
        assert d["violations"] == d["schematic_parity"] == d["unconnected_items"] == []
