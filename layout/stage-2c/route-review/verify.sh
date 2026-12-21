#!/usr/bin/env bash
# Read-only at the checkpoint. Rebuild, plot, refill and retest only in scratch.
set -euo pipefail
unset PYTHONOPTIMIZE PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cd "$here/../../.." && pwd -P)
base=$root/layout/stage-2c/pocket-05
film=$root/layout/stage-2a/vape-14
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
g=(uv run --offline --no-project --with shapely==2.2.0 python -B)
verify_hashes() {
    (cd "$here"; sha256sum --strict --quiet -c SHA256SUMS)
    (cd "$base"; sha256sum --strict --quiet -c SHA256SUMS)
}
verify_hashes
export TMPDIR=${TMPDIR:-$HOME/.hermes/cache/scratch}
work=$(mktemp -d "$TMPDIR/pocket-pair.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir baseline
cp -a "$base"/{Pocket.kicad_pcb,Pocket.kicad_pro,Pocket.kicad_dru,groups.csv,models.csv,Shapes,extract.py,test_board.py,flex.py} baseline/
(cd baseline; "$py" -B extract.py)
check_one() (
    set -euo pipefail
    n=$1
    src=$here/../pocket-$n
    mkdir "$n"
    cd "$n"
    for item in "$base"/{*.kicad_sch,*.kicad_sym,*-lib-table,*.pretty,Shapes,Pocket.kicad_pro,Pocket.kicad_dru,parts.csv,pins.csv}; do
        diff -qr -- "$item" "$src/${item##*/}"
        cp -a -- "$item" ./
    done
    cp "$src/copper.json" .
    "$py" -B "$here/build.py" "$work/baseline/Pocket.kicad_pcb" copper.json Pocket.kicad_pcb
    cmp Pocket.kicad_pcb "$src/Pocket.kicad_pcb"
    cmp Pocket.kicad_pro "$base/Pocket.kicad_pro"
    cmp Pocket.kicad_dru "$base/Pocket.kicad_dru"
    kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch
    kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
    export PYTHONPATH=$work/baseline NET_XML=$PWD/map.xml
    "$py" -B -m unittest -q test_board.Study.test_parts test_board.Study.test_links test_board.Study.test_spacing
    "$py" -B "$here/native.py" "$work/baseline"
    "$py" -B "$here/planes.py" .
    "${g[@]}" "$here/seat.py" "$work/baseline"
    cmp seat.json "$here/seat.json"
    unset PYTHONPATH
    drc=(kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --exit-code-violations --format json)
    "${drc[@]}" -o saved-drc.json Pocket.kicad_pcb
    kicad-cli pcb export svg -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts,F.Silkscreen,B.Silkscreen \
        --mode-multi --page-size-mode 2 --exclude-drawing-sheet -o svg Pocket.kicad_pcb >/dev/null
    PYTHONPATH="$film" "${g[@]}" "$here/proof.py"
    for f in report.json lengths.csv positions.csv; do cmp "$src/$f" "$f"; done
    # Require the entire saved board to be stable, not just a DRC count.
    "${drc[@]}" --refill-zones --save-board -o refilled-drc.json Pocket.kicad_pcb
    cmp Pocket.kicad_pcb "$src/Pocket.kicad_pcb"
    cmp Pocket.kicad_pro "$src/Pocket.kicad_pro"
    cmp Pocket.kicad_dru "$src/Pocket.kicad_dru"
    "$py" -B "$here/diagnostics.py"
)
check_one 06
check_one 07
cmp 06/positions.csv 07/positions.csv
"$py" -B "$here/art.py" 06 07
for f in 06/copper.png 07/copper.png 07/inner.png; do cmp "$f" "$here/../pocket-$f"; done
cmp compare.png "$here/compare.png"
verify_hashes
printf '%s\n' 'Both boards reproduced. Disconnected review only.'
