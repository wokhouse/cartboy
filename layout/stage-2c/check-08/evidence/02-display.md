# Pocket 2c.08 · 02 — J2 and ER-TFT1.54-3

**Hold the slot and the J2 paste pattern.** The maker photo gives a reason to doubt the shoulder fits even at the widest point. The copper matches Hirose. The 30 contact apertures do not. Neither a paste correction nor a successful insertion would resolve the other issue.[1][2][4]

**Backlight:** 28 positive, 29 negative is the best-supported interpretation. Even the favorable divider/reference calculation falls about 96.8 mV short of the specified 45 mA test point. Do not claim 700 cd/m² for this assembly.[2][5][12]

Private desk check, 2026-12-21 PT. Base `62c92b55853067b30dc17cb1d3c2fec483c364e9`, `layout/stage-2c/pocket-07`. Read a byte-matched copy in KiCad 10.0.6, without refill or edits. Positions below are mm from front upper left, +y south. Subtract (100, 35) from file coordinates. No physical, manufacturing or powered test. No release.[4][7]

## The shoulder, not the tip, controls the slot

- **Which way round:** EastRising's bare, no-touch panel photo (p. 4 §1.2) shows 30 left, 1 right, a dark tip backing, K/A joints on the left and a broad step to the right. The front and rear views (p. 6) put the conductors on the reverse, with 1 left when viewed from behind. The matched demo guide (pp. 3–4) shows a straight, face-up connection to an adapter, not a through-board fold.[2][3]
- **Board:** one untwisted south return puts the contacts toward the board and 1 at larger x. J2 is rear, 180°, origin (17.250, 18.585). Pads 1→30 run x 24.500→10.000 at y 16.735. Insert north. The panel guide x 1.49–33.01, y 1.93–35.65 places the 27.74 square active area at (3.38, 3.38) using the p. 6 offsets 1.89 and 1.45. The drawing gives a 31.52 × 33.72 body (each ±0.10) and 1.55 ±0.20 thickness. The 1.5 folded summary on p. 5 is not a flex envelope.[2][4][7]
- **Opening:** the actual `Edge.Cuts` (lines 34334–34374) has y 36.85–38.65, R0.90 ends, straight x 8.55–28.20 and extreme x 7.65–29.10. That is 19.65 straight, 21.45 at the widest chord, not the `User.2` rectangle. A 15.50 tip centered on x 17.25 has 0.95 left and 3.20 right on the straight span. The widest symmetric strip there is 17.40.[4]
- **Photo screen, not metrology:** I extracted the original 365 × 618 image on p. 4. Median outer spans were 216 px at the shoulder (x 99–314), 150 at the tip (107–256) and 306 at the body. Zero-based rows 370–419, 562–598, 40–304 respectively. First and last pixel with minimum RGB channel <130, inclusive. The shoulder/tip ratio is 1.440 versus 1.384 available even across the full opening. If coplanar and undistorted, tip and body scales imply 22.32 and 22.25 mm respectively, **0.87 and 0.80 over**. With the tip centered, the first scale puts the right edge near x 30.99, 1.89 beyond even the extreme. Thresholds 75, 100, 130, 160, 190, 220 gave 22.25–22.47 across both scales. These are sensitivity checks on one photo, not independent measurements or a slot dimension.[2][4]
- **Where it matters:** using the same photo's approximate body edge and tip end (rows 336 and 607) and the p. 6 projection 27.95 ±0.30, those broad rows would fall roughly 3.5–8.6 from the panel. That overlaps even the seated crossing below. The drawing explicitly forbids scaling and gives neither dimensioned shoulder edges nor a permitted bend zone. Pages 15–16 prohibit forced bending/pulling, twist and mounting stress. Folded outline wording is not approval for the modeled radius or repeated motion.[2][15]

## Seat, motion and contact

Hirose `EDC3-150229-11` sheet 5 ties **FH12-30S-0.5SH(55)**, `CL586-0525-1-55`, to the 30-contact row. Use sheet 1 (≤34), not sheet 2. The separate FH12 technical sheet pp. 2, 4 identifies this base number as horizontal bottom contact. Its host code is not the BOM identity.[1][5][17]

