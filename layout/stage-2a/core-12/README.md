# 2a · core 12 | routed board for review

[KiCad project](Minimum.kicad_pro) · [PCB](Minimum.kicad_pcb) · [Editable circuit](Minimum.kicad_sch) · [PDF](Minimum.pdf) · [Parts and limits](../../../bom/stage-2a/core-12/DESIGN_SPEC.md) · [Unsent questions](factory-questions.md)

This four-layer board measures 50 × 44 × 1.6 mm. It has 62 front parts and nine bare contacts. Keep the battery and heater disconnected. Do not order, assemble or apply power. The [electrical handoff](../../../bom/stage-2a/core-12/DESIGN_SPEC.md#what-blocks-use) shows why the two stop commands do not establish independent protection.

[![Component side with the USB inlet at the bottom](face.png)](face.png)

[Floor plan](floorplan.png) · [Copper](layers.png) · [Coordinates](locator.csv) · [Measurements](measurements.json) · [Review films](review-films/)

## Read the board

`J2` is the pack connector. The board assigns positive, thermistor and return to pins 1, 2 and 3. This does not identify the mating harness. `P1` follows `R22`. `P2` returns only through `R32`. A common fixture ground at `P2` would bypass the shunt. The bodies in the render illustrate placement. They do not establish mechanical fit.

| Top to bottom | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Contact | GND | 3V3 monitor | DIO | CLK | RST | TX | RX |

`TP02` is not a power input. The game link has no fitted connector. Only the controller can request regulation. The sensor bore and both lead contacts need an external mechanical assembly.

## Read the checks

The board has 67 connected nets and 12 intentional open pins. KiCad checks 338 numbered terminals. The copper check subtracts drilled holes before joining plated surfaces. It also checks two unnumbered connector tabs. It rejects a cut in the `P2` return and a bridge across `R32`.

Both inner layers carry ground. The front carries the switched load path. The PCB has 251 vias, four plated shell slots and three unplated holes. Ground covers 89.149% of each inner layer. It covers the modeled bodies of both converters, the charger, the load switch and both inductors. These checks do not rate current, noise or temperature.

`U1` requires [Standard assembly](https://jlcpcb.com/partdetail/C2073319). The board needs a panel decision. The [factory setback rule](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service) uses 2.5 mm. The smallest non-port body setback is 2.64 mm at `R12`. Only `J1` projects beyond the edge, by 0.50 mm. All three unplated holes miss the project’s 0.25 mm paste clearance. The actual gaps are 0.22593 mm at the sensor and 0.23018 mm at each inlet locator. Keep these exceptions open.

Run `bash layout/stage-2a/core-12/verify.sh` in the checkout. Use KiCad 10.0.6 with its Python bindings, libngspice, `uv`, cached PyMuPDF and Shapely 2.2.0. The script compares the saved layout with a fresh copper fill in scratch. It checks the circuit, pin names, all four copper layers, both stencil faces, component positions and the 13 flat films. No production archive or assembly upload accompanies the project.
