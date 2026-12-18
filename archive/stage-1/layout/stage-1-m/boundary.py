"""Enforce the entire physical pin and placement delta against 1k, not 1l."""
import sys,json
from pathlib import Path
from pattern import pattern
import local
b=json.loads((Path(sys.argv[1]) if len(sys.argv)>1 else local.D/'board.json').read_bytes())
local.placement(b)
pattern(b)
