#!/usr/bin/env bash
# Verification only. This candidate must fail controls.py --gate.
set -euo pipefail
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
python3 -B crossed.py >review/crossed.txt
python3 -B controls.py >>review/crossed.txt
if python3 -B controls.py --gate >review/failed-gate.txt 2>&1; then exit 1; fi
grep -Fx 'AssertionError: REJECT: new grant accepted after observer-only disarm' review/failed-gate.txt
