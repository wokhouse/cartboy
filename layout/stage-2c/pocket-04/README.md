# pocket 2c.04 · move the cart pads, not the sensor

**review b first.** the two gold pads now sit behind the output capacitor. the regulator, inductor, feedback parts and battery connector stayed put. the speaker connection sits to one side of the pads and the usb controls to the other. the front controls did not move.

[compare all three](compare.png) · [cart power](power.png) · [rear section](section.png) · [print at 100%](scale.pdf) · [open b in KiCad](Pocket.kicad_pro) · [board](Pocket.kicad_pcb) · [STEP](Pocket-2c04-review.step)

choose the placement and check the trial depth. **no routes, order, assembly or power approval.** keep the cell and heater disconnected.

[![original, a and b from the rear and front](compare.png)](compare.svg)

## the cart loop

the two ends of each connection sit on opposite faces. the first two rows measure pad centers in the board plane. they exclude the through-board connection. the last row uses the same assumed raised socket for all three, including the old board.

| distance, mm | [2c.03](../pocket-03/README.md) | a · align | b · regroup |
|---|---:|---:|---:|
| `C102.1` to `P101` out | 25.34 | 10.77 | 1.06 |
| `C102.2` to `P102` return | 24.51 | 11.30 | 1.11 |
| sum of those projections | 49.85 | 22.07 | 2.17 |
| `L101.2` to `P101` | 24.60 | 13.73 | 3.57 |
| `P102` to `U101.4` | 24.89 | 18.63 | 8.43 |
| longest `OUT` span, including feedback | 29.94 | 14.66 | 6.43 |
| both external leads, trial centerlines | 157.85 | 100.09 | 112.60 |

**a saves 12.52 mm of wire compared with b.** b cuts the two board projections by 95.6% from the original. this is not a trace-length reduction. b also leaves the local 7.36 mm `C102.2` to `U101.4` return unchanged. preserve a low-impedance return there. do not let the load share a narrow return with the feedback divider, pressure input or audio.

[![cart pad comparison with the front capacitor projected onto the rear](power.png)](power.svg)

### how much room is there?

[![simultaneous clearance samples, registered from the front](clearance.png)](clearance.svg)

the strips are test shapes, not tracks. each connects two pad centers to a shared clear rectangle. the length sums the straight segments on both faces. b was the only placement with samples for both cart legs in this search. a miss does not rule out a different path or a plane.

| b, mm | strip width | length on both faces | closest other land | gap |
|---|---:|---:|---|---:|
| cart out | 1.80 | 5.25 | `R23.2` | 0.206 |
| cart return | 1.80 | 4.69 | `RN3.1` | 0.202 |
| pack feed to `C101.1` | 1.00 | 4.96 | `C101.2` | 0.209 |
| pack return to `C101.2` | 1.50 | 8.95 | `J102.2` | 0.262 |

**watch `RN3.1` and the pack feed.** the 1.8 mm return clears the 0.20 mm test by only 0.002 mm. with a 0.25 mm gap, both cart strips fit at 1.6 mm. at 0.30 mm, both fit at 1.5 mm. the pack feed sample falls to 0.8 mm in both checks. these are not current ratings. the pack-to-game supply span still measures 38.64 mm from `J102.1` to `U2.10`.

- [search](power.py): 0.2 mm grid within ±5 mm of the rounded capacitor position. test both orientations of a 1.4 × 0.6 mm transfer window. reserve the entire window for two 0.6 mm discs at 0.8 mm pitch. no via in a component pad. try widths from 2.0 down to 0.4 mm in the listed order. take the shortest passing sample at the first width, then reserve it. order: out, return, pack feed, pack return. this is not a global optimum.
- [recheck](margins.py): use full native land rectangles, even on the same net. exclude only the two endpoints from that leg's surface test. check both faces, all holes, edges and previously reserved space. the window excludes every land. the project minimum for copper spacing is 0.16 mm. an independent read-only check reproduced all four b samples. [windows](windows.json) · [limiting gaps](margins.csv) · [larger gaps](guardband.json)
- [resistance illustration](sensitivity.json): for ideal copper at 20 °c, assume 0.00001724 Ω·mm. the b cart strips alone give 2.72 mΩ at 35 µm and 5.29 mΩ at 18 µm. the b lead model adds 5.95 mΩ at 0.326 mm² per conductor. the wire area, insulation and copper thickness are assumptions. do not use these subtotals as a loaded voltage or heating bound.
- after routing approval, measure the actual copper on each layer. include necks, plated holes, spreading, shared battery branches, loop area, wire bends, solder and socket contacts. check voltage drop and heating under simultaneous load. no physical continuity, current or temperature measurements.

## the rear carrier

[![rear and side projections, contact wire model and trial dimensions](section.png)](section.svg)

