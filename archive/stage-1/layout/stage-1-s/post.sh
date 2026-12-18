#!/usr/bin/env bash
# Verification only. This candidate must fail extended.py --gate.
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
python3 -B check-split.py >review/split-test.txt
"${run[@]}" split.py >>review/split-test.txt
python3 -B receiver-pairs.py >review/receiver-pairs.txt
python3 -B source-joints.py >review/source-joints.txt
python3 -B double.py >review/double.txt
# Expect exact diagnoses from denied release attempts. A crash cannot pass.
reject(){
 local code=0
 python3 -B "$1.py" --gate >"review/$2.txt" 2>&1 || code=$?
 [[ $code == 1 ]] && grep -Fx "$3" "review/$2.txt" || exit 1
}
reject partial partial-gate 'REJECT: pin override plus output fault can still hide disagreement'
reject extended failed-gate 'REJECT: an inconsistent feedback input or a masked tap can restore both commands after rearm'
reject receivers receiver-gate 'REJECT: an incorrect run report can still enable a restart'
python3 -B crosscheck.py >review/crosscheck.txt
"${run[@]}" arm-map.py >review/arm-map.txt
python3 -B phases.py --gate >review/phase-gate.txt
python3 -B bias.py >review/bias.txt
"${run[@]}" returns.py --gate >review/return-gate.txt
"${run[@]}" ground.py --save >review/ground.txt 2>review/ground.stderr
"${run[@]}" ground-map.py
reject contacts contact-gate 'REJECT: a joint or resistor open can remove the external default or reference'
reject ground-holds ground-holds 'REJECT: one break can remove a ground connection at a fitted device'
"${run[@]}" junction.py >review/junction.txt
"${run[@]}" delta.py >review/delta.txt
code=0
"${run[@]}" channels.py --gate >review/channels.txt 2>&1 || code=$?
[[ $code == 1 ]] && grep -Fx 'REJECT: other same-net track openings below 0.25 mm remain' review/channels.txt || exit 1
"${run[@]}" local-gap.py >review/local-gap.txt
"${run[@]}" supply-breaks.py >review/supply-breaks.txt
"${run[@]}" junction-map.py
