#!/usr/bin/env bash
# Disconnected regression only. Successful validation of the evidence is not approval.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd -- "$here/../.."
check() {
    (cd "$here" && sha256sum -c --strict --quiet SHA256SUMS)
    (cd bom/stage-2a/minimum-04 && sha256sum -c --strict --quiet SHA256SUMS inputs.sha256)
    (cd layout/stage-2a/route-03 && sha256sum -c --strict --quiet SHA256SUMS)
}
check
printf '%s\n' 'disconnected study: minimum-04 / route 03c'
bash bom/stage-2a/minimum-04/verify.sh
(cd bom/stage-2a/minimum-04 && uv run --no-project --offline --with openpyxl --with xlsxwriter python -B workbook.py)
(cd "$here/features" && python3 -B -m unittest -q)
python3 -B "$here/mechanics/check.py" --repo . --board 46 40 1.6 3.3 0.5
/usr/bin/python3 -B "$here/mechanics/board_fit.py"
python3 -B "$here/assessment/check.py"
(cd "$here/assessment" && python3 -B -m unittest -q)
/usr/bin/python3 -B layout/stage-2a/route-03/verify.py
(cd "$here/validation" && python3 -B -m unittest -q && python3 -B outcomes.py)
code=0
python3 -B "$here/validation/outcomes.py" --require-release >/dev/null || code=$?
if [[ $code -ne 2 ]];then
    printf 'unexpected release check result: %s\n' "$code" >&2
    exit 1
fi
check
printf '%s\n' 'evidence reproduced. release check returned 2 (HOLD). no hardware tests.'
