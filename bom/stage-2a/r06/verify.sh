#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
verify() {
  sha256sum --strict --quiet -c SHA256SUMS
  sha256sum --strict --quiet -c inputs.sha256
  for rev in r02 r03 r04 r05; do
    (cd "../$rev" && sha256sum --strict --quiet -c SHA256SUMS && sha256sum --strict --quiet -c inputs.sha256)
  done
  (cd ../r04 && sha256sum --strict --quiet -c comparison.sha256)
}
verify
python3 -B -m unittest -q
python3 -B audit.py
verify
printf '%s\n' 'r02–r06 manifests and inputs verified before and after replay.'
