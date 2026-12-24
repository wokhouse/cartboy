#!/usr/bin/env bash
# Offline .36 replay. A successful check is not authority to order or power.
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 LC_ALL=C.UTF-8
unset PYTHONPATH PYTHONOPTIMIZE
h=$(pwd -P)/layout/stage-2c
r=$h/check-36
[[ $(cd "$(dirname "$0")" && pwd -P) == "$r" && $# -le 1 ]]
seal() (
 cd "$h"
 sha256sum --strict --quiet -c check-36/SHA256SUMS
 sha256sum --strict --quiet -c check-36/inputs.sha256
 sha256sum --strict --quiet -c study-35/SHA256SUMS
 (cd battery-35-us;sha256sum --strict --quiet -c SHA256SUMS)
 python3 -IBS - <<'PY'
from pathlib import Path as P
m=P('check-36/SHA256SUMS');paths=[a.split('  ',1)[1] for a in m.read_text().splitlines()]
files=[z for d in (P('pocket-36'),P('check-36'))for z in (d,*d.rglob('*'))]
assert all(not z.is_symlink() and (z.is_dir() or z.is_file() and z.stat().st_nlink==1) for z in files)
assert len(set(paths))==len(paths)and set(paths)=={str(z)for z in files if z.is_file()and z!=m}
assert not any(z.suffix in ('.kicad_prl','.gbr','.zip','.drl','.elf','.hex')for z in files)
PY
)
seal
if [[ ${1:-} == --release ]];then printf '%s\n' 'CARTBOY 2c.36 HOLD: supplier, fit and physical approvals absent. No order or power.';exit 2;fi
[[ $# == 0 ]]
k=${KICAD_MCP_PYTHON:-/home/fungj/venvs/kicad-mcp/bin/python}
y=${GEOMETRY_PYTHON:-/home/fungj/.cache/uv/archive-v0/wXCMJa6UuvtC6BhW/bin/python}
z=${ZIG:-/home/fungj/.cache/uv/archive-v0/7H2EsdHI6sjBzMUh/lib/python3.13/site-packages/ziglang/zig}
[[ $(kicad-cli version) == 10.0.6 && -x $k && -x $y && -x $z ]]
w=$(mktemp -d "${TMPDIR:?}/replay36.XXXXXXXX")
trap 'rm -rf -- "$w"' EXIT
export HOME=$w TMPDIR=$w XDG_CACHE_HOME=$w/cache XDG_CONFIG_HOME=$w/conf XDG_DATA_HOME=$w/data ZIG_LOCAL_CACHE_DIR=$w/zig ZIG_GLOBAL_CACHE_DIR=$w/global
cd "$w"
cp -r "$h/pocket-35" before
kicad-cli sch export netlist --format kicadxml -o old.xml before/Pocket.kicad_sch
if python3 -IBS "$r/test_design.py" before old.xml >control 2>&1;then exit 1;fi
python3 -IBS -c 'from pathlib import Path; a=Path("control").read_text();assert "FAIL: test_1578" in a and "FAIL: test_temperature" in a and "failures=2" in a'
"$k" -IB "$r/generate.py" "$h/pocket-35"
flags=(--all-track-errors --severity-all --schematic-parity --exit-code-violations --format json)
kicad-cli pcb drc "${flags[@]}" --refill-zones --save-board -o build.json pocket-36/Pocket.kicad_pcb
# First fill of a fresh MCP serialization is not canonical on KiCad 10.0.6.
# Reopen and refill, then compare both this and the third fill to the published board.
kicad-cli pcb drc "${flags[@]}" --refill-zones --save-board -o canonical.json pocket-36/Pocket.kicad_pcb
diff -qr -x '*.kicad_prl' pocket-36 "$h/pocket-36"
python3 -IBS "$r/adapters.py" "$h" tools
cd pocket-36
kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
kicad-cli pcb drc "${flags[@]}" -o drc.json Pocket.kicad_pcb
kicad-cli pcb drc "${flags[@]}" --refill-zones --save-board -o refill.json Pocket.kicad_pcb
cmp Pocket.kicad_pcb "$h/pocket-36/Pocket.kicad_pcb"
bash "$h/check-18/plots.sh"
python3 -IBS "$r/test_design.py" . map.xml
"$k" -B "$r/native.py" "$h"
"$k" -B "$r/scan.py" .
"$y" -B "$r/verify_ink.py" "$h" .
"$y" -B "$h/review-32-red/nominal.py" "$h" . .
"$y" -B "$w/tools/foil.py" "$h" saved-pads.json routes.json
for n in paths barrel physical;do "$y" -B "$r/$n.py" "$h" "$w/tools";done
python3 -IBS "$r/audit.py" "$h"
"$z" cc -std=c11 -O2 -Wall -Wextra -Werror -UNDEBUG -DRATIO_REVIEW "$h/study-35/fw/test_start.c" -o controller
python3 -IBS "$r/temperature.py" ./controller
for p in audit.json readback.json key.csv paths36.json barrels36.json physical.json screen.json temperature.csv catalog36.csv outside.csv legend.csv pad-review.csv;do cmp "$p" "$r/results/$p";done
seal
printf '%s\n' 'CARTBOY 2c.36 replay passed. REVIEW ONLY: unpowered pilot on hold.'
