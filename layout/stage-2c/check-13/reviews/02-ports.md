# Pocket 2c.12 · connector desk review

Codes: C19273934 C122410 C165948 C585350 C594377
Refs: J2 J3 J4 J5 J102

**No reversed connector or crossed live pair found.** The USB shell has four recessed joints with no paste specified. The panel tip has only 0.01 mm nominal reserve to the cable width ceiling; neither fit nor insertion is assured.[1][4][5]

KiCad 10.0.6, `pocket-12/Pocket.kicad_pcb` SHA-256 `2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557`. All five `parts.csv` fits matched. Reoriented project libraries (J2/J4/J102) and installed libraries (J3/J5) matched placed pad multisets including layers and drills. All 69 numbered lands match 64 unique `pins.csv` keys after removing sheet scopes and interpreting explicit unconnected nets as NC. Swapping 2/29, 1/2, 5/6, 1/8 and 1/3 respectively in the listed ref order failed both keys each time. Two post holes and two unnamed reinforcement lands bring the total to 73. All 67 surface lands request same-face, full-size paste and zero mask expansion; the six drilled positions request no paste. These are native settings, not films or process approval.

Dimensions in mm. Display up, y down, top-left origin on the **viewed face**. Rear x = 34.5 − front x. Land sizes below follow each maker's drawing axes, before rotation.

### J4 · HRO TYPE-C-31-M-12 · rear right

Rev A, 2020-12-08, sheet 1, component-side pattern and signal table. The part number and views identify USB-C despite the generic switch title. Rotate the edge-down pattern clockwise: mouth right, project pads 1→12 run **up** at rear x 27.61, y 34.65→28.25. In order: A1/B12 ground, A4/B9 VBUS, B8 open, A5 CC1, B7 D−, A6 D+, A7 D−, B6 D+, A8 open, B5 CC2, B4/A9 VBUS, B1/A12 ground. Both plug orientations preserve sign: 5/7 → D1.1/6 and U4.6; 6/8 → D1.3/4 and U4.7. Selected paths U4.4/R9/U1.51 negative and U4.3/R10/U1.52 positive. CC1/2 go separately to U117.2/5 and RN111.1–8/4–5 (5.1 kΩ to ground each). VBUS reaches U105.10 and Q101.3.[1]

Matches the recommended pattern: four 0.60 and eight 0.30 wide, length 1.14 from 1.64 − 0.50, 0.80/0.65/0.50 transitions, 0.20 gaps, 6.40 outer centers. Two Ø0.60 unplated holes at 5.78 pitch, 5.79 inboard. Ground slots 13/14 at 6.29 inboard and 15/16 at 2.11, 8.65 across and 4.18 apart; 0.60 × 1.70/1.40 plated cuts in 0.90 × 2.00/1.70 ovals. Mouth projects 6.28 − 5.79 = 0.49 nominal (Fab 0.50). No separate metal exclusion shown.[1]

### J2 · Hong Cheng HC-FPC-0.5-30P-FH20 · rear center

Rev A sheet 1, **30** row A/B/C = 14.50/15.56/19.40. PCB layout, section A–A and loaded section: entry from below toward the top, fingers toward PCB. Rear triangle at left; 1→30 at x 10.00→24.50, y 16.835. Panel front shows 1 right, 30 left, contacts on reverse; a straight return through the slot preserves this ordering. This is panel numbering, not a numbered HC housing mark. The generic drawing illustrates another count.[4][5]

Actual 0.32 × 1.50 on 0.50 pitch (0.18 gap) vs 0.35 ±0.05 × 1.50; span 14.50. Ground anchors 2.00 × 1.70 at (8.30,19.435) and (26.20,19.435); end-center to outer edge 2.70 and overall depth 4.20 match. Closed height 2.00 ±0.15; open reference 3.6. The 2.7/3.5 section references are not a guaranteed insertion stroke.[5]

EastRising ER-TFT1.54-3 preliminary 1.0 pp.4,6–8: 1/30 ground, 2 supply, 3/4 reset/select pulled up, 5 DC, 6 WR via shared clock, 7 RD high, 8 SDA grounded, 9–16 DB0–7 (DB0 shares MOSI), 17–24 grounded. 25/26 high and 27 low give IM2:0 = 011, 8080 8-bit, **not SPI**. 28 supply/anode, 29 LED_K via R22: p.7 calls both LEDA but describes 29 as cathode, consistent with p.6. Pin 2 on SYS_3V3 retains the accepted prototype uncertainty: p.7 says 2.8–3.2 V, p.8 says 2.5–3.3 V. Neither proves the delivered rail.[4]

### J3 · Molex 533980271 · rear vertical

533980000-SD D sheets 1–4: two circuits, natural, tin, one lock. Rotate component-side layout clockwise so tails face left; molded 1 at lower end, matching Fab notch and silk extension. Rear x 2.15: y 29.625 = 1 SPK_P to U3.9, 28.375 = 2 SPK_N to U3.10. Neither is ground. Actual 0.80 × 1.30 on 1.25 (0.45 gap); two NC nails 2.10 × 3.00 at x 4.90, y 25.825/32.175; 3.60 end-center to nail outside, 0.60 row separation match. Rounded corners (r 0.20/0.25) differ from squared illustration. Sheet 2 references 100% aperture, 0.15 stencil and 1.0 board, not a mandatory stack; this board is 1.60.[7]

### J5 · Molex 1040310811 · front right

