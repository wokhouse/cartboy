#!/usr/bin/env bash
# Host tests and target object only. No link, programmer, probing or device access.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE INVENTORY
cd -- "$(dirname -- "$0")"
sha256sum --strict --quiet -c SHA256SUMS
out=$(mktemp -d "${TMPDIR:-$HOME/.cache}/feature13-controller.XXXXXXXX")
trap 'rm -rf -- "$out"' EXIT
cc=(uv run --offline --no-project --with ziglang python -m ziglang cc -std=c11 -Wall -Wextra -Werror)
"${cc[@]}" -O2 -shared -fPIC controller.c -o "$out/control.so"
POLICY="$out/control.so" python3 -B -m unittest -v test_controller
"${cc[@]}" -target riscv32-freestanding -mcpu=generic_rv32+m+a+c -ffreestanding -Oz -c controller.c -o "$out/policy.o"
file "$out/policy.o"
python3 -B -c '
from pathlib import Path
import sys
s=Path("controller.c").read_text()
order="first = last | (next & KILL);"
assert s.count(order)==1
Path(sys.argv[1]).write_text(s.replace(order, "first = last;"))' "$out/unsafe.c"
"${cc[@]}" -I. -O2 -shared -fPIC "$out/unsafe.c" -o "$out/unsafe.so"
if POLICY="$out/unsafe.so" python3 -B -m unittest test_controller.Controls.test_disarm_precedes_falling_request_on_cancel >"$out/neg" 2>&1; then
    exit 1
fi
python3 -B -c 'from pathlib import Path; import sys; s=Path(sys.argv[1]).read_text(); assert "FAILED (failures=1)" in s and "AssertionError" in s' "$out/neg"
sha256sum --quiet --strict -c SHA256SUMS
