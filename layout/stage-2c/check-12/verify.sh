#!/usr/bin/env bash
# Rebuild the mechanical revision independently, including plots and CAD clearances.
set -euo pipefail
unset PYTHONOPTIMIZE PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
h=$(dirname "$here")
export PREV=$h/pocket-11 BASE09=$h/pocket-09
src=$h/pocket-12
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
g=(uv run --offline --no-project --with shapely==2.2.0 --with numpy==2.5.5 python -B)
check() {
    local d
    for d in "$here" "$h"/{check-11,check-10,check-09,check-08,route-review,pocket-05}; do
        (cd "$d" && sha256sum --strict --quiet -c SHA256SUMS)
    done
}
check
work=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket12.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
export PYTHONPATH=$here:$h/check-11:$h/check-10:$h/pocket-05:$h/check-08:$h/../stage-2a/vape-14
"$py" -B "$here/mount12.py" "$PREV" "$src/copper.json"
drc=(kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json)
"${drc[@]}" --refill-zones --save-board -o build-drc.json Pocket.kicad_pcb
cmp Pocket.kicad_pcb "$src/Pocket.kicad_pcb"
"${drc[@]}" -o saved-drc.json Pocket.kicad_pcb
kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch
for f in *.kicad_sch Pocket.kicad_{sym,dru,pro} *-lib-table pins.csv parts.csv copper.json models.csv; do cmp "$f" "$src/$f"; done
python3 -B "$here/library.py" "$src"
cp "$h/pocket-05/groups.csv" .
export NET_XML=$PWD/map.xml
"$py" -B "$here/tests12.py"
"$py" -B "$here/read12.py"
"$py" -B "$here/before.py"
layers=F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts,F.Silkscreen,B.Silkscreen
kicad-cli pcb export svg -l "$layers" --mode-multi --page-size-mode 2 --exclude-drawing-sheet -o svg Pocket.kicad_pcb >/dev/null
kicad-cli pcb export gerbers --layers "$layers" -o films/ Pocket.kicad_pcb >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm --drill-origin absolute -o drills/ Pocket.kicad_pcb >/dev/null
kicad-cli pcb export pos --side both --units mm --format csv -o included.csv Pocket.kicad_pcb >/dev/null

"${g[@]}" "$here/proof12.py" >proof.log
"${g[@]}" "$here/films12.py"
python3 -B "$h/check-11/test_passage.py" -q
"${g[@]}" "$here/motion12.py"
"${g[@]}" "$here/fit12.py"
python3 -B "$here/test_fit12.py" -q
python3 -B "$here/interfaces.py"
for f in lengths.csv positions.csv report.json; do cmp "$f" "$src/$f"; done
for f in fit.json fabrication-screen.json integration.json interfaces.csv chords.csv routes.csv envelopes.csv; do cmp "$f" "$here/$f"; done
unset PYTHONPATH
uv run --offline --no-project --with pymupdf python -B "$here/drawing.py"
uv run --offline --no-project --with pillow==13.0.0 python -B "$here/view12.py" "$src"
for f in enclosure.pdf review.png; do cmp "$f" "$here/$f"; done
# STEP headers carry export dates. Compare re-imported bodies, bores and placements, not timestamps.
cp "$src"/*.step .
cad=(uv run --offline --no-project --python 3.12 --with cadquery==2.8.0 python -B)
"${cad[@]}" "$here/step12.py"
kicad-cli pcb export step --force --user-origin 100x35mm -o Pocket-2c12-review.step Pocket.kicad_pcb
kicad-cli pcb export step --force --board-only --user-origin 100x35mm -o Pocket-2c12-bare.step Pocket.kicad_pcb
"${cad[@]}" "$here/step12.py" --make
"${drc[@]}" --refill-zones --save-board -o refilled-drc.json Pocket.kicad_pcb
"$py" -B "$h/route-review/diagnostics.py"
for f in Pocket.kicad_pcb Pocket.kicad_dru Pocket.kicad_pro; do cmp "$f" "$src/$f"; done
check
printf '%s\n' '2c.12 replayed: four mounts, centerline port, routed plots, nominal fit and STEP. Hold order, assembly and power.'
