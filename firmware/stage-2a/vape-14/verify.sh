#!/usr/bin/env bash
# Host tests and target object only. No link, programmer, probing or device access.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE INVENTORY
cd -- "$(dirname -- "$0")"
sha256sum --strict --quiet -c SHA256SUMS
out=$(mktemp -d "${TMPDIR:-$HOME/.cache}/vape14-controller.XXXXXXXX")
trap 'rm -rf -- "$out"' EXIT
cc=(uv run --offline --no-project --with ziglang python -m ziglang cc -std=c11 -Wall -Wextra -Werror)
"${cc[@]}" -O2 -shared -fPIC controller.c -o "$out/control.so"
POLICY="$out/control.so" python3 -B -m unittest -v test_controller
"${cc[@]}" -target riscv32-freestanding -mcpu=generic_rv32+m+a+c -ffreestanding -Oz -c controller.c -o "$out/policy.o"
file "$out/policy.o"
sha256sum --strict --quiet -c SHA256SUMS
