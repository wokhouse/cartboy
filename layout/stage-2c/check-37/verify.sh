#!/usr/bin/env bash
# Local artwork verification only. Keep private plots outside both sealed trees.
set -euo pipefail
umask 077
unset PYTHONPATH PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 LC_ALL=C.UTF-8
h=$(pwd -P)/layout/stage-2c
r="$h/check-37"
b="$h/check-36"
[[ $(cd "$(dirname "$0")" && pwd -P) == "$r" && $# -le 1 ]]
seal() (
  cd "$h"
  sha256sum --strict --quiet -c check-37/inputs.sha256
  sha256sum --strict --quiet -c check-36/inputs.sha256
  sha256sum --strict --quiet -c check-36/SHA256SUMS
  sha256sum --strict --quiet -c check-37/SHA256SUMS
  python3 -IBS - <<'PY'
from pathlib import Path
for rev in ('36','37'):
    m=Path('check-'+rev)/'SHA256SUMS'
    inventory=[s.split('  ',1)[1] for s in m.read_text().splitlines()]
    paths=[p for prefix in ('check-','pocket-') for q in [Path(prefix+rev)] for p in (q,*q.rglob('*'))]
    assert all(not p.is_symlink() and (p.is_dir() or p.is_file() and p.stat().st_nlink==1) for p in paths)
    assert len(inventory)==len(set(inventory)) and set(inventory)=={str(p) for p in paths if p.is_file() and p!=m}
    assert not any(p.suffix in ('.gbr','.gbrjob','.gbo','.gto','.drl','.zip','.kicad_prl','.hex','.elf') for p in paths)
def inventory(s):
    return {p.relative_to(s):p.read_bytes() for p in Path(s).rglob('*') if p.is_file() and p.name!='Pocket.kicad_pcb'}
assert inventory('pocket-36')==inventory('pocket-37')
PY
)
seal
if [[ ${1:-} == --release ]]; then
  printf '%s\n' 'CARTBOY 2c.37 HOLD: artwork review only. No order, assembly or power.'
  exit 2
fi
[[ $# == 0 && $(kicad-cli version) == 10.0.6 ]]
k=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
y=${GEOMETRY_PYTHON:-$HOME/.cache/uv/archive-v0/wXCMJa6UuvtC6BhW/bin/python}
[[ -x $k && -x $y ]]
w=$(mktemp -d "${TMPDIR:?}/cart-replay37.XXXXXXXX")
trap 'rm -rf -- "$w"' EXIT
export HOME=$w TMPDIR=$w XDG_CACHE_HOME=$w/cache XDG_CONFIG_HOME=$w/conf XDG_DATA_HOME=$w/data
cd "$w"
cp -r "$h/pocket-36" old
"$k" -IB "$r/letter.py" "$h/pocket-36" edit "$r/placement.json"
drc=(kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --exit-code-violations --format json)
"${drc[@]}" --refill-zones --save-board -o canonical.json edit/Pocket.kicad_pcb
diff -qr -x '*.kicad_prl' edit "$h/pocket-37"
for d in old edit; do (
  cd "$d"
  kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
  "${drc[@]}" -o drc.json Pocket.kicad_pcb
  "${drc[@]}" --refill-zones --save-board -o refill.json Pocket.kicad_pcb
  bash "$h/check-18/plots.sh"
  python3 -IBS "$b/test_design.py" . map.xml
  if [[ $d == old ]]; then reader="$b/native.py"; n=36; else reader="$r/native.py"; n=37; fi
  cmp Pocket.kicad_pcb "$h/pocket-$n/Pocket.kicad_pcb"
  cmp Pocket.kicad_pro "$h/pocket-$n/Pocket.kicad_pro"
  "$k" -B "$reader" "$h"
  "$k" -B "$b/scan.py" .
  "$y" -B "$h/review-32-red/nominal.py" "$h" . .
  "$y" -B "$b/verify_ink.py" "$h" .
  cmp readback.json "$b/results/readback.json"
  if [[ $d == old ]]; then
    cmp legend.csv "$b/results/legend.csv"
    cmp key.csv "$b/results/key.csv"
    if python3 -IBS "$r/test_print.py" . > negative.log 2>&1; then exit 1; fi
    python3 -IBS -c 'from pathlib import Path; assert "AssertionError: " + str(dict(height=156,stroke=0,printed=136)) in Path("negative.log").read_text()'
  else
    python3 -IBS "$r/test_print.py" .
    "$y" -B "$r/glyphs.py" .
    python3 -IBS "$r/test_delta.py" ../old .
    for file in key.csv legend.csv glyphs.csv delta.json; do cmp "$file" "$r/results/$file"; done
    "$y" -B "$r/locate.py" "$h" .
    python3 -IBS "$h/pocket-32-wordmark/ink/test_locator.py" locator.svg
    cmp locator.svg "$r/locator.svg"
    for side in F B; do "$y" -B "$r/render.py" "$h" . "$side"; done
    "$y" -B "$r/render.py" "$h" .
    cmp proof.png "$r/proof.png"
  fi
); done
seal
printf '%s\n' 'CARTBOY 2c.37 silk replay passed. Manufacturing and power remain on hold.'
