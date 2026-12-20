# vape 14 · standalone pcb

[KiCad project](Minimum.kicad_pro) · [board](Minimum.kicad_pcb) · [schematic](Minimum.kicad_sch) · [pdf](Minimum.pdf) · [36 parts](../../../bom/stage-2a/vape-14/parts.csv) · [functions and limits](../../../bom/stage-2a/vape-14/DESIGN_SPEC.md)

The board measures 36 × 44 × 1.6 mm. All 36 parts sit on the front. Four copper layers carry 45 nets. The game board stays separate.

Review only. Do not order, assemble or power this revision. Keep the battery and heater disconnected. The controller has no independent timeout on this circuit.

[![Front view with USB at the bottom](face.png)](face.png)

[Placement map](floorplan.png) · [copper layers](layers.png) · [coordinates](locator.csv) · [measurements](measurements.json)

`J2` assigns positive, thermistor and return to pins 1, 2 and 3. `P1` and `P2` are bare lands for the external socket. `P2` connects directly to ground. The airflow opening sits under `U4`. The render uses illustrative bodies, including a proxy for `Q1`.

| Pad | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Signal | Ground | 3.3 V monitor | DIO | CLK | Reset | TX | RX |

The last two pads reserve the serial link. The board has no fitted peer connector. Pad 2 is not a power input.

Run `bash layout/stage-2a/vape-14/verify.sh` from the checkout. The checks use KiCad 10.0.6, its Python bindings, libngspice, and offline `uv` packages `ziglang`, `pymupdf` and `shapely==2.2.0`.

The check compares 204 numbered terminals against the drilled copper before and after a new fill. It counts the two unnumbered connector anchors separately. The three unplated holes miss the 0.25 mm project target for paste clearance. The gaps are 0.22593 mm at the sensor and 0.23018 mm at each USB locator. The USB body projects 0.50 mm beyond the edge. These are assembly questions, not routing errors.
