#!/usr/bin/env bash
# Local only. A passing script reproduces the HOLD, not a manufacturing release.
set -euo pipefail
umask 077
ulimit -c 0
unset PYTHONPATH PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 LC_ALL=C.UTF-8
h=$(pwd -P)/layout/stage-2c
s=$h/study-35
r=$h/check-33
[[ $(cd "$(dirname "$0")" && pwd -P) == "$s" && $# -le 1 ]]
if [[ $# == 1 && $1 != --release ]];then exit 64;fi
seal() (
 cd "$h"
 printf '%s  %s\n' 3582dfeb20e1c069e56599df3acfe64012632fce91ce0320b5314dd7134fb08b check-33/SHA256SUMS 5713aebb70e788e5fd12a7160b705d517792f8d8721d05e646a2cccfb397076e check-34/SHA256SUMS 2e4e76a8686d724414c1f2f644388f7fa777ba1972923b79d6e578f9485e50f5 study-33/SHA256SUMS | sha256sum --quiet --strict -c -
 for a in check-33/inputs.sha256 check-33/SHA256SUMS check-34/SHA256SUMS study-35/SHA256SUMS;do sha256sum --strict --quiet -c "$a";done
 (cd study-33;sha256sum --strict --quiet -c SHA256SUMS)
 python3 -IBS - <<'PY'
from pathlib import Path as P
m=P('study-35/SHA256SUMS'); paths=[s.split('  ',1)[1] for s in m.read_text().splitlines()]
files=[q for d in (P('pocket-35'),P('study-35'))for q in [d,*d.rglob('*')]]
assert all(not q.is_symlink() and (q.is_dir() or q.is_file()and q.stat().st_nlink==1)for q in files)
assert len(paths)==len(set(paths)) and set(paths)=={str(q)for q in files if q!=m and q.is_file()}
PY
)
seal
if [[ ${1:-} == --release ]];then printf '%s\n' 'CARTBOY 2c.35: HOLD. Sensor process, fit, pack and safety approvals absent.';exit 2;fi
k=${KICAD_MCP_PYTHON:-/home/fungj/venvs/kicad-mcp/bin/python}
y=${GEOMETRY_PYTHON:-/home/fungj/.cache/uv/archive-v0/wXCMJa6UuvtC6BhW/bin/python}
z=${ZIG:-/home/fungj/.cache/uv/archive-v0/7H2EsdHI6sjBzMUh/lib/python3.13/site-packages/ziglang/zig}
avr=${AVR_GCC:-/home/fungj/.hermes/cache/scratch/pocket32.yS6Qo3X6/avr/usr/bin/avr-gcc}
[[ $(kicad-cli version) == 10.0.6 && -x $k && -x $y && -x $z && -x $avr ]]
w=$(mktemp -d "${TMPDIR:?}/verify35.XXXXXXXX")
trap 'rm -rf -- "$w"' EXIT
export HOME=$w TMPDIR=$w XDG_CACHE_HOME=$w/cache XDG_CONFIG_HOME=$w/config XDG_DATA_HOME=$w/data ZIG_LOCAL_CACHE_DIR=$w/zig ZIG_GLOBAL_CACHE_DIR=$w/global
cd "$w"
python3 -IBS "$s/catalog.py" catalog.csv
cmp catalog.csv "$s/reports/02-catalog.csv"
python3 -IBS "$s/decision.py" "$s" > decision.json
cmp decision.json "$s/reports/decision.json"
python3 -IBS "$s/test_native.py" "$h/pocket-33" "$h/pocket-35"
"$k" -B "$s/correct_u2.py" "$h"
diff -qr pocket-35 "$h/pocket-35"
python3 -IBS "$r/adapters.py" "$h" tools
(
 cd pocket-35
 cp "$r/routes.json" .
 flags=(--severity-all --all-track-errors --schematic-parity --exit-code-violations --format json)
 kicad-cli sch erc --severity-all --exit-code-violations --format json -o erc.json Pocket.kicad_sch
 kicad-cli pcb drc "${flags[@]}" -o drc.json Pocket.kicad_pcb
 kicad-cli pcb drc "${flags[@]}" --refill-zones --save-board -o refill.json Pocket.kicad_pcb
 cmp Pocket.kicad_pcb "$h/pocket-35/Pocket.kicad_pcb"
 bash "$h/check-18/plots.sh"
 python3 -IBS "$r/test_design.py" . map.xml
 "$k" -B "$r/native.py" "$h"
 "$k" -B "$r/scan.py" .
 "$y" -B "$r/verify_ink.py" "$h" .
 "$y" -B "$h/review-32-red/nominal.py" "$h" . .
 "$y" -B "$w/tools/foil.py" "$h" saved-pads.json routes.json
 for n in paths barrel physical;do "$y" -B "$r/$n.py" "$h" "$w/tools";done
 "$y" -B "$h/check-32/screen.py" "$h" "$w/tools"
 for p in paths33.json barrels33.json physical.json voltage32.json geometry32.json screen.json key.csv;do cmp "$p" "$r/results/$p";done
)
cp -r "$s/fw" fw
cp "$r/guard.h" "$r/resident.h" "$s/fw/test_start.c" .
cc=("$z" cc -std=c11 -O2 -Wall -Wextra -Werror -UNDEBUG)
python3 -IBS fw/cases.py
cmp nominal.csv "$s/reports/nominal.csv"
"${cc[@]}" test_start.c -o control
./control <old.txt
for n in basic corners;do
 if ./control <"$n.txt" > fail;then exit 1;else [[ $? == 1 ]];fi
 python3 -IBS -c 'import sys,pathlib; line=pathlib.Path("fail").read_text().splitlines()[-1];print("control",line);assert line=={"basic":"sequences=48 mismatches=12","corners":"sequences=6144 mismatches=3296"}[sys.argv[1]]' "$n"
done
"${cc[@]}" -DRATIO_REVIEW fw/test_start.c -o trial
for n in basic corners faults;do ./trial <"$n.txt";done
"${cc[@]}" fw/test_guard.c -o host
./host | tee host.log
cmp host.log "$r/results/host.log"
python3 -IBS fw/negatives.py "$z"
"$z" cc -target riscv32-freestanding -mcpu=generic_rv32+m+c -std=c11 -Oz -ffreestanding -Wall -Wextra -Werror -c fw/resident.c -o resident.o
file resident.o
(
 export LD_LIBRARY_PATH="$(dirname "$avr")/../lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
 "$avr" -mmcu=attiny1616 -std=gnu11 -Os -Wall -Wextra -Werror fw/supervisor.c -o check.elf
 "$(dirname "$avr")/avr-size" -A check.elf
)
seal
printf '%s\n' '2c.35: catalog, layout and host results reproduced. HOLD. No build or power approval.'
