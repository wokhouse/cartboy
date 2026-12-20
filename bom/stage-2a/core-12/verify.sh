#!/usr/bin/env bash
# No device, network, regeneration in place, or order output.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
cd -- "$(dirname -- "$0")"
sha256sum --strict --quiet -c SHA256SUMS
(cd ../../.. && sha256sum --strict --quiet -c bom/stage-2a/core-12/{inputs.sha256,CHECK_CORE})
python3 -B -m unittest discover -v
python3 -B report.py
sha256sum --strict --quiet -c SHA256SUMS
