# Pocket 2c.11 · Straight ribbon return

[KiCad project](../pocket-11/Pocket.kicad_pro) · [board](../pocket-11/Pocket.kicad_pcb) · [front](../pocket-11/front.png) · [rear](../pocket-11/back.png) · [1:1 flat check](gauge.pdf)

**The board no longer asks the ribbon to shift sideways.** J2 already sat on the nominal display axis, so the slot moved, not the connector. The relaxed tail of a real panel still has to land on that line. The asymmetric shoulder is the most likely interference. Hold fabrication, assembly and power.

![Front frame and rear entry on the same axis. Gold shows a constant-width test strip only.](axis.png)

## Registration

Coordinates in mm, looking at the front, from the upper left. The rear image mirrors x. Keep pin 1 on the right in front coordinates. The design calls for an untwisted south exit, through the cut, then north into the rear socket. Its contact face points toward the PCB. The flex still bends out of plane.

| Datum | 2c.10 | 2c.11 |
|---|---:|---:|
| Frame / active pixel midpoint x | 17.250 | 17.250 |
| J2 pads 1 and 30 midpoint x | 17.250 | 17.250 |
| Cut center x | 18.375 | 17.250 |
| Cut at y 37.750, left to right | 7.650–29.100 | 5.950–28.550 |
| Widest opening × height | 21.45 × 1.80 | 22.60 × 1.80 |
| End radius | 0.90 | 0.90 |

The new cut has 20.80 of straight span between arc centers x 6.85 and 27.65. Both guide layers, native Edge.Cuts, J2 contact row and plotted profile are checked. The frame, bezel, 34.50 × 56.733333 outside profile, R1.20 corners and HC socket orientation are unchanged. The gold strip in the overlay is a **15.50 mm test width**, not a traced panel or an image of the actual shoulder.

### What to check on a loose display

The [ER-TFT1.54-3 preliminary drawing, p. 6](https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf) does not locate the bonded root or contact midpoint laterally to a tolerance. The p. 4 photo supports the choice of axis, not the cut dimensions. In the embedded 365 × 618 image, the display and narrow tail midpoints differ by at most one pixel across six thresholds. The broad shoulder extends farther toward pin 1. Aligning to the midpoint of that bulge would introduce a sideways error. [Photo check](registration.py) · [prior shoulder warning](../check-08/evidence/02-display.md) · [unsent dimension requests](../check-10/questions.md).

1. Print the [US Letter gauge](gauge.pdf) at 100%, check both 50 mm scales, and lay the untrimmed panel face up in the frame marks. Leave the flex relaxed. Compare the root, straight tail and midpoint between fingers 1 and 30 to the green line. Record the offsets and any skew. Do not pull the tip to the line. A real offset means revisiting the common slot/J2 datum or the panel seat, not twisting the flex.
2. Measure both edges from the relaxed contact axis, especially 4.48–10.30 from the bond. Include tape, backlight joints and the stiffener. In the sampled 0.35-thick section, the **cut alone** allows 11.012 per side before tolerances. The prior photo warning for the pin-1 shoulder exceeds this. A bare width comparison with 22.60 is insufficient. The old opening also reached 0.55 farther on the pin-1 side. No claim that this shoulder fits.
3. Check the approach too. For an artificial strip of constant width along its full length, the 3.50 travel screen first meets the USB-C J4 courtyard at 8.785 toward pin 30 and speaker J3 at 10.305 toward pin 1. Using the illustrative body and land boxes gives 9.79 and 10.85 respectively. These are *not* allowable shoulder dimensions: the real width changes along the tail. Compare a dimensioned unfolded profile at each station. If it fails, change the opening and neighboring placements around the straight axis. Do not trim or force the ribbon.

`python3 passage.py LEFT RIGHT THICKNESS SIDE_BUDGET --y-budget Y_BUDGET` checks the opening **only**. Use positive reaches and full thickness in mm. Include measurement, profile and registration allowances. A touch fails. The orange lines on the gauge include no allowance. Check the [HC finger, width, thickness, contact side, polarity and latch holds](../check-10/README.md) separately. Only 0.01 mm nominal width margin remains at the connector. No supplier contact or physical fit test.

