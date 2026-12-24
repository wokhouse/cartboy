#!/usr/bin/env bash
# Offline review. Never write into a KiCad source tree or a release job.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd -P)
stage=${1:-$(dirname "$(dirname "$here")")}
stage=$(cd "$stage" && pwd -P)
[[ $(kicad-cli version) == 10.0.6 ]]
k=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
y=${GEOMETRY_PYTHON:-$HOME/.cache/uv/archive-v0/wXCMJa6UuvtC6BhW/bin/python}
seal() (
 cd "$stage"
 printf '%s  %s\n' 48f787fcb01b323e2eef2f102fb220c22ca77f96a36b701fe495c4f5f2d2e549 check-25/SHA256SUMS a4d1f483a0d24b0e3937f7b9412ad73d5767570722135d9b00595f7a8cf7decb check-36/SHA256SUMS c9e6569d784db14ea025479ef7addade5733edd5cae1485ac46423a33d0aa40b check-39/SHA256SUMS | sha256sum --strict -c -
 (cd check-25; sha256sum --strict --quiet -c SHA256SUMS)
 for n in 25 36 37 38 39;do sha256sum --strict --quiet -c "check-$n/inputs.sha256";done
 for n in 36 37 38 39;do sha256sum --strict --quiet -c "check-$n/SHA256SUMS";done
)
seal
w=$(mktemp -d "${TMPDIR:?}/cart-sky-test.XXXXXXXX")
trap 'rm -rf -- "$w"' EXIT
export HOME=$w TMPDIR=$w XDG_CACHE_HOME=$w/cache XDG_CONFIG_HOME=$w/conf XDG_DATA_HOME=$w/data PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
unset PYTHONPATH PYTHONOPTIMIZE
cd "$w"
"$y" -IB "$here/test_sky.py"
cp -r "$stage/pocket-39" design
cp -r "$stage/pocket-39" oldrules
cp "$stage/pocket-25"/Pocket.kicad_{pro,dru} oldrules/
flags=(--all-track-errors --severity-all --schematic-parity --format json)
kicad-cli pcb drc "${flags[@]}" -o oldrules/historical.json oldrules/Pocket.kicad_pcb
python3 -IBS "$stage/check-36/adapters.py" "$stage" tools
cd design
kicad-cli sch erc --severity-all --exit-code-violations --format json -o erc.json Pocket.kicad_sch
kicad-cli pcb drc "${flags[@]}" --exit-code-violations -o drc.json Pocket.kicad_pcb
kicad-cli pcb drc "${flags[@]}" --exit-code-violations --refill-zones -o refill.json Pocket.kicad_pcb
bash "$stage/check-18/plots.sh"
python3 -IBS "$stage/check-36/test_design.py" . map.xml
"$k" -B "$stage/check-39/native.py" "$stage"
"$k" -B "$stage/check-38/scan.py" .
"$y" -B ../tools/foil.py "$stage" saved-pads.json routes.json
"$y" -B "$stage/check-36/paths.py" "$stage" ../tools
cmp screen.json "$stage/check-36/results/screen.json"
cmp paths36.json "$stage/check-36/results/paths36.json"
"$y" -IB "$here/audit.py" "$stage"
cd ..
# Legacy KiCad truncates rule classes and can vary which pairs it prints. Compare the full physical counts.
for f in "$here"/*.csv; do cmp "$f" "results/${f##*/}"; done
seal
printf '%s\n' '39R inspection replay matched. HOLD: review only. No order or power.'
