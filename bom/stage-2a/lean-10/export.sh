#!/usr/bin/env bash
# One input: a prepared disposable KiCad project. Only export review documents.
set -euo pipefail
cd -- "${1:?pass a scratch project}"
kicad-cli sch erc --format json --severity-all --exit-code-violations -o erc.json Minimum.kicad_sch
kicad-cli sch export netlist --format kicadxml -o pins.xml Minimum.kicad_sch
fields=Reference,Value,Footprint,MPN,CandidateCode,QUANTITY,DNP,ModelRef,Status
kicad-cli sch export bom --fields "$fields" --labels "$fields" -o fitted.csv Minimum.kicad_sch
kicad-cli sch export pdf --exclude-pdf-metadata -o Minimum.pdf Minimum.kicad_sch
