#!/usr/bin/env bash
# Do not touch the archive. Outputs, even fabrication-format checks, stay in scratch.
set -euo pipefail
unset PYTHONOPTIMIZE PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
base=$here/../pocket-05
src=$here/../pocket-08
prior=$here/../route-review
film=$here/../../stage-2a/vape-14
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
g=(uv run --offline --no-project --with shapely==2.2.0 --with numpy==2.5.5 python -B)
check() {
    for parent in "$here" "$prior" "$base";do
        (cd "$parent" && sha256sum --strict --quiet -c SHA256SUMS)
    done
}
check
export TMPDIR=${TMPDIR:-$HOME/.hermes/cache/scratch}
work=$(mktemp -d "$TMPDIR/pocket08-check.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir baseline 08
cp -a "$base"/{Pocket.kicad_pcb,Pocket.kicad_pro,Pocket.kicad_dru,groups.csv,models.csv,Shapes,extract.py,test_board.py,flex.py} baseline/
(cd baseline; "$py" -B extract.py)
cd 08
for item in "$base"/{*.kicad_sch,*.kicad_sym,*-lib-table,*.pretty,Shapes,Pocket.kicad_pro,Pocket.kicad_dru,parts.csv,pins.csv};do
    diff -qr -- "$item" "$src/${item##*/}"
    cp -a -- "$item" ./
done
cp "$src/copper.json" .
"$py" -B "$here/build.py" "$work/baseline/Pocket.kicad_pcb" copper.json Pocket.kicad_pcb
cmp Pocket.kicad_pcb "$src/Pocket.kicad_pcb"
kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch
kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
export PYTHONPATH=$work/baseline NET_XML=$PWD/map.xml
"$py" -B -m unittest -q test_board.Study.test_parts test_board.Study.test_links test_board.Study.test_spacing
"$py" -B "$here/native.py" "$work/baseline"
"$py" -B "$prior/planes.py" .
"${g[@]}" "$prior/seat.py" "$work/baseline"
cmp seat.json "$prior/seat.json"
unset PYTHONPATH
drc=(kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json)
"${drc[@]}" -o saved-drc.json Pocket.kicad_pcb
layers=F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts,F.Silkscreen,B.Silkscreen
kicad-cli pcb export svg -l "$layers" --mode-multi --page-size-mode 2 --exclude-drawing-sheet -o svg Pocket.kicad_pcb >/dev/null
kicad-cli pcb export gerbers --layers "$layers" -o films/ Pocket.kicad_pcb >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm --drill-origin absolute -o drills/ Pocket.kicad_pcb
kicad-cli pcb export pos --side both --units mm --format csv -o included.csv Pocket.kicad_pcb
export PYTHONPATH=$film
"${g[@]}" "$here/proof.py"
"${g[@]}" "$here/test_preflight.py"
"${g[@]}" "$here/preflight.py"
"${g[@]}" "$here/stack.py"
for f in report.json lengths.csv positions.csv; do cmp "$src/$f" "$f"; done
for f in preflight.json stack.json supply.csv; do cmp "$here/$f" "$f"; done
PYTHONPATH="$prior" "$py" -B -c 'from art import pair;from pathlib import Path;pair(Path("."),"2c.08");pair(Path("."),"2c.08",True)'
for f in copper.png inner.png; do cmp "$src/$f" "$f"; done
"${drc[@]}" --refill-zones --save-board -o refilled-drc.json Pocket.kicad_pcb
for f in Pocket.kicad_pcb Pocket.kicad_pro Pocket.kicad_dru; do cmp "$src/$f" "$f"; done
"$py" -B "$prior/diagnostics.py"
check
printf '%s\n' '2c.08 reproduced. Order HOLD. No build or power release.'
