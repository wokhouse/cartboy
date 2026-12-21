# Pocket 2c.10 · J2 fit trial

[Board](../pocket-10/Pocket.kicad_pro) · [front](../pocket-10/front.png) · [back](../pocket-10/back.png) · [placement review](join.png) · [flat-sample gauge, US Letter](gauge.pdf)

**Use the Hong Cheng socket for the next fit check. Hold the cut and order.** The new socket accepts the nominal 0.30 mm printed fingers on paper. We do not yet know if the wider part of the panel ribbon goes through the board. The two questions are independent. [2c.09](../check-09/README.md) remains intact. This trial replaces J2, not the panel. It adds no components.

## What would settle it

Get an untrimmed `ER-TFT1.54-3` sample or the manufacturer's dimensioned unfolded outline. A square-on photo of each side alongside a scale in the same plane can decide an obvious interference. Use calibrated measurements for close calls. Leave the panel loose, flat and unpowered. **Do not cut the flex or try to pull the shoulder through.**

1. With the display face up, register the **midpoint of contacts 1 and 30**, not the midpoint of the glass. Record any lateral offset of the root relative to both. Measure the maximum reach toward pin 30 (left) and pin 1 (right) separately, plus thickness, tape, the backlight joints and the transitions into the stiffener. Trace the full tail, especially **4.48–10.30 mm** from the root. Print the [gauge](gauge.pdf) at 100% and check both 50 mm scales. Ink lines are an optical aid, not a precision gauge or cut pattern.
2. For a 0.35 mm thick strip centered on the row, the sampled rectangular passage leaves **9.31 mm left and 11.56 mm right**, before registration and fabrication allowances. This is not a symmetric 20.87 mm slot. The simple check `python3 passage.py LEFT RIGHT THICKNESS SIDE_BUDGET --y-budget Y_BUDGET` takes positive extents and full thickness in mm. Budget the measured uncertainty, edge routing and alignment errors. It tests a perpendicular strip over a conservative y range, not a 3D assembly. A fail stops this approach, not every possible alternate fold. A pass still needs the true tail profile, bend limits, latch and lead checks.
3. Ask for qualification of the cable width, registration, stiffener, plating, as-mounted entry, actual travel, backlight polarity and allowable static bends. Use the revised [unsent questions](questions.md), not the former Hirose-specific request. A board-free sample cannot establish assembly reliability. Only after those checks, and with separate authorization, test the exact socket in an unpowered fixture before installing the tray or leads. Verify square engagement, 1 through 30, lock operation, contact continuity, 28 to A and 29 to K, withdrawal and no preload. The panel names 29 LEDA but describes a cathode. Do not power it to guess.

## Why substitute the connector