SD-104031-001 B2 sheet 1 (sheet 2 is packaging). Rotate mouth-down layout counterclockwise; push-pull opening right. T1 at (32.50,21.595), T8 at (32.50,29.245). Maker and board agree: DAT2, DAT3/CS, CMD/MOSI, VDD, CLK, VSS, DAT0/MISO, DAT1. R23 pulls CS up independently of LCD select R19; RN3 pulls DAT2/MISO/MOSI/DAT1 high. Project pads 9/10 are unused switch lands, not T2; switch closes on insertion.[2]

Recommended ±0.05 pattern matches: 1–7 width 0.85, 8 width 0.75, all length 1.10; last **land** step 1.05 not 1.10, preserving 0.25 gaps. Detect 1.20 × 1.00 at x 26.35/22.65, y 18.96. G1/G2 1.55 × 1.35 and 1.17 × 1.80 at (32.375,19.135)/(32.15,30.455); G3/G4 1.90 × 1.35 at x 21.675, y 28.43/22.46, all grounded. No separate exclusion shown. Product line x 32.75, 1.75 inset; 4.0 ±0.2 card projection gives 2.25 nominal beyond PCB.[2]

### J102 · JST BM03B-AUHKS-GA-TB(LF)(SN) · rear vertical, wires right

AUH pp.1–4, undated (PDF metadata 2024-10-11); p.3 confirms label suffix. Rotate p.2 three-circuit **mounting surface** 180°: contacts left of reinforcements, 1 at bottom by Fab chamfer. Rear x 29.04: 1 PACK y 23.58, 2 TS y 22.08 to U105.6/U117.12, 3 ground y 20.58. Matches reference layout: 1.05 × 0.60 on 1.50 (0.90 gap), 3.00 span; isolated 1.45 × 0.65 tabs at x 32.84, y 19.13/25.03, 5.90 apart, overall 5.05. JST assigns outer power and center signal, **not polarity**.[3]

### Unresolved, by consequence

- **Before committing the cut:** p.6 gives 15.50 tip vs HC (B−0.10)±0.05 = 15.41–15.51, 0.30 fingers, 3.5 exposed exactly at minimum. FPC+PI 0.30±0.03 matches HC, but side view 0.30±0.05 is wider in tolerance. Verify actual thickness, ≥4.0 reinforced region, contact face, untrimmed shoulders and registration. Slot x 5.95–28.55, y 36.85–38.65, radius 0.90, axis 17.25. Gauge the whole loose-panel stroke past J4/J3, bend, stop and latch without forcing; tip fit alone does not qualify it.[4][5]
- **Factory:** J4 stakes 1.01 nominal stop 0.59 inside the board. Confirm recessed wetting, solder volume, inspection, retention and edge support. Ø0.50 posts have 0.05 nominal radial play. If general ±0.10 applies, Ø0.60 max post vs Ø0.55 min hole at drawing ±0.05 gives **0.05 diametral interference** before pitch error. Confirm actual paired limits, not a proven nominal clash. Check note 6 (260 °C, 10 s), both passes and actual stencil including J2 release.[1][5]
- **J3 sheet 2 note 10:** no foreign rear mask pad in the Fab bounding box; three Ø0.30 via centers inside the central housing projection (front coordinates 29.95/28.40, 29.95/29.80, 30.55/30.35) are tented by design. Confirm intact insulation and no protrusion; not a blanket ban on covered routing. Check 51021 plug, speaker phase and lead bend; mated 5.75 reference vs 5.70 product sheet pp.3–4, 1 A/contact.[6][7]
- **Before connection:** verify AUHR-03V-H cavities and actual pack polarity/thermistor return. SAUH-001G-M0.2 outer AWG 22/24/26 allow 5/4/3.5 A respectively per outer line, insulation Ø0.98–1.16 (crimp table narrows 24/26 to 1.11 max); center SACH-003G-P0.2 AWG 30–28 Ø0.50–0.63, 1 A. Verify simultaneous load, crimp and temperature. Check card grip under display and USB plug clearance in case. No physical, powered, signal-integrity or routed-continuity qualification.[3]

### Drawing SHA-256 in source order

First two drawings were read visually; no usable technical text layer for machine quote verification.

- HRO `6ae33d50ac47820114661138dc4e4659f40fdc5d4f485b46685dfec338da1a9e`
- microSD `8d0dadd650e3472f6b91339132a7a1135a3ebf08ff8eb7b23f682b8a439df88c`
- AUH `b9cc3a1956ab5ba101bcd46460a363595a2ddf318d118e1b4e08e08817f581fe`
- Panel `eadd8e012b1b193edccc25c79bf111ef9dcfaee5eb19731df2be8c236a8ed876`
- HC `dff7ab61f5a8fc5ce2e6097dedbbfdf617b1c6dad349befb5bf48e8209ef783e`
- PicoBlade data `d2bffa43d55403734e35ae7931633876bd5fbec61d4f29dc93e76d87de679db4`
- PicoBlade drawing `316ea79ab862e8436565379d9418db9a07f807fc9b84906afb4dd39d90e0bf8e`

## Sources

[1] https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf?productCode=C165948
[2] https://datasheet.lcsc.com/datasheet/pdf/541e9f28cb856b9ee4390625509ae3af.pdf?productCode=C585350
[3] https://www.jst.com/wp-content/uploads/2025/06/eAUH.pdf
[4] https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf
[5] https://datasheet.lcsc.com/datasheet/pdf/0e29acb19cd3b0672f8a41fb390cdbab.pdf?productCode=C19273934
[6] https://datasheet.octopart.com/53398-0271-Molex-datasheet-193123181.pdf
[7] https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/533/53398/533980271_sd.pdf
