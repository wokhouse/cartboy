#!/usr/bin/env bash
# KiCad may save preferences beside the input. Never run it on either source directory.
set -euo pipefail
unset PYTHONPATH PYTHONOPTIMIZE
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cd -- "$here/../../.." && pwd -P)
cd "$here"
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "${TMPDIR:-$HOME/.hermes/cache/scratch}/pocket-2c.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
cd "$root"
sha256sum --strict --quiet -c "$here/inputs.sha256"
while read -r digest target; do
    (cd "$(dirname -- "$target")" && sha256sum --strict --quiet -c SHA256SUMS)
done < "$here/inputs.sha256"

game=layout/stage-2b/pocket-02
vape=layout/stage-2a/vape-14
card=schematic/stage-2c/pocket-01
mkdir -p "$work"/{game,control,live}
for pair in "$game:game" "$vape:control" "$card:live"; do
    (cd "${pair%:*}" && cp -R -- *.kicad_sch *.kicad_pro *.kicad_sym *-lib-table *.pretty "$work/${pair#*:}/")
done
cd "$work"
for key in game/Pocket:po control/Minimum:va live/Pocket:combo; do
    kicad-cli sch export netlist --format kicadxml -o "${key#*:}.xml" "${key%:*}.kicad_sch"
done
kicad-cli sch erc --severity-all --format json --exit-code-violations -o erc.json live/Pocket.kicad_sch
fields=Reference,Value,Footprint,MPN,CandidateCode,QUANTITY,DNP
kicad-cli sch export bom --fields "$fields" --labels "$fields" -o native.csv live/Pocket.kicad_sch
kicad-cli sch export pdf -o proof.pdf live/Pocket.kicad_sch
cd "$here"
export NET_XML="$work/combo.xml"
python3 -B audit.py "$work"
python3 -B -m unittest discover -q
python3 -B screens.py
"${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}" -B lands.py
uv run --no-project --offline --with pymupdf python -B pages.py "$work/proof.pdf"
sha256sum --strict --quiet -c SHA256SUMS
printf '%s\n' 'Pocket 2c.01: disconnected schematic review only. No layout or build approval.'
