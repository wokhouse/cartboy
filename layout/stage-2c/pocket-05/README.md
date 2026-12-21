# pocket 2c.05 · shorter face, south ribbon

**placement review only.** keep the matched bezel as the target. do not freeze the slot or route until the actual ribbon profile and connector agree. keep [2c.04b](../pocket-04/README.md) as the uncut fallback. keep the battery and heater disconnected.

[front comparison](look.png) · [board comparison](compare.png) · [find a part](locator.svg) · [print at 100%](scale.pdf) · [KiCad](Pocket.kicad_pro) · [board](Pocket.kicad_pcb) · [STEP](Pocket-2c05-review.step)

[![before and after](look.png)](look.svg)

## what changed

- the lit area has a **4.88 mm** border on the top and both sides. the square dark mask has a **2.99 mm** border. the physical module starts 3.43 mm from the case top. the mask hides the longer lower lip. [face and controls](fit.png)
- the trial face shrinks from 37.50 × 61.67 to **37.50 × 59.77 mm**. this removes 1.90 mm of height. the outside board remains 34.50 × 56.73 mm. the trial socket still reaches 26.95 mm behind it, before walls. the device did not get thinner.
- coordinates use the board front, x right, y down, origin at the upper left. the rear views mirror x. the case starts at (−1.50, −1.50). the display starts at (1.49, 1.93). the first active corner is (3.38, 3.38). the top light needs a bent optical path under the panel to (2.4, −0.005). its optical performance remains open.
- `J2` faces south. `U103` and two capacitors move to the rear to clear the opening. `U104` sits below the slot. the pack connector moves down 6.88 mm. the game supply moves up as a group. the rear input bank and `R5` share a vertical axis direction. `R111/R112` run horizontally. each signal end is closer to its chip. keep `C114` perpendicular for clearance. turning `C20` in the earlier trial lengthened its return.
- [73 of 135 sites move](moves.csv), nine change sides. all switches, usb, card and the processor bypass capacitors stay in place. `R3` moves clear of `C102`. all 13 [groups](dimensions.csv) remain movable. [front and rear](boards.png) · [coordinates](groups.csv) · [access](access.csv)

## resolve the ribbon before routing

[![fold section](section.png)](section.svg)

**first check:** get the full tail outline or measure the untrimmed tail of `ER-TFT1.54-3`. record both edges, thickness, taped joints and bend restrictions, particularly 4.32–10.15 mm from the panel end. the seated section alone samples a shorter band. the entire distal tip and shoulders must pass during installation. the drawing says not to scale. do not size a slot from the fingers alone.

