#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
check() {
    sha256sum --strict --quiet -c SHA256SUMS
    sha256sum --strict --quiet -c inputs.sha256
    (cd ../minimum-01 && sha256sum --strict --quiet -c SHA256SUMS)
}
check
python3 -B -m unittest -q
python3 -B replay.py
check
printf '%s\n' 'minimum-03: input, package and report digests match before and after simulation.'