**Reference geometry.** Sheet 1 detail a and `B.Fab` agree on the seated tip at y 18.585. From the tip: contact point 1.3 (y 19.885), entrance 3.4 (21.985), closed actuator face 4.4 (22.985). These are reference distances, not three stroke specs. A 5 mm backing extends just 0.60 beyond the closed face. The 3.50 exposed length is not travel. The 2.0 ±0.2 closed height is not the approximately 4.8 open height at 90°. Keep the approach and finger space open before fitting the tray or leads. The prior 2.87 guide is insufficient.[1][4][13]

**Motion supported:** FH12 pp. 15–16 show lift, insert fully square and parallel with tracks down, then hold still and close without lifting or pulling the flex. Do not use a thin tool or force a raised lock. The trial needs a loose panel during insertion, not motion under the latch during closure. The demo photo does not show this assembly sequence.[17][3]

**Independent section check.** I used the ten rear KiCad courtyard boxes from the `seat.py` selection and the prior illustrative heights. The `flex.py` centerline has 5 straight at tip, 4 ramp run, 2.70 rear height and R1.50 turns. I solved the ramp angle and length closure separately. For each travel I checked 64 corners × 15 lift positions, with panel lift equal to remaining insertion. These are sections, not a full-width swept solid or a tolerance guarantee.[8][10][14]

- Reproduced `seat.json`: 0.354 minimum seated rim clearance, 0.219 shortest front straight. At 3.4 travel the fixed-panel nominal rim margin is **−0.946**. Loose-panel minimum is +0.206 at C28, 0/960 hits. At 3.5 it is +0.163 at U3. The 4.4 stress case has 112/960 hits. The slot samples 4.325–6.650 from the root seated, through 10.050 at 3.4 and 11.050 in the stress case. Threading also passes the distal portion.[8][9][10]
- **Height matters.** Detail a shows (0.55) to the lower flex face above the zero line, not the centerline. With 0.30 thickness that suggests (0.70), whereas the study uses 0.80–0.90. Neither bounds the as-soldered height. I took 0.675 and 0.725 as sensitivity endpoints from 0.55 + half of 0.25–0.35. I kept the independent 0.33 strip gauge. At 3.4 travel, the minimum falls to **+0.086 at C28** (0/960 hits), rim to +0.321 and front straight to 0.186. The motion band becomes 4.292–10.005. An independent 0.35 gauge gives +0.076. These are deliberately separate height/gauge stresses, not a measured stack.[1][8][10]
- Cross-check at full withdrawal: C28 courtyard starts at y 27.545, top 0.50. First arc center at y 18.585 + 0.05 + 3.4 + 5, height 0.675 + 1.50. Corner distance less radius and 0.1651 guard gives 0.08582. This small margin excludes joint bulges, tolerances beyond the trial, flex spring force and finger access.[4][8][14]

**Tip compatibility is still open.** Sheet 3 and sheet 5 require separate comparisons with EastRising p. 6:[1][2]

- 0.50 pitch, 14.50 span and 15.50 width agree nominally. Hirose H = 15.50 ±0.07, edge to outside contact center 0.50 ±0.10, position 0.05 to Z. Mouth C = 15.57 +0.10/−0. Total play is 0.07 nominal, zero at the tight corner. EastRising does not give those position or width tolerances.[1][2]
- The printed-flex finger is 0.30 versus **0.35 ±0.03** recommended, 0.02 below minimum. 0.30 ±0.03 is the flat-cable line, not an alternate printed-flex limit. Exposed 3.50 equals the minimum. The 5 mm backing exceeds the 4.5 minimum nominally. Tip `FPC+PI` 0.30 ±0.03 leaves 0.02 per limit against 0.30 ±0.05. The side view's ±0.05 leaves none.[1][2]
- Total thickness does not establish supporting tape ≥0.188 (sheet 3 note 4). The reference printed-flex example lists 0.175 film and 0.030 reinforcement adhesive separately. Do not assume what the panel uses or that the adhesive counts. Gold finish, actual registration and contact reliability remain unproven.[1][17]

## Stencil, position and heat

