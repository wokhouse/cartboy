#!/usr/bin/env bash
# Standalone assembly audit, or the first half of the geometry replay.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
here=$(cd "$(dirname "$0")" && pwd -P); h=$(dirname "$here"); src=$h/pocket-13
py=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
g=(uv run --offline --no-project --with shapely==2.2.0 --with numpy==2.5.5 --with pymupdf --with pillow==13.0.0 python -B)
ref=$h/check-12
for d in "$here" "$ref"; do (cd "$d" && sha256sum --strict --quiet -c SHA256SUMS); done
if [[ $# == 0 ]]; then
  work=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket13-check.XXXXXXXX")
  trap 'rm -rf -- "$work"' EXIT
else
  work=$1; test -d "$work" && test ! -e "$work/old" && test ! -e "$work/test" || exit 1
fi
export PYTHONPATH=$here:$h/../stage-2a/vape-14
cp -a "$h/pocket-12" "$work/old"; cp -a "$h/pocket-12" "$work/test"
cd "$work/old"; "$py" -B "$here/scan.py"; bash "$here/plots.sh"
if python3 -B "$here/test_label.py" >red.log 2>&1; then echo 'Baseline failed to reject' >&2; exit 1; fi
grep -q 'FAILED (failures=4)' red.log
cd "$work/test"
python3 -B "$here/library.py" "$work/old"; cmp templates.json "$here/templates.json"
python3 -B "$here/legend.py" "$work/old"
# Use the checked proxy. Its geometry is verified independently in the STEP replay.
cp "$src/Shapes/FXL0630.step" Shapes/
drc=(kicad-cli pcb drc --all-track-errors --schematic-parity --severity-all --format json --exit-code-violations)
"${drc[@]}" --refill-zones --save-board -o test.json Pocket.kicad_pcb
for f in *.kicad_sch Pocket.kicad_{pcb,pro,dru,sym} *-lib-table parts.csv pins.csv models.csv copper.json report.json; do cmp "$f" "$src/$f"; done
for lib in *.pretty Shapes; do diff -qr "$lib" "$src/$lib"; done
"${drc[@]}" -o saved.json Pocket.kicad_pcb
kicad-cli sch erc --format json --severity-all --exit-code-violations -o erc.json Pocket.kicad_sch
"$py" -B "$here/scan.py"; bash "$here/plots.sh"
python3 -B "$here/test_label.py" -q
python3 -B "$here/audit.py" ../old
"${g[@]}" "$here/dimensions.py" "$ref"
"${g[@]}" "$here/printcheck.py"
for f in unchanged.csv inspection.csv contacts.csv envelopes.csv clearances.csv; do cmp "$f" "$here/$f"; done
(cd "$here" && sha256sum --strict --quiet -c SHA256SUMS)
printf '%s\n' 'Pocket 2c.13: placement and order identity replayed. Not a manufacturing release.'
