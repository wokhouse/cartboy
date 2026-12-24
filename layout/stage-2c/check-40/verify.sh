#!/usr/bin/env bash
# Run at the project root. No packages, uploads or hardware operations.
set -euo pipefail
umask 077
export LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE PYTHONPATH
h=$(pwd -P)/layout/stage-2c
r=$h/check-40
b=$h/check-36
[[ $(cd "$(dirname "$0")" && pwd -P) == "$r" && $# -le 1 ]]
seal() (
  cd "$h"
  sha256sum --strict --quiet -c check-40/SHA256SUMS
  sha256sum --strict --quiet -c check-40/inputs.sha256
  for n in 36 37 38 39; do
    sha256sum --strict --quiet -c "check-$n/SHA256SUMS"
    sha256sum --strict --quiet -c "check-$n/inputs.sha256"
  done
  sha256sum --strict --quiet -c study-35/SHA256SUMS
  (cd review-39-preflight; sha256sum --strict --quiet -c SHA256SUMS)
  python3 -IBS - <<'PY'
from pathlib import Path
for rev in ('39','40'):
    m=Path('check-'+rev)/'SHA256SUMS'
    names=[x.split('  ',1)[1] for x in m.read_text().splitlines()]
    files=[p for key in ('pocket-','check-') for d in [Path(key+rev)] for p in (d,*d.rglob('*'))]
    assert all(not p.is_symlink() and (p.is_dir() or p.is_file() and p.stat().st_nlink==1) for p in files)
    assert len(names)==len(set(names)) and set(names)=={str(f) for f in files if f.is_file() and f!=m}
    assert not any(p.suffix in {'.gbr','.gbrjob','.gtl','.gtp','.gto','.gbo','.gts','.drl','.zip','.kicad_prl','.hex','.elf'} for p in files)
def rest(d):return {p.relative_to(d):p.read_bytes() for p in Path(d).rglob('*') if p.is_file() and p.name!='Pocket.kicad_pcb'}
assert rest('pocket-39')==rest('pocket-40')
PY
)
seal
if [[ ${1:-} == --release ]]; then
  printf '%s\n' 'CARTBOY 2c.40 HOLD: no upload, order, assembly or power.'
  exit 2
fi
[[ $# == 0 && $(kicad-cli version) == 10.0.6 ]]
k=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
y=${GEOMETRY_PYTHON:-$HOME/.cache/uv/archive-v0/wXCMJa6UuvtC6BhW/bin/python}
[[ -x $k && -x $y ]]
w=$(mktemp -d "${TMPDIR:?}/cart-replay40.XXXXXXXX")
trap 'rm -rf -- "$w"' EXIT
export HOME=$w TMPDIR=$w XDG_CONFIG_HOME=$w/conf XDG_DATA_HOME=$w/data XDG_CACHE_HOME=$w/cache
cd "$w"
python3 -IBS "$b/adapters.py" "$h" tools
cp -r "$h/pocket-39" base
drc=(kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --format json --exit-code-violations)
plots() {
  kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
  "${drc[@]}" -o drc.json Pocket.kicad_pcb
  "${drc[@]}" --refill-zones --save-board -o refill.json Pocket.kicad_pcb
  cmp Pocket.kicad_pcb "$h/pocket-$1/Pocket.kicad_pcb"
  bash "$h/check-18/plots.sh"
  python3 -IBS "$b/test_design.py" . map.xml
  "$k" -B "$h/check-$1/native.py" "$h"
  "$k" -B "$h/check-38/scan.py" .
}
(
  cd base; plots 39
  if "$y" -IB "$r/test_cleanup.py" "$h" "$h/review-39-preflight/results" > ../negative.log 2>&1; then exit 1; fi
  python3 -IBS -c 'from pathlib import Path; x=Path("../negative.log").read_text();assert "FAILED (failures=6)" in x and "Ran 6 tests" in x'
)
"$k" -IB "$r/generate.py" "$h/pocket-39" trial
"${drc[@]}" --refill-zones --save-board -o first.json trial/Pocket.kicad_pcb
"${drc[@]}" --refill-zones --save-board -o second.json trial/Pocket.kicad_pcb
diff -qr -x '*.kicad_prl' trial "$h/pocket-40"
cd trial
plots 40
"$k" -IB "$r/delta.py"
"$y" -B "$h/check-38/verify_ink.py" "$h" .
"$y" -B "$h/check-38/nominal.py" "$h" . .
"$y" -B "$r/art.py" "$h" glyphs .
"$y" -B "$r/art.py" "$h" locate .
python3 -IBS "$h/pocket-32-wordmark/ink/test_locator.py" locator.svg
"$y" -B ../tools/foil.py "$h" saved-pads.json routes.json
for n in paths barrel physical; do "$y" -B "$b/$n.py" "$h" "$w/tools";done
"$y" -B "$r/films.py" "$h"
"$y" -IB "$r/test_cleanup.py" "$h" ../results
python3 -IBS "$r/compare.py" "$h"
z=${ZIG:-/home/fungj/.cache/uv/archive-v0/7H2EsdHI6sjBzMUh/lib/python3.13/site-packages/ziglang/zig}
export ZIG_LOCAL_CACHE_DIR=$TMPDIR/zig ZIG_GLOBAL_CACHE_DIR=$TMPDIR/global
cc=("$z" cc -std=c11 -O2 -Wall -Wextra -Werror -UNDEBUG)
"${cc[@]}" "$h/study-35/fw/test_guard.c" -o host; ./host > host.log; cmp host.log "$h/check-33/results/host.log"
"${cc[@]}" -DRATIO_REVIEW "$h/study-35/fw/test_start.c" -o controller
python3 -IBS "$h/check-36/temperature.py" ./controller
cmp temperature.csv "$h/check-36/results/temperature.csv"
for side in F B; do "$y" -B "$r/art.py" "$h" render . "$side"; done
"$y" -B "$r/art.py" "$h" render .
"$y" -IB "$r/sheet.py" "$h"
for file in proof.png copper.png locator.svg; do cmp "$file" "$r/$file";done
for file in readback.json screen.json physical.json legend.csv pad-review.csv outside.csv key.csv glyphs.csv; do cp "$file" ../results/; done
cp paths36.json ../results/paths40.json
cp barrels36.json ../results/barrels40.json
diff -qr ../results "$r/results"
seal
printf '%s\n' 'CARTBOY 2c.40: verified local cleanup; manufacturing and power HOLD.'
