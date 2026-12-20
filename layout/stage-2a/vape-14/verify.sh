#!/usr/bin/env bash
# Native diagnostics, refill and readback. All exports are disposable.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
(cd ../../../bom/stage-2a/vape-14 && bash verify.sh)
(cd ../../../firmware/stage-2a/vape-14 && bash verify.sh)
uv run --no-project --offline --with shapely==2.2.0 python -B -m unittest -v test_films
scratch=$(mktemp -d "${TMPDIR:-$HOME/.cache}/vape14-check.XXXXXXXX")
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
    fields=Reference,Value,Footprint,MPN,CandidateCode,QUANTITY,DNP,ModelRef,Status
    kicad-cli sch export bom --fields "$fields" --labels "$fields" -o fitted.csv Minimum.kicad_sch
    cmp fitted.csv "$here/../../../bom/stage-2a/vape-14/schematic-parts.csv"
    if [[ $spin == saved ]]; then
      kicad-cli sch export pdf --exclude-pdf-metadata -o proof.pdf Minimum.kicad_sch
      uv run --offline --no-project --with pymupdf python -B -c '
import pymupdf as pdf,sys
with pdf.open(sys.argv[1]) as a,pdf.open("proof.pdf") as b:
    assert len(a)==len(b)==1 and a[0].get_text()==b[0].get_text()
    assert a[0].get_pixmap().samples==b[0].get_pixmap().samples' "$here/Minimum.pdf"
    fi
    /usr/bin/python3 -B "$here/native.py"
    kicad-cli pcb export pos --units mm --format csv --side both -o pos.csv Minimum.kicad_pcb >/dev/null
    kicad-cli pcb export svg -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen \
      --mode-multi --page-size-mode 2 --exclude-drawing-sheet -o . Minimum.kicad_pcb >/dev/null
    kicad-cli pcb export ipc2581 -o copper.xml Minimum.kicad_pcb >/dev/null
    kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts --no-protel-ext -o films/ Minimum.kicad_pcb >/dev/null
    kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm -o films/ Minimum.kicad_pcb >/dev/null
    cp films/Minimum-{F,B}_Paste.gbr .
    if [[ $spin == refill ]]; then
      uv run --no-project --offline --with shapely==2.2.0 python -B "$here/process.py" . "$scratch/saved"
    fi
  )
done
uv run --no-project --offline --with shapely==2.2.0 python -B review.py "$scratch/saved" "$scratch/refill" > "$scratch/measured.json"
cmp measurements.json "$scratch/measured.json"
sha256sum --strict --quiet -c SHA256SUMS
printf '%s\n' 'vape 14: 36 top / 0 rear; 197 front paste flashes / 0 rear. Four drilled plots reproduce after refill. Review only.'