#!/usr/bin/env bash
# Run from any directory. No board, flashing, writes to the design or network.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
cd -- "$(dirname -- "$0")"
root=$(cd ../../.. && pwd -P)
sch=$root/schematic/stage-2a/lean-10
route=$root/layout/stage-2a/lean-08
check() {
  sha256sum --strict --quiet -c SHA256SUMS
  (cd "$root" && sha256sum --strict --quiet -c bom/stage-2a/lean-10/inputs.sha256)
  (cd "$sch" && sha256sum --strict --quiet -c SHA256SUMS)
  (cd ../lean-09 && sha256sum --strict --quiet -c SHA256SUMS)
  (cd "$route" && sha256sum --strict --quiet -c SHA256SUMS)
}
check
bash ../lean-09/verify.sh
out=$(mktemp -d "${TMPDIR:?}/lean10-check.XXXXXXXX")
trap 'rm -rf -- "$out"' EXIT
mkdir -p "$out/layout/stage-2a"
ln -s "$route" "$out/layout/stage-2a/lean-08"
project=$out/schematic/stage-2a/lean-10
export KICAD_PYTHON=${KICAD_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}
"$KICAD_PYTHON" -B drawing.py "$project"
for name in Minimum.kicad_sch Minimum.kicad_pro sym-lib-table fp-lib-table; do cmp "$project/$name" "$sch/$name"; done
bash export.sh "$project"
export POLICY_SO=$out/policy.so
uv run --no-project --offline --with ziglang==0.15.2 python -m ziglang cc \
  -std=c11 -O2 -Wall -Wextra -Werror -ffreestanding -fPIC -shared ../lean-09/policy.c -o "$POLICY_SO"
python3 -B -m unittest discover -v
python3 -B ledger.py --check-export "$project"
uv run --no-project --offline --with pymupdf python -B -c '
import pymupdf as pdf, sys
with pdf.open(sys.argv[1]) as a, pdf.open(sys.argv[2]) as b:
    assert len(a)==len(b)==1
    assert a[0].get_text()==b[0].get_text()
    assert a[0].get_pixmap().samples==b[0].get_pixmap().samples
    print("Review PDF: text and rendered pixels match")' "$sch/Minimum.pdf" "$project/Minimum.pdf"
check
