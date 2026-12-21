#!/usr/bin/env bash
# Sealed input projects. Rebuild under a disposable path with the native project basename.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd "$(dirname "$0")" && pwd -P)
root=$(cd "$here/../../.." && pwd -P)
old="$here/../pocket-04"
prev="$here/../pocket-02"
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
geo=(uv run --no-project --offline --with shapely==2.2.0 python -B)
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
(cd "$root" && sha256sum --strict --quiet -c "$here/inputs.sha256")
for source in "$old" "$here/../pocket-03" "$prev" "$root/schematic/stage-2c/pocket-01"; do
    (cd "$source" && sha256sum --strict --quiet -c SHA256SUMS)
done
for f in *.kicad_sch Pocket.kicad_{sym,pro,dru} *-lib-table switches.json parts.csv pins.csv models.csv; do
    cmp "$f" "$old/$f"
done
for d in *.pretty Shapes; do diff -qr "$d" "$old/$d"; done
scratch=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket-05-test.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch"/{pocket-02,pocket-04,pocket-05}
(cd "$prev" && cp -R -- *.kicad_{sch,sym,pro} *.pretty *-lib-table parts.csv pins.csv "$scratch/pocket-02/")
(cd "$scratch/pocket-02" && kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch)
(cd "$old" && cp -R -- Pocket.kicad_{pcb,pro,dru} groups.csv pairs.csv spans.csv stack.json windows.json face.png back.png test_board.py extract.py "$scratch/pocket-04/")
(cd "$scratch/pocket-04" && "$py" -B extract.py)
cp -R -- *.kicad_{sch,sym,pro,dru} *.pretty *-lib-table Shapes *.py switches.json parts.csv pins.csv models.csv {angle,face,back,left}.png Pocket-2c05-review.step "$scratch/pocket-05/"
cd "$scratch/pocket-05"
export NET_XML=$PWD/map.xml
"$py" -B place.py
cmp Pocket.kicad_pro "$here/Pocket.kicad_pro"
cmp Pocket.kicad_pcb "$here/Pocket.kicad_pcb"
kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch
kicad-cli sch erc --format json --severity-all --exit-code-violations -o erc.json Pocket.kicad_sch
kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --format json -o drc.json Pocket.kicad_pcb
"$py" -B -c 'import json; d=json.load(open("erc.json")); assert not d["ignored_checks"] and all(not sheet["violations"] for sheet in d["sheets"])'
mkdir controls
"$py" -B rule_controls.py "$PWD/controls"
"$py" -B extract.py
for script in flex carrier measure power margins corridor compare; do "${geo[@]}" "$script.py"; done
"$py" -B -m unittest -q test_board test_delta
"${geo[@]}" -m unittest -q test_paths test_fit
if [[ ${MEASURE_STEP:-0} == 1 ]]; then
    cad=(uv run --offline --no-project --python 3.12 --with cadquery==2.8.0 python -B)
    "${cad[@]}" models.py
    cmp models.csv "$here/models.csv"
    "${cad[@]}" step_check.py
fi
"$py" -B views.py
"$py" -B gallery.py
"$py" -B -m unittest -q test_views test_gallery
reports=({groups,dimensions,cells,access,pairs,setbacks,spans,moves,links,changes,margins}.csv {measures,delta,windows,guardband,fold,stack,inner}.json)
visuals=({boards,fit,locator,compare,look,power,section,carrier}.{svg,png} scale.{svg,pdf})
for f in "${reports[@]}" "${visuals[@]}";do cmp "$f" "$here/$f";done
(cd "$here" && sha256sum --strict --quiet -c SHA256SUMS)
printf '%s\n' '2c.05 reproduced: review only. 421 opens. No routing, release or energized use.'
