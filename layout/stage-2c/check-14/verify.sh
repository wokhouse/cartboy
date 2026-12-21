#!/usr/bin/env bash
set -euo pipefail
unset PYTHONOPTIMIZE PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1
here=$(cd -- "$(dirname -- "$0")" && pwd -P); h=$(dirname "$here"); src=$h/pocket-14
export PREV=$h/pocket-11 BASE09=$h/pocket-09
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
g=(uv run --offline --no-project --with shapely==2.2.0 --with numpy==2.5.5 --with pymupdf --with pillow==13.0.0 python -B)
cad=(uv run --offline --no-project --python 3.12 --with cadquery==2.8.0 python -B)
verify(){
  for d in "$here" "$h"/{check-13,check-12,check-11,check-10,check-09,check-08,route-review,pocket-05}; do
    (cd "$d" && sha256sum --strict --quiet -c SHA256SUMS)
  done
}
verify
work=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket14-check.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
bash "$h/check-13/verify.sh" "$work"
cp -a "$h/pocket-13" "$work/edge"; cd "$work/edge"
export PYTHONPATH=$here:$h/check-13:$h/check-12:$h/check-11:$h/check-10:$h/pocket-05:$h/check-08:$h/../stage-2a/vape-14
python3 -B "$here/reuse.py" "$h"
drc=(kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --format json --exit-code-violations)
python3 -B "$here/corners.py" "$h/pocket-13" --control
if "${drc[@]}" --refill-zones -o control.json Pocket.kicad_pcb; then exit 1; fi
python3 -B -c 'import json; q=json.load(open("control.json")); assert any("SYS_3V3" in str(t) and "edge" in t["type"] for t in q["violations"]),q["violations"][:1]'
python3 -B "$here/corners.py" "$h/pocket-13"
"${drc[@]}" --refill-zones --save-board -o test.json Pocket.kicad_pcb
cmp Pocket.kicad_pcb "$src/Pocket.kicad_pcb"
"${drc[@]}" -o saved.json Pocket.kicad_pcb
kicad-cli sch erc --format json --severity-all --exit-code-violations -o erc.json Pocket.kicad_sch
for f in *.kicad_sch Pocket.kicad_{pro,dru,sym} *-lib-table parts.csv pins.csv models.csv copper.json; do cmp "$f" "$src/$f"; done
for lib in *.pretty Shapes; do diff -qr "$lib" "$src/$lib"; done
bash "$h/check-13/plots.sh"
export NET_XML=$PWD/map.xml
"$py" -B "$h/check-13/scan.py"
"$py" -B read14.py
"$py" -B "$h/check-12/before.py"
"${g[@]}" proof14.py >proof.log
"${g[@]}" films14.py
"${g[@]}" "$here/cross.py" ../test
python3 -B "$h/check-11/test_passage.py" -q
"${g[@]}" "$h/check-12/motion12.py"
"${g[@]}" fit14.py
python3 -B "$h/check-12/test_fit12.py" -q
python3 -B interfaces.py
"${g[@]}" printcheck.py
"${g[@]}" drawing.py
"${g[@]}" view14.py "$src"
"${g[@]}" "$here/atlas.py" "$h/check-13"
for f in lengths.csv positions.csv report.json; do cmp "$f" "$src/$f"; done
for f in corners.json clearances.csv fit.json fabrication-screen.json integration.json interfaces.csv chords.csv routes.csv envelopes.csv enclosure.pdf review.png assembly.pdf; do cmp "$f" "$here/$f"; done
unset PYTHONPATH
cp "$src"/*.step .
"${cad[@]}" step14.py
kicad-cli pcb export step --force --user-origin 100x35mm -o Pocket-2c14-review.step Pocket.kicad_pcb
kicad-cli pcb export step --force --board-only --user-origin 100x35mm -o Pocket-2c14-bare.step Pocket.kicad_pcb
"${cad[@]}" step14.py --make
verify
printf '%s\n' 'Pocket 2c.14: arcs coincide with drill hits; conducted geometry checks only. Hold order, assembly and power.'
