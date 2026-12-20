#!/usr/bin/env bash
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
cd -- "$(dirname -- "$0")"
sha256sum --strict --quiet -c SHA256SUMS
python3 -B -m unittest discover -v
python3 -B report.py
sha256sum --strict --quiet -c SHA256SUMS