[EastRising preliminary rev. 1 pp. 4, 6–8, 15–17](https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf) and [HC-FPC-0.5-30P-FH20, rev. A, sheet 1](https://jlcpcb.com/partdetail/C19273934) are the controlling comparisons. Read the latter's **30 row** (A 14.50, B 15.56, C 19.40), cable drawing, PCB pattern and section A–A separately. The housing illustration is generic. Board coordinates are mm from the front top left, y down, x right. Viewed from behind, x is mirrored. With one untwisted south return, the contacts face the board. Pad 1 is at x 24.50, pad 30 at x 10.00. The pin-one mark denotes the panel signal assignment, not an inference from the number molded on a stock photo.

| Check, mm | Panel | HC trial | Decision |
|---|---:|---:|---|
| Pitch / outside centers | 0.50 / 14.50 | 0.50 / 14.50 | Nominal match. Confirm registration. |
| Finger width | 0.30 | 0.30 | Matches the shared cable drawing; confirm the specific printed tail. |
| Tip width | 15.50, tolerance missing | (B − 0.10) ± 0.05 = 15.41–15.51 | Just 0.01 to the upper recommendation. Not a guaranteed fit. |
| Thickness | 0.30 ± 0.03, side view ± 0.05 | 0.30 ± 0.03 | Tight callout consumes the interval. Wider one exceeds it. |
| Exposed / reinforced | 3.50 / 5.00 | ≥3.50 / ≥4.00 | Zero nominal exposure margin. Verify adhesive and corners. |

- The [FH12 sheet 3](https://datasheet.lcsc.com/datasheet/pdf/6c2d055cd67c74c7a37cf55f5d6ed38e.pdf?productCode=C506793) recommends 0.35 ± 0.03 for printed flex. The panel misses the low end by 0.02. Its flat-cable row and the corrected 2c.08 stencil do not fix that.
- The display page links [ER-CON30HB-1](https://www.buydisplay.com/download/connector/ER-CON30HB-1.pdf), but that drawing shows a 4 mm exposed contact and 6 mm backing. No exact JLC assembly search hit. XKB X05A20L30T also calls out 6 mm backing. Neither is an automatic substitution.
- [JLC snapshot](C19273934.json): C19273934 matched by MPN, exact search, detail and part page, 3,437 in all three stock fields, SMT, Economic and Standard. Not reserved or quoted. Source PDFs checked by SHA-256: `dff7ab61f5a8fc5ce2e6097dedbbfdf617b1c6dad349befb5bf48e8209ef783e` HC, `eadd8e012b1b193edccc25c79bf111ef9dcfaee5eb19731df2be8c236a8ed876` display, `e595a0db4edb06d1800aaa92e0f04cef7d722c97703a3d83277b8f570f613afd` EastRising connector. See [prior source notes](../check-08/evidence/02-display.md) for Hirose and photo limitations. No new lot price or order package.

## Board changes

The project-local [footprint](../pocket-10/Pocket.pretty/HC_FPC_0.5_30P_FH20.kicad_mod), [display sheet](../pocket-10/Media.kicad_sch), [parts](../pocket-10/parts.csv) and routed board agree. The assembly origin represents the estimated tip stop, **not a pickup point**. New row y 16.835, +0.100. From the land edge: `16.835 − 0.75 + 1.20 + (6.00 − 0.85) − 3.50 = 18.935`, +0.350 over the FH12 reference. This is an interpretation of the dimension chain, not a guaranteed stop. Confirm it with a part. The [illustrative STEP](model.py) is a block envelope, not vendor tooling or actuator sweep data.

- HC calls for 0.35 ± 0.05 by 1.50 lands. Chose **0.32 × 1.50**, with 0.18 gaps instead of 0.15, retaining the 0.16 board rule. Ground anchors 2.00 × 1.70 centered at (8.30, 19.435) and (26.20, 19.435). Local paste is now a 1:1 trial rather than Hirose's reduction. This is not a vendor stencil specification. Confirm foil, web, registration, anchor ground, heat balance and hold-down wetting.
- Rerouted the affected portions of `LCD_DC`, `LCD_D2`, `LCD_D4`, `LED_K`, `CARD_CS_N`, `SYS_3V3`, `GND`. Two ground vias moved. No net, group, other placement, design rule, board edge or slot change. See [path edits](change.py) and [actual lengths](../pocket-10/lengths.csv). Other sheet revision labels remain those of their electrical sources.

## Ribbon clearance and placement decision

[Results](fit.json) · [section and pose tests](fit.py). The previous [section method](../pocket-05/flex.py) supplies only the curve solver. HC contact underside 0.60 plus half of 0.27–0.33 gives trial center heights 0.735–0.765. Test both extremes of flat length 27.95 ± 0.30 used as developed length, root y 35.65 ± 0.10, display seat 3.25 ± 0.20, connector y error ±0.05, board 1.60 ± 0.05 and those entry heights. The y errors are sensitivity cases, not the complete solder/connector tolerances. R1.50 bends, 5 mm stiff tip, 4 mm ramp, rear excursion 2.70 and independent 0.35 gauge are hypotheses. The first bend can start only 0.377 from the root. The maker does not specify a permissible zone. The previous photo screen suggested ~22.3 mm, more than the 21.45 mm maximum opening. That is a warning, **not a measured dimension**.

| Case | Result for a centered 15.50 strip only |
|---|---|
| Screen fixed, 2.70 withdrawal | Nominal rim overlap 0.756. Reject. |
| Lift the loose panel as the tip withdraws, 2.70 throat reference | 64 corners × 15 steps. No sampled hits. Minimum 0.240 at rim and 0.261 at C28 clearance outline. |
| Same motion, 3.50 face reference | 64/960 samples enter the U3 reserved envelope by up to 0.079. Bounding the model and lands instead leaves only 0.071. Neither reference defines insertion travel. |

This does not model threading, a wider shoulder, backlight solder, stiffness, angular errors, a finger or the swept lock. Allow the 3.6 open-height reference plus access and clearance before leads, tray or cell. A roughly 3.75 lead plane alone cannot prove access. Reverse the order for service.

**I would not shuffle the board.**

- **Slot ends first if a real shoulder fails.** Just 0.006964 mm extension per end is available at the same y and radius before the fixed track clearance fails, even allowing planes to refill. On the right, `B`, `SAMPLE`, `A`, `TS_ADC` constrain F, B, In2 and In1 respectively. On the left, `BAT_S` and `KEY_DOWN` constrain F and In2. The right end is 0.455 from SW1's courtyard. A broader cut means rerouting and checking the switch, side bridges, USB shell and speaker header, not simply lengthening a slot. For a major miss compare the [uncut north return](../pocket-04/README.md); it requires a rotated display, opposite socket, repacking the supply and revisiting the bezel. Do not scale the maker drawing.
- **Backlight is the one cluster worth trying in a reroute.** Bring Q1, R21 and R22 toward J2.29 as a unit. The measured `LED_K` route is 24.699 mm and uses two vias. The J2.29–R22.1 straight-line projection falls from 19.787 to 2.673 in the proposed pose; that is **not** a routed saving. The tested positions are mapped in the image. Of 4,224 Q1 poses at 0.1 mm and quarter turns in the rear gap, 3,214 cleared the other courtyards by 0.10, 18 also cleared the remaining via bores by 0.25, none cleared remaining copper. The illustrated group conflicts with `LCD_D3`, `KEY_B`, `GND` and `SYS_3V3`. This bounded search ignores the old backlight runs and planes. It does not rule out a new route. Keep the switch away from the converter's noisy nodes.
- **Keep C28 at U4; measure U3 before moving the audio group.** C28 is the USB switch bypass. The alternate travel, not a confirmed collision, is what implicates U3. Preserve USB reference copper, processor bypass ring, crystal, converter loops, light, controls and sensor opening. The long `GATE` and `BUCK_EN` routes have branches including RN109 and Q101; shifting the sensor alone cannot remove the slot crossing. The [drilled-film checks](fabrication-screen.json) still recover the local return windows and adjacent USB ground.

## Replay

`bash layout/stage-2c/check-10/verify.sh` uses KiCad 10.0.6, the installed MCP environment, cached uv packages and the frozen checks from 05/08/09. It rebuilds in scratch, compares the board after two refills, checks the source footprint against board lands and validates the actual drill, position, mask, paste, USB and connectivity exports. It compares library serialization except for four regenerated field UUIDs. Renders and the model are pinned inputs, not regenerated. `model.py` uses CadQuery 2.8 on Python 3.12. The STEP export was checked separately for reference and height; no housing or actual flex is present. All [other manufacturing, charge, suspend and live-use holds](../check-08/README.md) remain. No supplier contact, purchase, assembly, firmware or powered tests.
