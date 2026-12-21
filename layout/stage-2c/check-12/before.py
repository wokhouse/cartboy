import json
import os
from pathlib import Path

import pcbnew as k
from extract import read_part

b = k.LoadBoard(str(Path(os.environ["PREV"]) / "Pocket.kicad_pcb"))
assert b.GetTitleBlock().GetRevision() == "2c.11"
Path("before.json").write_text(
    json.dumps({f.GetReference(): read_part(f) for f in b.GetFootprints()})
)
