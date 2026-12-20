#!/usr/bin/env bash
# Verify existing artifacts. No generated files in the source tree, no board IO.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
cd -- "$(dirname -- "$0")"
root=$(cd ../../.. && pwd -P)
route=$root/layout/stage-2a/lean-08
control=$root/bom/stage-2a/lean-08
check() {
  sha256sum --strict --quiet -c SHA256SUMS
  (cd "$root" && sha256sum --strict --quiet -c bom/stage-2a/lean-09/inputs.sha256)
  (cd "$route" && sha256sum --strict --quiet -c SHA256SUMS)
  (cd "$control" && sha256sum --strict --quiet -c SHA256SUMS)
  (cd "$root" && sha256sum --strict --quiet -c bom/stage-2a/lean-08/inputs.sha256)
}
check
out=$(mktemp -d "${TMPDIR:?set TMPDIR to your scratch space}/lean09-check.XXXXXXXX")
trap 'rm -rf -- "$out"' EXIT
mkdir "$out/original"
(cd "$route" && cp -a Minimum.kicad_{sch,pcb,pro,dru} {sym,fp}-lib-table Trial65.pretty Trial65.kicad_sym Shapes "$out/original/")
cmp "$route/Minimum.kicad_sch" "$out/original/Minimum.kicad_sch"
(cd "$out/original" && kicad-cli sch export netlist --format kicadxml -o ../pins.xml Minimum.kicad_sch)
python3 -B "$route/contract.py" "$out/pins.xml"
cc=(uv run --no-project --offline --with ziglang==0.15.2 python -m ziglang cc)
flags=(-std=c11 -O2 -Wall -Wextra -Werror -ffreestanding)
export POLICY_SO=$out/policy.so
"${cc[@]}" "${flags[@]}" -fPIC -shared policy.c -o "$POLICY_SO"
"${cc[@]}" -target riscv32-freestanding -mcpu=generic_rv32+m+c -mabi=ilp32 "${flags[@]}" -c policy.c -o "$out/policy.o"
file "$out/policy.o"
size "$out/policy.o"
readelf -A "$out/policy.o"
undefined=$(nm -u "$out/policy.o")
test -z "$undefined"
python3 -B -m unittest -q
python3 -B compare.py
check