1. **opening.** the old orientation would leave just 0.35 mm above the module at the requested active border. the new trial uses an actual rounded `Edge.Cuts` slot from x 7.65 to 29.10, y 36.85 to 38.65. the ends have radius 0.90. the straight span is x 8.55–28.20. centered on x 17.25, 17.40 mm fits between the straight ends. the 15.50 mm tip has 0.95 mm per side in that band. a centered 25 mm shoulder would exceed it by 7.60 mm. the real shoulder width and offset here are unknown. assess strength and the two 7.65 and 5.40 mm side bridges under connector, grip and button loads.
2. **contacts.** one untwisted return presents the conductors toward the board. `J2` stays on the rear and turns 180°. pins 1 through 30 run from x 24.50 to 10.00 at y 15.70, with 0.50 mm pitch. check the actual face, stop depth, actuator travel and pin-one mark. the [panel, p. 6](https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf) specifies 0.30 mm fingers. this misses the [FH12 printed-flex recommendation, pp. 4, 10, 15](https://datasheet.lcsc.com/datasheet/pdf/b87be22e0cecc59ab77d96f3dce601d5.pdf?productCode=C597981) of 0.35 ± 0.03 mm by 0.02 mm. the native land is 0.30 × 1.30 mm. its unreduced paste opening is 0.02 mm wider than the 0.25 ± 0.03 mm stencil recommendation. do not change the footprint or order to resolve this on assumption. the tip thickness has 0.02 mm margin with the ±0.03 callout but none at ±0.05. check stiffener thickness and length separately.
3. **seated model.** [64 corner cases](fold.json) use 27.95 ± 0.30 mm as flexible developed length, root y 35.65 ± 0.10 and seat 3.25 ± 0.20. trial values: rear entry height 0.85 ± 0.05, mouth y 22.085 ± 0.05 and board 1.60 ± 0.05. the centerline model uses 1.50 radii, a 5 mm straight tip, 4 mm ramp run, 2.70 mm rear height and 0.33 mm thickness gauge. the slot crossing ranges from y 37.369 to 38.094. minimum rim gap is 0.354. minimum straight at the panel is only 0.219. no maker bend permission is implicit. the low display seat leaves 0.55 mm over the model of `C102` before installation tolerance.
4. **assembly matters.** 3.50 mm of exposed contacts does not specify insertion travel. a 3.50 mm trial with the panel already fixed misses the slot by 0.996 mm. the first placement also put `C26` 0.53 mm inside the horizontal approach. the revised placement turns the audio cell and `RN113`. in a second calculation the loose panel stands higher by the remaining insertion distance. 15 stroke positions per corner give 960 sections. the smallest sampled gap is 0.163 mm at `U3`. this does not check continuous motion, latch swing, tool access, strain, threading or assembly order. check those with the exact parts before adopting the cut. [method](flex.py)

## power and pressure

[![projected pin distances](power.png)](power.svg)

| contact span in mm | 2c.04b | 2c.05 |
|---|---:|---:|
| pack to game `J102.1 → U2.10` | 38.64 | 17.11 |
| game ground `J102.3 → U2.2` | 38.08 | 16.28 |
| pack to charger `J102.1 → U105.2` | 26.25 | 20.84 |
| usb to charger `J4.2 → U105.10` | 7.30 | 8.60 |
| pressure to controller `U104.2 → U103.20` | 30.68 | 10.20 |
| pack to cart input `J102.1 → C101.1` | 4.61 | 4.76 |
| cart input ground `J102.3 → C101.2` | 5.45 | 7.10 |
| cart out `C102.1 → P101.1` | 1.06 | 1.94 |
| cart return `C102.2 → P102.1` | 1.11 | 2.59 |

these are pin centers in projection. **no routed lengths yet.** four of the [60 local pairs](pairs.csv) shorten and 56 stay equal. across [106 shared nets](changes.csv), 40 longest spans shrink, 36 stay equal and 30 grow. `REG_EN` grows from 18.73 to 41.08 mm. `LED_K` grows from 2.71 to 19.69. check both and the controller interface during routing review. `L2` now projects under the processor area. check switching noise, plane continuity and coupling to logic before keeping it there.

**slot tradeoff:** 29 nets have pads on both sides of the opening in y. the direct usb input, charger-to-pack and pressure-bias chords intersect the opening. actual copper and its return must detour. keep the sensor and feedback away from switching currents. [additional pin comparisons and slot flags](links.csv) · [all spans](spans.csv)

- the [four simultaneous placement samples](margins.csv) reserve two 2.0 mm cart strips with a combined 9.14 mm of surface length. 2c.04b sampled 1.8 mm and 9.94 mm. the projections to the pads grew although the sampled surface sum shrank. the new pack feed fits 1.8 mm but its return sample narrows to **1.0 mm**, then 0.8 at a 0.25 mm test gap. the closest ordinary gap is 0.210 mm at `C29.2`, just 0.010 above this test. [larger gaps](guardband.json)
- [method](power.py): try a 0.20 mm grid within ±5 mm of each rounded capacitor position. check the full 1.4 × 0.6 transfer window and round strip ends against both faces, holes, edges and prior reservations. exclude only the selected surface endpoints. use native pad bounds even for other lands on the same net. no claim of optimality. [separate recheck](margins.py)
- [game branch](inner.json): two 2 mm clearance strips from the pack windows to `C18.1` and `C19.2` need different internal layers. the model uses `In2.Cu` for pack and `In1.Cu` for ground. their projections cross. this is a test of room, not a split plane or a routing prescription. check the common pack necks, via barrels, connector and current sharing before using these widths. [test](corridor.py)

## rear space and access

[![carrier](carrier.png)](carrier.svg)

- the nominal 16 mm exposure leaves 1.65 mm beyond the lower wire turn. 12 mm exposure misses by 2.35 mm. the 20.95 mm axis leaves 1.75 mm between the pack and [reference cart](../../../references/cartridge/cartridge.md). the assumed socket needs another 6 mm behind the axis. check actual mouthpiece, sleeve retention, plug, insulation and cell growth. keep loads off the pouch.
- the [two lead studies](stack.json) use a 1.4 mm diameter gauge, not an electrical specification. diagonal travel totals 122.37 mm instead of 140.27 mm with the flat run. that is still **9.77 mm longer** than the previous 112.60 mm model. the trial leaves just 0.30 mm at the tray and socket turn. allow real bend radii, solder, restraints, exit tolerances and service slack. these are not cut lengths.
- the sensor bore is at (14.50, 41.70). the front vent guide clears the moving cross by 0.58 mm. the rear air guide clears `RN104` by only 0.095 mm. the reserved riser ends 1.0 mm short of the socket depth envelope. do not infer a working pressure seal. separate the reference vent and pressure path from the speaker, contaminants and leads. check airflow and the actual sensor footprint before fixing the case.
- the two tool holes remain on the rear. the service pads require access before installing the tray or speaker. the 11 × 15 mm speaker guide does not settle the sound cavity or wire storage. 23 modeled bodies lie inside 2.5 mm of an outer edge and 13 inside 2.5 mm of the slot, 34 unique. review assembly clearances. [edge table](setbacks.csv) · [checks](measures.json)

## verification and boundaries

the two independent desk checks used an initial placement and then board `c9f771ee…`. they found the `C26` interference and the missing explicit inner-layer assignment. the follow-ups reproduced the 960 conditional sections and checked the separate layers and reproduced the power clearance samples. neither established fit, current capacity or release.

```sh
MEASURE_STEP=1 bash layout/stage-2c/pocket-05/verify.sh
```

[replay](verify.sh) checks the [pinned inputs](inputs.sha256), rebuilds from `d140df9` in scratch, and compares the board byte for byte. it checks all 118 named illustration solids plus the board and slot. use KiCad 10.0.6, the local kicad-mcp environment, rsvg-convert and the offline uv environments in the script. it reuses the saved native rasters. [renders.sh](renders.sh) regenerates them in a disposable copy. the step model excludes the panel, leads, carrier and case.

unchanged [electrical holds](../../../schematic/stage-2c/pocket-01/review.md) include the shared panel supply, backlight, charging, protected pack and service procedure. the board keeps 118 fitted sites and 17 bare contacts, 544 terminal assignments, 557 numbered lands, 128 nets and 421 intentional opens. no tracks, vias or zones. no firmware, orders, assembly or power.

source snapshots, sha256: panel `eadd8e012b1b193edccc25c79bf111ef9dcfaee5eb19731df2be8c236a8ed876`. connector `ed14d17173fac1340292e511e9ad725c3e0240441751d8031f894178b1c65f99`. use the linked drawings and the physical lot for fit decisions.