## Changes to the routed board

[Placement](../pocket-11/positions.csv) · [route lengths](../pocket-11/lengths.csv) · [2c.10 comparison](../pocket-10/lengths.csv) · [path inventory](../pocket-11/copper.json)

- Moved **Q1, R21, R22** to the rear above J2. `LED_K` went from 24.699 to 2.773 with no vias instead of two. `LED_SW` went from 8.166 to 2.796, `BL_PWM` from 38.476 to 9.099. Combined length 71.342 → 14.668. These are track centerlines, not estimates from the pad positions. Check switching noise near L2 on any later qualified board.
- Moved **U3** 0.26 toward the slot to clear the long insertion case and repositioned **C25, R8** beside it. C28 stays at the USB switch. Reworked the amplifier's local ground and bypass escape.
- Moved **R111, R112** out of the left slot approach. Kept the charging circuit and values. Changed tracks on all four layers and refilled the planes. The USB data, PACK, OUT, regulator enable, feedback, switch nodes and crystal track inventories stayed fixed. `VBUS`, `GATE`, sense and button routes did change. `KEY_RIGHT` grew 16.276, `KEY_DOWN` grew 10.745 and `BAT_S` grew 4.131. Total trace length increased 5.987. No part additions or schematic or rule changes. Verify rail drop, return current, charge settings and signal quality separately; a connectivity check is not that test.

## Measured checks and limits

[Motion cases](fit.json) · [copper report](../pocket-11/report.json) · [fabrication screens](fabrication-screen.json)

The [sweep](sweep.py) uses the [2c.10 HC longitudinal model](../check-10/fit.py) with the new chord, the same estimated tip stop y 18.935, R1.50 trial bends and a moving loose panel. Each stroke covers 64 corners × 15 positions. It does not qualify the radius, straight length at the bond, actual travel, threading, latch, leads, tray or cell. Holding the panel fixed fails even at the nominal 2.70 travel: 0.756 rim overlap.

| Loose panel, 15.50 × 0.35 test strip | Courtyard hits | Smallest courtyard gap | Body and lands gap |
|---|---:|---:|---:|
| 2.70 travel | 0 / 960 | 0.261 at C28 | 0.355 at C28 |
| 3.50 travel | 0 / 960 | 0.040 at U4 | 0.079 at C28 |

The 3.50 case previously touched the reserved U3 envelope in 64 samples. U3 now has 0.053 minimum in that check. This is nominal clearance, not tolerance margin. The nearest component courtyard to the cut is J4 at 0.035; this is not pad or shell clearance. The nearest pad box is C110.1 at 0.525, the nearest mechanical hole edge 0.775, the nearest track/via copper 0.520. Including fills, all four SVG copper plots clear the rounded cut by at least 0.500. Check tool tolerance, USB shell and support before manufacture.

The board retains 118 fitted sites, 311 vias and 13 movable groups. The drilled copper plots recover 128 separate connected nets and 544 unique terminals. The USB reference coverage, local cart/game windows, drill minima and 32 J2 apertures match the prior checks. Additional window checks connect five ground barrels around the amplifier and six around game power after a 0.05 inward margin, using **all** copper layers and plated joins, not a claim of unbroken In1 everywhere. All remaining [manufacturing and powered-use holds](../check-08/README.md) carry forward.

## Replay

Run `bash layout/stage-2c/check-11/verify.sh`. KiCad 10.0.6, the local KiCad MCP Python, cached uv packages and DejaVu fonts are required. The script applies the saved route and placement to the hash-pinned 2c.10 input in empty scratch, checks both refills byte-for-byte, runs full diagnostics, re-exports the films, drill and positions, and compares the reports, gauge and annotated view. The two KiCad renders are pinned inputs to the overlay, not part of geometry verification. They use `kicad-cli pcb render --width 1200 --height 1856 --quality high --zoom 0.93 --background transparent --side top` or `--side bottom` on this board. To repeat the optional registration check without distributing the photo, run `uv run --no-project --with pillow --with pymupdf python -B registration.py /path/to/ER-TFT1.54-3_Datasheet.pdf` from this folder. It accepts only the exact reviewed PDF.
