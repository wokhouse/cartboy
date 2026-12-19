#!/usr/bin/env bash
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
cd -- "$(dirname -- "$0")"
check_inputs() {
    sha256sum --strict --quiet -c SHA256SUMS
    (cd ../../.. && sha256sum --strict --quiet -c bom/stage-2a/lean-08/inputs.sha256)
}
check_inputs
python3 -B -m unittest -q
python3 -B budget.py
python3 -B evidence.py
rc=0
python3 -B budget.py --screen ../../../schematic/stage-2a/rearm-07/parts.csv > /dev/null || rc=$?
test "$rc" = 2
check_inputs
