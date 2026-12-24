#!/usr/bin/env bash
set -euo pipefail
layers=F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,Edge.Cuts,F.Silkscreen,B.Silkscreen
kicad-cli pcb export gerbers --layers "$layers" -o films/ Pocket.kicad_pcb >/dev/null
kicad-cli pcb export svg -l "$layers" --mode-multi --page-size-mode 2 --exclude-drawing-sheet -o svg Pocket.kicad_pcb >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --excellon-units mm --drill-origin absolute -o drills/ Pocket.kicad_pcb >/dev/null
kicad-cli pcb export pos --side both --units mm --format csv -o included.csv Pocket.kicad_pcb >/dev/null
kicad-cli sch export netlist --format kicadxml -o map.xml Pocket.kicad_sch