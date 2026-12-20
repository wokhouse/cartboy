#!/usr/bin/env bash
# Work only on a scratch copy. Opening a project can create KiCad preferences.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cd "$here/../../.." && pwd -P)
src="$root/schematic/stage-2c/pocket-01"
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
(cd "$root" && sha256sum --strict --quiet -c "$here/inputs.sha256")
(cd "$src" && sha256sum --strict --quiet -c SHA256SUMS)
for s in *.kicad_sch *.kicad_sym Pocket.kicad_pro *-lib-table pins.csv parts.csv; do cmp "$s" "$src/$s"; done
for lib in *.pretty; do diff -qr "$lib" "$src/$lib"; done
scratch=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/2c-placement.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
mkdir "$scratch/review"
cp -R -- *.kicad_{sch,sym,pro,pcb,dru} *.pretty *-lib-table Shapes *.py parts.csv pins.csv groups.csv seed.csv pairs.csv models.csv face.png back.png angle.png "$scratch/review/"
cd "$scratch/review"
export NET_XML=$PWD/map.xml
kicad-cli sch export netlist --format kicadxml -o "$NET_XML" Pocket.kicad_sch
kicad-cli sch erc --format json --severity-all --exit-code-violations -o erc.json Pocket.kicad_sch
kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --format json -o drc.json Pocket.kicad_pcb
"$py" -B -c 'import json; d=json.load(open("erc.json")); assert not d["ignored_checks"] and all(not sheet["violations"] for sheet in d["sheets"])'
"$py" -B rule_controls.py "$scratch"
"$py" -B extract.py
uv run --no-project --offline --with shapely==2.2.0 python -B measure.py
if [[ ${MEASURE_STEP:-0} == 1 ]]; then
    uv run --offline --no-project --python 3.12 --with cadquery==2.8.0 python -B models.py
    cmp models.csv "$here/models.csv"
fi
"$py" -B views.py
"$py" -B -m unittest discover -q
for f in Pocket.kicad_pcb measures.json dimensions.csv cells.csv spans.csv placement.svg locator.svg placement.png fit.png; do cmp "$f" "$here/$f"; done
(cd "$here" && sha256sum --quiet --strict -c SHA256SUMS)
printf '%s\n' '2c.02: placement checks only. No routes, build or power approval.'
