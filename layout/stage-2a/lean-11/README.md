# 11c | standalone board for engineering review

[Open in KiCad](Minimum.kicad_pro) · [circuit](Minimum.pdf) · [editable schematic](Minimum.kicad_sch) · [PCB](Minimum.kicad_pcb) · [electrical decisions](../../../bom/stage-2a/lean-11/DESIGN_SPEC.md) · [factory questions](factory-questions.md)

Use layout 11c and schematic 11b together. This layout changes placement and copper only. Do not order it or apply power. Keep the pouch and heater disconnected. This project pairs one circuit with one routed board. Do not use the 08E pin map or the 09 host policy.

[![component side, USB at bottom](face.png)](face.png)

## 7–8. Placement and routing

[Site coordinates](locator.csv) · [floor plan](floorplan.png) · [copper](layers.png) · [measurements](measurements.json)

The 50 × 44 × 1.6 mm board retains the four-layer outline and one assembly face. The 86 fitted parts exclude two lead pads and seven service contacts. Read the service contacts from top to bottom with USB at the bottom.

| printed number | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| function | GND | 3V3 monitor | DIO | CLK | RST | TX | RX |

`TP02` is not a power input. `P2` returns through `R32`, not directly to ground. The battery connector requires a custom harness. Its pin order is positive, thermistor, negative on the board. Check the actual mating cavities and cable before any connection. The socket, seal and air path are external.

## 9. Factory decisions before payment

The [factory rule](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service) calls for 2.5 mm between each body and the board edge. On 11b, 17 modeled bodies missed that distance. On 11c, 85 of 86 clear it. The smallest non-port distance is 2.62 mm at `R19`. `J1` alone overhangs the edge. These are nominal body rectangles, not tolerance limits.

- [Standard assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities): `U1` ([C2073319](https://jlcpcb.com/partdetail/C2073319)) rules out Economic in the catalog. The Standard minimum is 70 × 70 mm. The single board misses both dimensions. [JLCPCB adds rails](https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq) to meet this limit. Request a panel and separation drawing. No panel or pricing approval exists.
- `U4`: the [listing](https://jlcpcb.com/partdetail/C49230424) says wave soldering. The [maker](https://datasheet.lcsc.com/datasheet/pdf/745269f49c5725cb4dfd7ab62a151d89.pdf?productCode=C49230424) shows an air bore and reflow stencil. Pin 1 follows page 4, open, pending clarification of page 3. The stencil has four annular sectors, 0.20 mm webs and 78.03% nominal coverage. Radial registration allowance is about 1 µm. Check the reel, pickup, vent, profile and factory stencil. Do not substitute hand fitting.
- `J1`: the [HRO drawing](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf?productCode=C165948) dated 2020-12-08 controls the footprint. The 1.14 mm tails sit 0.03 mm farther inboard than nominal. Check the stack of tolerances, including the locators. The plug shell projects 0.50 mm beyond the edge. Four 0.60 mm plated slots have no stencil paste. The 1.01 mm stakes stop inside the board. Require a solder-fill and inspection method.
- `U1/U5`: the narrow lands have 0.25 mm copper and 0.20 mm paste. `U5` has 0.15 mm nominal clearance at 0.40 mm pitch. This equals the [published minimum](https://jlcpcb.com/capabilities/pcb-capabilities) with no extra margin. Check copper, mask, stencil and exposed-pad inspection together.
- Three unplated holes miss the 0.25 mm project screen for paste clearance. `J1` has 0.23018 mm at both locators. `U4` has 0.22593 mm at the bore and 0.225 mm to ring copper. The checker preserves all three misses. Factory tolerances or a footprint revision must resolve them. No waiver applies.

## 10. Copper and drawings

The [four copper plots](layers.png) include drilled openings. The two inner ground planes each cover 86.754% of the board. Both cover `U1/U5/U6/U7/L1/L2`. This is not redundant routing. The [check](review.py) finds 80 ground terminals with only one local plated connection. It also detects an injected open at `P2` and a bridge across `R32`.

Independent readback found no main-path open or shunt bypass. The pack trunk uses 1.22 mm copper with a 0.60 mm connector exit. Both sides of `U7` use two 0.30 mm fingers. The `U1.5` switch exit narrows to 0.25 mm for about 0.111 mm beyond its land. `L1` feeds `R22` on the front. `P2` uses 1.40 mm copper to the shunt. Four return branches reach separate plated holes. Check finished widths, copper and plating minima, heat rise, ground offset and current sharing before load qualification.

## 11–12. Review package

[Inventory](../../../bom/stage-2a/lean-11/parts.csv) · [schematic export](../../../bom/stage-2a/lean-11/schematic-parts.csv) · [dated prices](../../../bom/stage-2a/lean-11/prices.csv) · [flat review films](review-films/) · [checksums](SHA256SUMS)

The December 19, 2026 catalog checks ran from 21:47 to 21:51 PT. Both stock readings covered the modeled quantities for all 40 codes. This does not reserve stock or establish assembly compatibility. The two open factory interfaces require actual process decisions. Send the [questions](factory-questions.md) only after approval. No upload archive, machine placement file or release accompanies this board.

Run `bash layout/stage-2a/lean-11/verify.sh` from the repository root. It needs KiCad 10.0.6, its Python bindings, `libngspice`, `uv`, cached PyMuPDF and Shapely 2.2.0. It checks the saved circuit, PDF and placement export in scratch. It also compares the drilled copper before and after a fresh fill. The 11 Gerbers and two Excellon files must match regenerated plots except for clock records. The checker compares drill diameters, slot lengths and centers with the IPC export.

Passing this command proves that the saved review reproduces. It does not clear the factory questions or qualify interruption energy. The [electrical handoff](../../../bom/stage-2a/lean-11/DESIGN_SPEC.md) lists the remaining measurements. Firmware and bench work are separate phases.