Sheet 1 patterns plus sheet 5 row 30 versus native J2 (lines 30741–31442). All 32 rear rectangular lands carry `B.Mask` and `B.Paste`, with zero effective expansion and zero paste margins. These are design openings, not a factory stencil. The project minimum copper clearance of 0.16 is not a paste rule.[1][4][16]

- **30 contacts:** keep the 0.30 ±0.03 × 1.30 ±0.10 land specification separate from **0.25 ±0.03 × 1.30 ±0.10 apertures, 0.15 foil**. Both patterns use basic 0.50 pitch and basic A = 14.50. The position frames are 0.05 to X for lands, 0.05 to Y for stencil, not a ±0.05 print alignment allowance. Design width 0.30 is 0.02 above the stencil maximum. The maker nominal means inset 0.025 each long side, unchanged centers and ends. This is not a copper, mask or global shrink.[1][4]
- **Two MP openings and lands:** F = 16.50 ±0.10 inner span, G = 20.10 ±0.10 outer. Each nominal (G−F)/2 = 1.80 wide × 2.20 ±0.10 long. Nearest row edges separated by 1.50 ±0.10. Board matches: centers x 8.10 and 26.40 at y 19.985, 18.30 apart and 3.25 from the contact row. No MP reduction in the drawing. Lead coplanarity limit 0.10 to reference b.[1][4]
- **Print consequences:** nominal web 0.20 now vs 0.25 recommended. At 0.15 foil, ideal per-contact volume 0.05850 vs 0.04875 mm³ (+20% now). Both MPs 0.594 each. Straight-wall area ratio `wl/[2t(w+l)]` is 0.813 now, 0.699 recommended, 0.620 at 0.22 × 1.20. Nominal lateral print containment rises from zero to 0.025 per side, still zero at ends. A 0.28 cut on 0.27 copper can overhang by 0.005 per side even centered. No inference of yield or bridging.[1][4]
- **Heat:** rear GND zone uses solid connection, not thermal spokes (lines 55724–55744). Saved fill covers the full areas of pads 1, 8, 17–24, 27, 30 and both MPs. Nearest via bore to a J2 opening is 0.268 at pad 18, 0.300 for MP. Check heat balance across grounded and isolated leads. Bore clearance does not prove wetting.[4]
- **Profile:** the exact drawing does not specify an oven cycle. FH12 pp. 2, 4, 14 show the applicable family recommendation: IR/hot air in room air, 96.5Sn/3Ag/0.5Cu, 40 × 80 × 1.6 glass epoxy, above land and nominal stencil. Graph: 25→150 °C (60 s), 150→200 °C in 90–120 s. It shows **30 s between the two 230 °C crossings**, 250 °C maximum, not a 30 s peak dwell. The manual 350 ±10 °C for 5 s is a separate solder-heat test. No production trace, multiple-pass qualification or actual foil established. Operating ranges are −40…+85 °C including self-heating for J2 and −20…+70 °C for the panel, not assembly limits.[17][2]

## Backlight and minimum remaining evidence

- **Numbering:** page 7 §4.1 gives 28 anode, 29 cathode by description but names both `LEDA`. Page 6 shows three parallel LEDs between LEDA and LEDK without numbers. The K/A marks also visible on p. 4 support two polarities but cannot be traced to the fingers from that image. The board agrees by description: `SYS_3V3` → 28, 29 → `LED_K` → R22 → `LED_SW` → Q1 → GND. U1.43/GP29 drives `BL_PWM`, R21 pulls down. IM2:0 = 011 selects 8080 8-bit, not serial. Pin 2's p. 7 vs p. 8 discrepancy remains the accepted prototype risk.[2][4][6]
- **Brightness:** p. 5 lists 700 cd/m² typical, not a minimum or an explicit luminance/current curve. The p. 6 sketch says 3.0 V, 60 mA. Section 4.4 on p. 8 gives 45 mA typical, **60 mA maximum total**, 2.9/3.0/3.1 V at 45 mA. Do not multiply by three or apply that voltage range at other currents.[2]
- U2.13 connects to the input. TI pp. 4, 6 give forced-PWM feedback 495/500/505 mV. With R17/R18 = 976k/180k ±0.1% each, `VFB × (1 + R17/R18)` gives 3.1736/3.2111/3.2487 V, reference and divider only. No ripple, transient, line/load or drop allowance.[5][6][12]
- Best case at 45 mA with R22 = 10 Ω ±1%: `2.90 + 0.045 × 9.9 = 3.3455 V` before Q1 or wiring. Even at the upper rail this would require Vf ≤2.8032 V. This excludes the specified point under those assumptions, not all possible currents at temperature. R22 at 10.1 Ω would dissipate 20.45/36.36 mW at 45/60 mA, versus 62.5 mW recorded in the earlier review before derating. Neither actual current nor luminance follows from one Vf point.[2][5][11]

