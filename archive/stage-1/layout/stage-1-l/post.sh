#!/usr/bin/env bash
# Execute from a scratch build only. First parameter: absolute path of the immutable 1k directory.
set -euo pipefail
: "${1:?supply absolute path to stage-1-k}"
cd "$(dirname "$0")"
[[ ! -e SHA256SUMS && -f review/bench-bom.csv && -f review/bench-cpl.csv && -f review/process.json ]] || { printf 'use a disposable build\n' >&2; exit 2; }
[[ ${PYTHONOPTIMIZE:-0} == 0 ]] || exit 2
python3 -B bounds.py >review/bounds.txt
python3 -B missed.py
run=(uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B)
"${run[@]}" audit.py >review/audit.txt
"${run[@]}" arm-copper.py >review/arm-opens.txt
"${run[@]}" test_process.py >review/test-process.txt
"${run[@]}" spacing.py >review/spacing.txt
"${run[@]}" c5.py >review/c5.txt
python3 -B check-review.py
"${run[@]}" delta.py "$1" >review/delta.txt
"${run[@]}" escapes.py "$1" >review/escapes.txt
"${run[@]}" metrology.py "$1" >review/metrology.txt
"${run[@]}" detail.py "$1"
python3 -B preflight.py
