#!/usr/bin/env bash
# Start with a clean scratch copy. No order, upload or release target.
set -euo pipefail
cd "$(dirname "$0")"
if [[ ${PYTHONOPTIMIZE:-0} != 0 ]]; then printf 'do not strip check assertions\n' >&2; exit 2; fi
bun install --offline --ignore-scripts --frozen-lockfile --no-progress
python3 -B netlist.py
python3 -B test.py
python3 -B pincheck.py
python3 -B envelopes.py
mkdir -p review
python3 -B boundary.py
python3 -B interval.py
python3 -B source-joints.py >review/source-joints.txt
python3 -B renewal.py
python3 -B windows.py
python3 -B restart.py
python3 -B consensus.py
python3 -B votes.py
python3 -B graph.py
python3 -B stops.py
python3 -B packages.py
python3 -B sensitivity.py >review/sensitivity.txt
python3 -B charge.py
if [[ ${1:-} == --reroute ]]; then
  uv run --offline --no-project --with ziglang python -B -m ziglang cc -O3 route.c -o route -lm
  python3 -B route.py
fi
python3 -B local.py
work=$PWD
mkdir -p .offline/tmp
bwrap --die-with-parent --unshare-net --ro-bind / / --dev /dev --proc /proc --bind "$work" "$work" --chdir "$work" -- env -i PATH="$PATH" HOME="$work/.offline" TMPDIR="$work/.offline/tmp" BUN_INSTALL_CACHE_DIR="$work/.offline" TSCI_TELEMETRY_DISABLED=1 bash -ec '
  bun run typecheck
  bun node_modules/.bin/tsci build cart.board.tsx > build.log 2>&1
'

printf '%s  %s\n' '9b62bb50072f29edfaa48ef206156a928f186e6e5aa2e470e6089be20302bb1d' routes.json | sha256sum --strict -c -
python3 -B review.py
/usr/bin/python3 -B footprints.py
(cd review
 kicad-cli pcb drc --refill-zones --save-board --format json --all-track-errors --exit-code-violations -o drc.json cart.kicad_pcb
 kicad-cli pcb drc --format json --all-track-errors --exit-code-violations -o reopen.json cart.kicad_pcb
 kicad-cli pcb drc --severity-all --format json --all-track-errors --exit-code-violations -o all.json cart.kicad_pcb)
python3 -B check-review.py
bash plot.sh
python3 -B assembly.py
uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B readback.py
uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B test_copper.py
uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B process.py