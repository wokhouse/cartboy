#!/usr/bin/env bash
# Review only. Keep all KiCad exports and temporary files outside the project.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "${TMPDIR:-$HOME/.cache}/pocket-layout.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
geo=(uv run --no-project --offline --with shapely==2.2.0 python -B)
for spin in saved refill; do
    mkdir "$work/$spin"
    cp -R Pocket.kicad_{pro,pcb,sym,sch,dru} {Keys,Media,Rails,USB,Card}.kicad_sch \
        {sym,fp}-lib-table *.pretty Shapes parts.csv pins.csv "$work/$spin/"
    (
        cd "$work/$spin"
        cmp Pocket.kicad_pcb "$here/Pocket.kicad_pcb"
        if [[ $spin == refill ]]; then
            kicad-cli pcb drc --refill-zones --save-board --all-track-errors --schematic-parity \
                --severity-all --exit-code-violations -o refill.rpt Pocket.kicad_pcb
        fi
        kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
        kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --format json \
            --exit-code-violations -o drc.json Pocket.kicad_pcb
        /usr/bin/python3 -B -c '
import json
from pathlib import Path
sch,pcb=[json.loads(Path(s+".json").read_text()) for s in ("erc","drc")]
assert not sch["ignored_checks"] and not pcb["ignored_checks"]
assert len(sch["sheets"])==6 and not any(e["violations"] for e in sch["sheets"])
assert not (pcb["violations"] or pcb["schematic_parity"] or pcb["unconnected_items"])
'
        kicad-cli sch export netlist --format kicadxml -o actual.xml Pocket.kicad_sch
        /usr/bin/python3 -B "$here/test_ports.py"
        /usr/bin/python3 -B "$here/test_board.py"
        /usr/bin/python3 -B "$here/test_preview.py"
        kicad-cli pcb export pos --units mm --format csv --side both -o pos.csv Pocket.kicad_pcb
        kicad-cli pcb export ipc2581 -o copper.xml Pocket.kicad_pcb
        kicad-cli pcb export svg -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste --mode-multi \
            --page-size-mode 2 --exclude-drawing-sheet -o . Pocket.kicad_pcb >/dev/null
        if [[ $spin == saved ]]; then
            "${geo[@]}" "$here/test_art.py"
        fi
    )
done
cmp "$work/saved/pos.csv" "$work/refill/pos.csv"
"${geo[@]}" "$here/artwork.py" "$work/saved" "$work/refill" > "$work/check.json"
cmp measurements.json "$work/check.json"
sha256sum --strict --quiet -c SHA256SUMS
printf '%s\n' 'Pocket 2b.02: 84 front parts, 60 functional nets, 256 key combinations. Saved and refilled copper agree. Review only.'