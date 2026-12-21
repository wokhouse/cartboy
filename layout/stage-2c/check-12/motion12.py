"""Use the HC model and reject any change in the 11 insertion and removal cases."""

import json
import os
from pathlib import Path

from sweep import cleaned, motion, position, width_test

base = Path(os.environ["PREV"]).parent
prior = json.loads((base / "check-11" / "fit.json").read_text())
native = json.loads(Path("native.json").read_text())
s = native["sites"]
cfg = json.loads(Path("copper.json").read_text())
result = cleaned(
    {
        "loose": motion(s, 2.70),
        "extended": motion(s, 3.50),
        "neighbors": width_test(s),
        "cut": position(native),
    }
)
assert result == prior
result["cut"]["moves"] = {r: s[r]["xy"] for r in sorted(cfg["poses"])}
Path("fit.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
print("Both loose-panel stroke sets, width bounds and fixed-panel failure reproduced")
