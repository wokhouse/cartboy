#!/usr/bin/env bash
# Native diagnostics, refill and readback. All exports are disposable.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
scratch=$(mktemp -d "${TMPDIR:-$HOME/.cache}/08E-check.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
for spin in saved refill; do
  mkdir "$scratch/$spin"
  cp -R Minimum.kicad_{sch,pro,pcb,dru} {sym,fp}-lib-table Trial65.kicad_sym Trial65.pretty Shapes "$scratch/$spin/"
  (
    cd "$scratch/$spin"
    cmp Minimum.kicad_pcb "$here/Minimum.kicad_pcb"
    if [[ $spin == refill ]]; then
      kicad-cli pcb drc --refill-zones --save-board --all-track-errors --schematic-parity --severity-all --exit-code-violations -o refill.rpt Minimum.kicad_pcb
    fi
    kicad-cli sch erc --severity-all --exit-code-violations --format json -o erc.json Minimum.kicad_sch
    kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json -o drc.json Minimum.kicad_pcb
    /usr/bin/python3 -B -c '
import json
from pathlib import Path
sch,pcb=[json.loads(Path(s+".json").read_text()) for s in ("erc","drc")]
assert not (sch["ignored_checks"] or pcb["ignored_checks"])
assert not any(e["violations"] for e in sch["sheets"])
assert not (pcb["violations"] or pcb["schematic_parity"] or pcb["unconnected_items"])
'
    kicad-cli sch export netlist --format kicadxml -o nets.xml Minimum.kicad_sch
    /usr/bin/python3 -B "$here/contract.py" nets.xml
    /usr/bin/python3 -B "$here/native.py"
    kicad-cli pcb export pos --units mm --format csv --side both -o pos.csv Minimum.kicad_pcb >/dev/null
    kicad-cli pcb export svg -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen \
      --mode-multi --page-size-mode 2 --exclude-drawing-sheet -o . Minimum.kicad_pcb >/dev/null
    kicad-cli pcb export ipc2581 -o copper.xml Minimum.kicad_pcb >/dev/null
    kicad-cli pcb export gerbers --layers F.Paste,B.Paste --no-protel-ext -o . Minimum.kicad_pcb >/dev/null
  )
done
uv run --no-project --offline --with shapely==2.2.0 python -B review.py "$scratch/saved" "$scratch/refill" > "$scratch/measured.json"
cmp measurements.json "$scratch/measured.json"
sha256sum --strict --quiet -c SHA256SUMS
printf '%s\n' '08E: 65 top / 0 rear; 337 front paste flashes / 0 rear. Four drilled plots reproduce after refill. Review only.'