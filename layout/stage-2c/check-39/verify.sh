#!/usr/bin/env bash
# Local artwork verification only. Keep private plots outside both sealed trees.
set -euo pipefail
umask 077
unset PYTHONPATH PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 LC_ALL=C.UTF-8
h=$(pwd -P)/layout/stage-2c
r="$h/check-39"
b="$h/check-36"
[[ $(cd "$(dirname "$0")" && pwd -P) == "$r" && $# -le 1 ]]
seal() (
  cd "$h"
  sha256sum --strict --quiet -c check-39/inputs.sha256
  sha256sum --strict --quiet -c check-38/inputs.sha256
  sha256sum --strict --quiet -c check-36/inputs.sha256
  sha256sum --strict --quiet -c check-36/SHA256SUMS
  sha256sum --strict --quiet -c check-37/inputs.sha256
  sha256sum --strict --quiet -c check-37/SHA256SUMS
  sha256sum --strict --quiet -c check-38/SHA256SUMS
  sha256sum --strict --quiet -c check-39/SHA256SUMS
  python3 -IBS - <<'PY'
from pathlib import Path
for rev in ('36','37','38','39'):
    m=Path('check-'+rev)/'SHA256SUMS'
    inventory=[s.split('  ',1)[1] for s in m.read_text().splitlines()]
    paths=[p for prefix in ('check-','pocket-') for q in [Path(prefix+rev)] for p in (q,*q.rglob('*'))]
    assert all(not p.is_symlink() and (p.is_dir() or p.is_file() and p.stat().st_nlink==1) for p in paths)
    assert len(inventory)==len(set(inventory)) and set(inventory)=={str(p) for p in paths if p.is_file() and p!=m}
    assert not any(p.suffix in ('.gbr','.gbrjob','.gbo','.gto','.drl','.zip','.kicad_prl','.hex','.elf') for p in paths)
def inventory(s):
    return {p.relative_to(s):p.read_bytes() for p in Path(s).rglob('*') if p.is_file() and p.name!='Pocket.kicad_pcb'}
assert inventory('pocket-36')==inventory('pocket-37')==inventory('pocket-38')==inventory('pocket-39')
PY
)
seal
if [[ ${1:-} == --release ]]; then
  printf '%s\n' 'CARTBOY 2c.39 HOLD: artwork review only. No order, assembly or power.'
  exit 2
fi
[[ $# == 0 && $(kicad-cli version) == 10.0.6 ]]
k=${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
y=${GEOMETRY_PYTHON:-$HOME/.cache/uv/archive-v0/wXCMJa6UuvtC6BhW/bin/python}
[[ -x $k && -x $y ]]
w=$(mktemp -d "${TMPDIR:?}/cart-replay39.XXXXXXXX")
trap 'rm -rf -- "$w"' EXIT
export HOME=$w TMPDIR=$w XDG_CACHE_HOME=$w/cache XDG_CONFIG_HOME=$w/conf XDG_DATA_HOME=$w/data
cd "$w"
prev="$h/check-38"
cp -r "$h/pocket-38" base
if "$k" -IB "$r/test_art.py" base base > negative.log 2>&1; then exit 1; fi
python3 -IBS -c 'from pathlib import Path;assert "AssertionError: expected only 39R in place of bottom title" in Path("negative.log").read_text()'
"$k" -IB "$r/front.py" "$h/pocket-38" trial
drc=(kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --exit-code-violations --format json)
"${drc[@]}" --refill-zones --save-board -o canonical.json trial/Pocket.kicad_pcb
diff -qr -x '*.kicad_prl' trial "$h/pocket-39"
"$k" -IB "$r/test_art.py" base trial
for d in base trial; do (
  cd "$d"
  kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json Pocket.kicad_sch
  "${drc[@]}" -o drc.json Pocket.kicad_pcb
  "${drc[@]}" --refill-zones --save-board -o refill.json Pocket.kicad_pcb
  bash "$h/check-18/plots.sh"
  python3 -IBS "$b/test_design.py" . map.xml
  if [[ $d == base ]]; then reader=$prev; n=38; else reader=$r; n=39; fi
  cmp Pocket.kicad_pcb "$h/pocket-$n/Pocket.kicad_pcb"
  cmp Pocket.kicad_pro "$h/pocket-$n/Pocket.kicad_pro"
  "$k" -B "$reader/native.py" "$h"
  "$k" -B "$prev/scan.py" .
  "$y" -B "$prev/verify_ink.py" "$h" .
  cmp key.csv "$prev/results/key.csv"
  cmp readback.json "$b/results/readback.json"
  "$y" -B "$reader/render.py" "$h" . B
  "$y" -B "$reader/render.py" "$h" . F
  if [[ $d == base ]]; then
    cmp F.png "$prev/front.png"
  else
    "$y" -B "$prev/nominal.py" "$h" . .
    python3 -IBS "$r/test_print.py" .
    "$y" -B "$r/glyphs.py" .
    "$y" -B "$r/test_delta.py" "$h" ../base .
    for file in key.csv legend.csv glyphs.csv delta.json; do cmp "$file" "$r/results/$file"; done
    "$y" -B "$r/locate.py" "$h" .
    python3 -IBS "$h/pocket-32-wordmark/ink/test_locator.py" locator.svg
    cmp locator.svg "$r/locator.svg"
    cmp F.png "$r/front.png"
    "$y" -IB -c 'from PIL import Image;Image.open("F.png").crop((395,0,1375,205)).save("title.png")'
    cmp title.png "$r/title.png"
    "$y" -B "$r/render.py" "$h" .
    cmp proof.png "$r/proof.png"
  fi
); done
seal
printf '%s\n' 'CARTBOY 2c.39 front artwork replay passed. Manufacturing and power remain on hold.'