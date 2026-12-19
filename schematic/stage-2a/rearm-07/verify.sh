#!/usr/bin/env bash
# File-level, disconnected review only. No devices or physical fixture.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1
cd -- "$(dirname -- "$0")"
check() {
  sha256sum --strict --quiet -c SHA256SUMS inputs.sha256
  (cd ../rearm-06 && sha256sum --strict --quiet -c SHA256SUMS inputs.sha256)
  (cd ../rearm-05 && sha256sum --strict --quiet -c SHA256SUMS inputs.sha256)
  (cd ../rearm-04 && sha256sum --strict --quiet -c SHA256SUMS inputs.sha256)
  (cd ../rearm-03 && sha256sum --strict --quiet -c SHA256SUMS inputs.sha256)
  (cd ../rearm-02 && sha256sum --strict --quiet -c SHA256SUMS inputs.sha256)
  (cd ../rearm-01 && sha256sum --strict --quiet -c SHA256SUMS inputs.sha256)
  (cd ../../../bom/stage-2a/minimum-01 && sha256sum --strict --quiet -c SHA256SUMS)
  (cd ../../../bom/stage-2a/minimum-04 && sha256sum --strict --quiet -c SHA256SUMS inputs.sha256)
  (cd ../../../study/stage-2a && sha256sum --strict --quiet -c SHA256SUMS)
  (cd ../../../layout/stage-2a/route-03 && sha256sum --strict --quiet -c SHA256SUMS)
}
check
python3 -B check.py
python3 -B -m unittest discover -q
python3 -B register.py
uv run --offline --no-project --with openpyxl --with xlsxwriter python -B workbook.py
uv run --offline --no-project --with openpyxl --with xlsxwriter python -B book_control.py
python3 -B stop.py
python3 -B vectors.py
python3 -B charge.py
python3 -B timing.py
prior=0
out=$(python3 -B challenge.py 05b 2>&1) || prior=$?
if [[ $prior != 1 || ${out##*$'\n'} != 'failed: extension, false_rest_expired, first_late, return_wire, return_blink, return_en-low' ]]; then
  printf 'wrong 05b control: %s (%s)\n' "$out" "$prior" >&2
  exit 1
fi
python3 -B challenge.py
python3 -B guard.py
python3 -B entry.py
previous=0
result=$(python3 -B charge_control.py 06 2>&1) || previous=$?
if [[ $previous != 1 || ${result##*$'\n'} != 'negative cell current: weld_veto, weld_held, ce_retry, warm' ]]; then
    printf 'wrong 06 control: %s (%s)\n' "$result" "$previous" >&2
    exit 1
fi
python3 -B charge_control.py
for f in host.csv load.csv vectors.csv timing.json; do cmp "$f" "../rearm-06/$f";done
python3 -B integration.py
rc=0
verdict=$(python3 -B integration.py --require-release) || rc=$?
if [[ $rc != 2 || $verdict != 'HOLD: five open requirements. No layout transfer, order or power.' ]]; then
  printf 'unexpected release decision: %s (%s)\n' "$verdict" "$rc" >&2
  exit 1
fi
check
printf '%s\n' 'rearm-07 evidence reproduced; release exit 2 (HOLD). Disconnected review only.'
