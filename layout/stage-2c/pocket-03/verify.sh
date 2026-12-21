#!/usr/bin/env bash
# Reopen both basenames only in a disposable copy. Do not change any source project.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cd "$here/../../.." && pwd -P)
src="$here/../pocket-02"
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
(cd "$root" && sha256sum --strict --quiet -c "$here/inputs.sha256")
(cd "$src" && sha256sum --strict --quiet -c SHA256SUMS)
(cd "$root/schematic/stage-2c/pocket-01" && sha256sum --strict --quiet -c SHA256SUMS)
for s in Card Charge Control Media Pocket Rails; do cmp "$s.kicad_sch" "$src/$s.kicad_sch"; done
for f in Pocket.kicad_sym Pocket.kicad_pro Pocket.kicad_dru *-lib-table pins.csv; do cmp "$f" "$src/$f"; done
for lib in Pocket.pretty Trial65.pretty; do diff -qr "$lib" "$src/$lib"; done
scratch=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket-small.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/pocket-02" "$scratch/review"
(cd "$src" && cp -R -- *.kicad_{sch,sym,pro} *.pretty *-lib-table pairs.csv parts.csv pins.csv "$scratch/pocket-02/")
cp -R -- *.kicad_{sch,sym,pro,pcb,dru} *.pretty *-lib-table *.step Shapes *.py switches.json parts.csv pins.csv groups.csv models.csv face.png back.png angle.png left.png "$scratch/review/"
(cd "$scratch/pocket-02" && kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch)
cd "$scratch/review"
export NET_XML=$PWD/map.xml
kicad-cli sch export netlist --format kicadxml -o "$NET_XML" Pocket.kicad_sch
kicad-cli sch erc --format json --severity-all --exit-code-violations -o erc.json Pocket.kicad_sch
kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --format json -o drc.json Pocket.kicad_pcb
"$py" -B -c 'import json; d=json.load(open("erc.json")); assert not d["ignored_checks"] and all(not sheet["violations"] for sheet in d["sheets"])'
"$py" -B rule_controls.py "$scratch"
"$py" -B extract.py
uv run --no-project --offline --with shapely==2.2.0 python -B measure.py
uv run --no-project --offline --with shapely==2.2.0 python -B challenge.py
if [[ ${MEASURE_STEP:-0} == 1 ]]; then
    cad=(uv run --offline --no-project --python 3.12 --with cadquery==2.8.0 python -B)
    "${cad[@]}" models.py
    cmp models.csv "$here/models.csv"
    "${cad[@]}" step_check.py
fi
"$py" -B views.py
"$py" -B -m unittest discover -q
for f in Pocket.kicad_pcb measures.json dimensions.csv cells.csv access.csv pairs.csv setbacks.csv spans.csv {boards,fit,locator}.{svg,png} scale.{svg,pdf}; do cmp "$f" "$here/$f"; done
(cd "$here" && sha256sum --strict --quiet -c SHA256SUMS)
printf '%s\n' '2c.03: 544 terminals preserved. 421 opens. No routes, build or power approval.'
