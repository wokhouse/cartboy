#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
sha256sum --strict --quiet -c SHA256SUMS
python3 -B -m unittest -q
python3 -B reports.py
sha256sum --strict --quiet -c SHA256SUMS
printf '%s\n' 'input and output digests matched before and after replay.'
