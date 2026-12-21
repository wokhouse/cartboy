#!/usr/bin/env bash
# Build the alternatives from the original, not from their archived tables.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd "$(dirname "$0")" && pwd -P)
root=$(cd "$here/../../.." && pwd -P)
old="$here/../pocket-03"
prev="$here/../pocket-02"
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
geo=(uv run --no-project --offline --with shapely==2.2.0 python -B)
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
(cd "$root" && sha256sum --strict --quiet -c "$here/inputs.sha256")
for source in "$old" "$prev" "$root/schematic/stage-2c/pocket-01"; do
    (cd "$source" && sha256sum --strict --quiet -c SHA256SUMS)
done
for f in *.kicad_sch Pocket.kicad_{sym,pro,dru} *-lib-table switches.json parts.csv pins.csv models.csv; do
    cmp "$f" "$old/$f"
done
for d in *.pretty Shapes; do diff -qr "$d" "$old/$d"; done
scratch=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket-04-test.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch"/{pocket-02,pocket-03,origin,a,b}
(cd "$prev" && cp -R -- *.kicad_{sch,sym,pro} *.pretty *-lib-table parts.csv pins.csv "$scratch/pocket-02/")
(cd "$old" && cp -R -- *.kicad_{pcb,pro,dru} groups.csv setbacks.csv pairs.csv pins.csv parts.csv spans.csv "$scratch/pocket-03/")
(cd "$scratch/pocket-02" && kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch)
cp {power,margins,compare,rear,test_power,test_tables,test_rear}.py "$scratch/"
for v in origin a b; do
    cp -R -- *.kicad_{sch,sym,pro,dru} *.pretty *-lib-table Shapes *.py switches.json parts.csv pins.csv models.csv "$scratch/$v/"
done
cp "$old"/{groups.csv,Pocket.kicad_pcb,face.png,back.png,spans.csv,setbacks.csv,pairs.csv} "$scratch/origin/"
cp alternative/{face,back}.png "$scratch/a/"
cp {angle,face,back,left}.png Pocket-2c04-review.step "$scratch/b/"
(cd "$scratch/origin" && "$py" -B extract.py)
for v in a b; do
    cd "$scratch/$v"
    "$py" -B place.py "$v"
    cmp Pocket.kicad_pro "$here/Pocket.kicad_pro"
    export NET_XML=$PWD/map.xml
    kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch
    kicad-cli sch erc --format json --severity-all --exit-code-violations -o erc.json Pocket.kicad_sch
    kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --format json -o drc.json Pocket.kicad_pcb
    "$py" -B -c 'import json; d=json.load(open("erc.json")); assert not d["ignored_checks"] and all(not sheet["violations"] for sheet in d["sheets"])'
    mkdir controls
    "$py" -B rule_controls.py "$PWD/controls"
    "$py" -B extract.py
    "${geo[@]}" measure.py
    "${geo[@]}" challenge.py
    "$py" -B -m unittest -q test_board test_placement
    sha256sum Pocket.kicad_pcb > board.sha256
done
cd "$scratch"
for script in power margins rear compare; do "${geo[@]}" "$script.py"; done
"${geo[@]}" -m unittest -q test_power test_rear test_tables
cd b
if [[ ${MEASURE_STEP:-0} == 1 ]]; then
    cad=(uv run --offline --no-project --python 3.12 --with cadquery==2.8.0 python -B)
    "${cad[@]}" models.py
    cmp models.csv "$here/models.csv"
    "${cad[@]}" step_check.py
fi
"$py" -B views.py
"$py" -B atlas.py
"$py" -B -m unittest -q test_views test_atlas
shared=(groups.csv measures.json dimensions.csv cells.csv access.csv pairs.csv setbacks.csv spans.csv)
comparison=(audit.csv lines.csv neighbours.csv links.csv spans-all.csv windows.json margins.csv guardband.json sensitivity.json stack.json)
visuals=({boards,fit,locator,compare,shifts,power,section,clearance}.{svg,png} scale.{svg,pdf})
for f in Pocket.kicad_pcb "${shared[@]}" "${visuals[@]}"; do cmp "$f" "$here/$f"; done
for f in board.sha256 "${shared[@]}"; do cmp "../a/$f" "$here/alternative/$f"; done
for f in "${comparison[@]}"; do cmp "../$f" "$here/$f"; done
(cd "$here" && sha256sum --strict --quiet -c SHA256SUMS)
printf '%s\n' '2c.04: two placements reproduced. 544 terminals, 421 intentional opens each. No routing or power approval.'
