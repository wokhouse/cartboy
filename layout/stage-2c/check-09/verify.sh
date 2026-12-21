#!/usr/bin/env bash
# Replay the profile delta. No plots, caches or KiCad state in either project.
set -euo pipefail
unset PYTHONOPTIMIZE PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
prev=$here/../check-08
src=$here/../pocket-09
rules=$here/../route-review
old=$here/../pocket-08
ref=$here/../pocket-05
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
g=(uv run --offline --no-project --with shapely==2.2.0 --with numpy==2.5.5 python -B)
check() {
    for d in "$here" "$prev" "$rules" "$ref"; do
        (cd "$d"; sha256sum --strict --quiet -c SHA256SUMS)
    done
}
check
work=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket09.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir base trial placement
cp -a "$ref"/{Pocket.kicad_pcb,Pocket.kicad_pro,Pocket.kicad_dru,groups.csv,models.csv,Shapes,extract.py,test_board.py} placement/
(cd placement; "$py" -B extract.py)
for f in "$old"/{*.kicad_sch,*.kicad_sym,*-lib-table,*.pretty,Shapes,Pocket.kicad_pro,Pocket.kicad_dru,parts.csv,pins.csv}; do
    diff -qr "$f" "$src/${f##*/}"
    cp -a "$f" base/
    cp -a "$f" trial/
done
cp "$old"/{Pocket.kicad_pcb,copper.json,positions.csv,lengths.csv} base/
cp "$src/copper.json" trial/
cd trial
drc=(kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json)
"$py" -B "$here/round09.py" ../base/Pocket.kicad_pcb
"${drc[@]}" --refill-zones --save-board -o build-drc.json Pocket.kicad_pcb
cmp "$src/Pocket.kicad_pcb" Pocket.kicad_pcb
"${drc[@]}" -o saved-drc.json Pocket.kicad_pcb
kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch
export PYTHONPATH=$work/placement NET_XML=$PWD/map.xml
"$py" -B -m unittest -q test_board.Study.test_parts test_board.Study.test_links test_board.Study.test_spacing
"$py" -B "$prev/native.py" ../placement
unset PYTHONPATH
layers=F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts,F.Silkscreen,B.Silkscreen
for project in ../base .; do (
    cd "$project"
    kicad-cli pcb export svg -l "$layers" --mode-multi --page-size-mode 2 --exclude-drawing-sheet -o svg Pocket.kicad_pcb >/dev/null
    kicad-cli pcb export gerbers --layers "$layers" -o films/ Pocket.kicad_pcb >/dev/null
    kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm --drill-origin absolute -o drills/ Pocket.kicad_pcb >/dev/null
    kicad-cli pcb export pos --side both --units mm --format csv -o included.csv Pocket.kicad_pcb >/dev/null
); done
"$py" -B "$here/profile09.py"
export PYTHONPATH=$here/../../stage-2a/vape-14
"${g[@]}" "$prev/proof.py" >/dev/null
"${g[@]}" "$prev/preflight.py" >/dev/null
cmp preflight.json "$prev/preflight.json"
"${g[@]}" "$here/compare09.py"
unset PYTHONPATH
"${drc[@]}" --refill-zones --save-board -o refilled-drc.json Pocket.kicad_pcb
for f in Pocket.kicad_pcb Pocket.kicad_pro Pocket.kicad_dru positions.csv lengths.csv report.json; do cmp "$f" "$src/$f"; done
"$py" -B "$rules/diagnostics.py"
check
printf '%s\n' '2c.09 reproduced. Order and power remain on hold.'
