#!/usr/bin/env bash
# Regenerate the connector variant and rerun the mechanical hold controls, never in the source tree.
set -euo pipefail
unset PYTHONOPTIMIZE PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
h=$(dirname "$here")
export BASE09=$h/pocket-09
src=$h/pocket-10
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
g=(uv run --offline --no-project --with shapely==2.2.0 --with numpy==2.5.5 python -B)
check() {
    for d in "$here" "$h"/{check-09,check-08,route-review,pocket-05}; do
        (cd "$d" && sha256sum --strict --quiet -c SHA256SUMS)
    done
}
check
work=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket10.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
"$py" -B "$here/build.py" "$BASE09"
drc=(kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json)
"${drc[@]}" --refill-zones --save-board -o build-drc.json Pocket.kicad_pcb
cmp Pocket.kicad_pcb "$src/Pocket.kicad_pcb"
"${drc[@]}" -o saved-drc.json Pocket.kicad_pcb
kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch
for f in *.kicad_sch Pocket.kicad_{sym,dru,pro} *-lib-table pins.csv parts.csv copper.json; do cmp "$f" "$src/$f"; done
for f in Shapes Button_Switch_SMD.pretty Trial65.pretty; do diff -qr "$f" "$src/$f"; done
# KiCad allocates four new field UUIDs when serializing a library copy.
python3 -B - "$src" <<'PY'
from pathlib import Path
import sys,re
folders=[Path(root)/'Pocket.pretty' for root in ('.',sys.argv[1])]
assert set(t.name for t in folders[0].iterdir())==set(t.name for t in folders[1].iterdir())
for f in folders[0].iterdir():
    blobs=[(d/f.name).read_bytes() for d in folders]
    if f.name=='HC_FPC_0.5_30P_FH20.kicad_mod':
        blobs=[re.sub(rb'\(uuid "[a-f0-9-]{36}"\)',b'(uuid)',b,count=4)for b in blobs]
    assert blobs[0]==blobs[1],f
PY
cp "$h/pocket-05/groups.csv" .
cp "$src/models.csv" .
export NET_XML=$PWD/map.xml PYTHONPATH=$h/pocket-05:$h/check-08:$h/../stage-2a/vape-14
"$py" -B -m unittest -q test_board.Study.test_parts test_board.Study.test_links test_board.Study.test_spacing test_board.Study.test_move_each_group
"$py" -B "$here/test_join.py" -q
"$py" -B "$here/readback.py"
layers=F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts,F.Silkscreen,B.Silkscreen
kicad-cli pcb export svg -l "$layers" --mode-multi --page-size-mode 2 --exclude-drawing-sheet -o svg Pocket.kicad_pcb >/dev/null
kicad-cli pcb export gerbers --layers "$layers" -o films/ Pocket.kicad_pcb >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm --drill-origin absolute -o drills/ Pocket.kicad_pcb >/dev/null
kicad-cli pcb export pos --side both --units mm --format csv -o included.csv Pocket.kicad_pcb >/dev/null
"${g[@]}" "$h/check-08/proof.py" > proof.log
"${g[@]}" "$here/films10.py"
python3 -B "$here/test_passage.py" -q
"${g[@]}" "$here/fit.py"
for f in lengths.csv positions.csv report.json; do cmp "$f" "$src/$f"; done
for f in fabrication-screen.json fit.json; do cmp "$f" "$here/$f"; done
unset PYTHONPATH
uv run --offline --no-project --with pymupdf python -B "$here/gauge.py"
cmp gauge.pdf "$here/gauge.pdf"
"${drc[@]}" --refill-zones --save-board -o refilled-drc.json Pocket.kicad_pcb
"$py" -B "$h/route-review/diagnostics.py"
for f in Pocket.kicad_pcb Pocket.kicad_dru Pocket.kicad_pro; do cmp "$f" "$src/$f"; done
check
printf '%s\n' '2c.10 reproduced. Connector trial only: untrimmed shoulder, physical mate, factory, order and power on hold.'
