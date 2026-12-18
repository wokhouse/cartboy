set -eu
cd review
mkdir -p film
kicad-cli pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,Edge.Cuts --check-zones -o film/ cart.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-units mm --excellon-separate-th --generate-report --report-path drill-report.txt -o film/ cart.kicad_pcb
kicad-cli pcb export pos --format csv --units mm --side front --exclude-dnp -o placement-kicad.csv cart.kicad_pcb