**Smallest next checks, in order.** No supplier contact or live work here.

1. First, calibrated front/rear images of one untrimmed tail flat against a scale. Register to pin 1, tip center and panel edge. Trace both edges and thickness/joint steps from root to tip, especially 4.29–11.05 mm. If the broad section exceeds the actual chord or a K/A joint must fold, stop the square-feed trial. Do not trim, crease or assume the photo is a template. A sample alone cannot establish allowed bend radius or lot tolerances.
2. Only if the profile permits, use an unpowered slotted gauge and the exact mounted J2. Measure the tip stack, fingers, flat approach height, real stroke and unloaded lock clearance. Check contact orientation and continuity, including 28→A and 29→K at accessible marked pads, with the panel isolated. Check the intended loose-panel sweep and C28 before installing the tray. No powered reversal to resolve ambiguity.
3. Separately, require actual stencil artwork, foil and registration, a board-level thermal trace and first-piece joint inspection. Actual brightness requires a later authorized, current-limited measurement of peak and average LED current and white-screen luminance at recorded duty, rail and temperature. No conclusion on production yield or lifetime.

## Source control

Maker PDFs retrieved 2026-12-21 PT. Hirose drawing approval printed `13.12.09`, copy dated 2020-03-01. FH12 technical data marked 2017.1, copy dated 2020-05-01. The exact C506793 drawing controls dimensions. The separate Hirose specification was inaccessible, so the profile and handling evidence is at family level.[1][17]

EastRising panel preliminary rev 1.0, 2026-09-03. Demo guide preliminary rev 1.0, 2026-09-10. No separate numbered backlight schematic verified. TI SLVS916I revised October 2019.[2][3][12]

PDF SHA-256, in source order (Hirose drawing, panel, demo, TI, FH12 technical data):

```
97317f3c46dbd01f1ae814c24bd20ff3cca0d46933119b180c34038792d32d34  EDC3-150229-11 / C506793
eadd8e012b1b193edccc25c79bf111ef9dcfaee5eb19731df2be8c236a8ed876  ER-TFT1.54-3
40f47e1b756eba9c471510c84560de9236ecfa2caf6626810298c42c5ae6d0fa  ER-DBT1.54-3
d117773bb7370fd79377bc70ce987eec3469ea5979547a09df52fca5f95b2e69  SLVS916I
ed14d17173fac1340292e511e9ad725c3e0240441751d8031f894178b1c65f99  FH12 technical sheet
```

## Sources


[1] https://datasheet.lcsc.com/datasheet/pdf/6c2d055cd67c74c7a37cf55f5d6ed38e.pdf?productCode=C506793

[2] https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf

[3] https://www.buydisplay.com/download/manual/ER-DBT1.54-3_UserGuide.pdf

[4] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/Pocket.kicad_pcb

[5] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/parts.csv

[6] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/pins.csv

[7] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/positions.csv

[8] ../../../../../projects/gameyboy-cart/layout/stage-2c/route-review/seat.py

[9] ../../../../../projects/gameyboy-cart/layout/stage-2c/route-review/seat.json

[10] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-05/flex.py

[11] ../../../../../projects/gameyboy-cart/schematic/stage-2c/pocket-01/review.md

[12] https://www.ti.com/lit/ds/symlink/tps63020.pdf

[13] ../../../../../projects/gameyboy-cart/layout/stage-2c/route-review/README.md

[14] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-05/models.csv

[15] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-05/README.md

[16] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/Pocket.kicad_pro

[17] https://datasheet.lcsc.com/datasheet/pdf/b87be22e0cecc59ab77d96f3dce601d5.pdf?productCode=C597981
