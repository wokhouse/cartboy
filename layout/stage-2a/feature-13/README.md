# 2a · feature 13 | routed review board

[Project](Minimum.kicad_pro) · [Schematic](Minimum.kicad_sch) · [PDF](Minimum.pdf) · [Board](Minimum.kicad_pcb) · [Electrical checks and holds](../../../bom/stage-2a/feature-13/DESIGN_SPEC.md)

Review only. Do not order, assemble or apply power. Keep the cell and heater disconnected. A shared latch failure can defeat both stop commands. The controller code is not a flash image.

[![Component side, USB at bottom](face.png)](face.png)

[Floor plan](floorplan.png) · [Copper](layers.png) · [Coordinates](locator.csv) · [Measurements](measurements.json) · [Review films](review-films/) · [Unsent questions](factory-questions.md)

The 50 × 44 × 1.6 mm board has four layers. It has 80 front parts and nine bare contacts. `J2` assigns positive, thermistor and return to pins 1–3. This does not identify the mating harness. `P1` follows `R22`. `P2` returns through `R32`, not directly to ground. The render uses illustrative bodies. Do not infer lead count or fit from the models.

| Top to bottom | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Contact | GND | 3V3 monitor | DIO | CLK | RST | TX | RX |

`TP02` is not a power input. Keep the serial pads open. The board has no fitted game interface.

Run `bash layout/stage-2a/feature-13/verify.sh` from the project root. Use KiCad 10.0.6 with Python bindings, libngspice and the cached uv packages in the scripts. The checks compare the numbered schematic, parts, placement, stored copper and a fresh fill. They inject a cut and a shunt bypass. Both inner ground layers cover 85.614% after drilling. All 85 multi-terminal nets route. The 16 intentional opens do not count as routes.

The sensor and two USB locators miss the 0.25 mm paste clearance screen. The USB shell projects 0.50 mm past the outline. `C2073319` needs Standard assembly. The factory lists the pressure sensor for wave solder, not the required reflow. Neither the plots nor the catalog resolve those conflicts. Keep this set separate from core 12 and 11c.