- keep the 34.50 × 56.73 mm board. the 37.50 × 61.67 mm face is a guide. the 26 mm pack guide and [10.5 mm reference cartridge](../../../references/cartridge/cartridge.md) need 36.5 mm side by side before walls. use different depths. measure z behind the rear board surface.
- assume a 6.25 mm tray height, 7.7 mm pack and 12 × 8 mm socket envelope. an axis at z = 14 overlaps the pack by 5.2 mm. z = 20.95 leaves 1.75 mm. **the socket reaches 26.95 mm behind the board**, before case walls. that is not the overall thickness. allow for cell growth, insulation, heat, plug, retention and the actual socket seat.
- trial only: 16 mm of the 61.9 mm reference sticks out. the socket ends at y = 50.5. at 12 mm exposed, the wire turn misses by 0.45 mm. 16 and 20 mm leave 3.55 and 7.55 mm. measure the actual mouthpiece and seating depth before choosing. the top extraction path clears the projected tool openings. check the real grip, seal and withdrawal path separately.
- `P101/P102` move down 20.88 and 20.55 mm in b. solder and secure leads before installing the tray. [wire study](stack.json): 1.4 mm diameter guides at z = 3.65. the closest modeled lead gap is 0.58 mm. square turns are not bend radii or wire cut lengths. neither drawing proves strain relief or clearance to a mated plug.
- **keep `U104/C109` high.** only 0.26 mm separates the vent and panel in projection. shifting the sensor with `P101` intersects the panel guide and hits `J3` and `Q1` in b. in a it hits the panel and `J3`. `D101` stays at the top. `GATE` still spans 33.18 mm. check the pressure passage, opposite vent, contamination barrier, seal and separation from speaker pressure before routing.
- the [speaker trial](https://www.sameskydevices.com/product/resource/cms-151125-078x.pdf) uses `CMS-151125-078L100A`, 15 × 11 × 2.5 mm, 8 Ω, 0.7 W nominal. its footprint uses 72.5% less case area than the prior 30 × 20 mm guide. it clears the socket by 1 mm in projection. 1 cm³ over the bare rectangle needs 6.06 mm depth before losses. that is the test volume, not a proven enclosure.
- keep `U3/J3` and both speaker leads isolated from ground. check gain and volume limits, polarity, plug height, storage for 100 ± 5 mm leads and sound outlet. the [header family](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/533/53398/533980271_sd.pdf) accepts the housing series. the speaker drawing shows another header. check the vertical fit. the speaker and pack remain external candidates, not changes to the fitted parts.

## what moved

[![all sites, local lines and movements from 2c.03](shifts.png)](shifts.svg)

[audit of all sites](audit.csv) · [body alignment](lines.csv) · [group gaps](neighbours.csv) · [locator](locator.svg) · [control fit](fit.svg) · [board views](boards.svg)

- a moves 19 sites. b moves 29. both keep the axes and orientations of the controls, ports and recovery pads. interfaces fix 33 sites, 82 follow pins or local paths and 20 allow local alignment. the two versions share a front. the bodies above `U1` now have equal gaps. `C31/C32` share the card-facing edge. `C18/C19` share an axis. the aligned row under `J2` keeps a break between circuits.
- b puts `U3` nearer `J3`, `U5` nearer the port, and `U4` closer to its clamp. `SPK_N/P` shorten by 1.43/1.77 mm. both usb clamp-to-switch spans drop from 2.85 to 2.37 mm. check actual pair matching and return continuity after routing. a has fewer moves but leaves the cart pads below the amplifier.
- [60 local pairs](pairs.csv) against `2c.03` `new_mm`: 13 shorter and 47 unchanged in each trial. no increase. the load regulator input, switch and feedback pairs stay fixed. the original crystal, service grids and board outline stay put. [additional endpoints](links.csv) · [106 shared nets](spans-all.csv) · [a data](alternative/)
- the longest pin span is not a trace length. the next table lists **every increase** relative to the original. the other shared nets did not grow. the comparison uses pad centers, not routing estimates.

| longer span | a, mm | b, mm | reason to review |
|---|---:|---:|---|
| `LED_K` | +0.092 | +0.092 | `R22` joins the ribbon row. check the backlight return. |
| `ISET` | +0.018 | +0.018 | `R112` aligns with the charge group. keep the setting resistor quiet. |
| `BUS_400` | — | +1.594 | the sense divider now sits below `U5`. protect the sense node. |
| `USB_EN_N` | — | +1.443 | moving `U5` separates the enable pins. check the default state. |
| `BUS_OK` | — | +1.078 | `R16` moves with the port logic. check powered-off isolation. |
| `AMP_ON` | — | +2.190 | `U3` trades control distance for shorter speaker connections. |
| `PCM_BCLK` | — | +2.190 | same move. check clock and return together. |
| `PCM_DATA` | — | +2.191 | same move. compare with clock. |
| `PCM_WS` | — | +2.184 | same move. keep all three signals away from the switch node. |

## gates and replay

- the 13 groups move independently. both versions keep 118 fitted parts, 17 bare contacts, 544 terminal assignments, 557 numbered lands and 128 nets. no new exceptions or ignored checks. expect 421 deliberate opens and zero tracks, vias or zones. the [20 bodies in the edge band](setbacks.csv) have the same references as before. review assembly access separately.
- the [panel and fold checks](../pocket-03/README.md) still apply. `J2` has a −0.02 mm contact-width margin. tail slack spans −0.077 to +0.923 mm. close the [electrical holds](../../../schematic/stage-2c/pocket-01/review.md), including the shared supply limit, backlight and protected pack. a placement choice does not clear them.
- print [scale.pdf](scale.pdf) at 100% and check the 50 mm bar. the step file contains the board and 118 illustration models only. it omits the carrier, cell, speaker, socket and cartridge. use the [section](section.svg) for the proposed stack.

```sh
MEASURE_STEP=1 bash layout/stage-2c/pocket-04/verify.sh
```

use `KiCad 10.0.6`, the project pcbnew and pillow interpreter, `rsvg-convert`, and the offline uv environments in the replay script. the replay checks the [pinned inputs](inputs.sha256), rebuilds both boards from `2c.03` in scratch and compares a with its hash and b byte for byte. it reruns schematic and placement checks, movement, intentional failures, spans, windows, stack and artwork. it uses the archived 3d rasters. [renders.sh](renders.sh) can remake the b rasters in a disposable copy. see the [local library license](LICENSE.md) for the inherited footprints.
