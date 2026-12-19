# route 01 · front labels

[board map](map.png) · [component index](parts.png) · [front view](face.png) · [editable project](Minimum.kicad_pro)

**review only. do not build or power this board.** [route 01](../route-01/README.md) lacks independent shutdown. keep the battery and heater disconnected.

with the usb-c port at the bottom, the two large gold pads are at the top right. the left pad is `P1` (`OUT+`, `/out`). the right pad is `P2` (`OUT-`, `/0`). each is a 2.8 × 2.5 mm surface solder pad, not a hole. the [external leads](../../../bom/stage-2a/minimum-02/external.csv) need separate strain relief. the dummy resistor belongs to the simulation, not the board.

`PACK` identifies `J2`, not the battery pin order. the seven center pads read `GND`, `3V3`, `DIO`, `CLK`, `RST`, `TX`, `RX` from top to bottom. `3V3` is a monitor point, not a supply input. `LEVEL` selects a level while idle. it does not start output.

only the white front labels change. the colored outlines, leader lines and reference markers appear only in the drawings. run `python3 -B verify.py` from this directory with KiCad 10 available. the check compares the project with the frozen route and runs design checks on a temporary copy.
