# .35 | The loose panel needs a controlled stroke. The peg pair can bind.

Stock part numbers refer to the local BOM, not live availability. Hold P01, A01 and H25 before freeze. Hold P02 before order. No substitution, release or physical test. I checked the brief, then both specified manifests and all members before design access. The .33 reference and .34 trial have identical placed J2, J3, J4 and U104 footprint blocks and slot dimensions. See `../../pocket-{33,34}/{Pocket.kicad_pcb,parts.csv,pins.csv}` and `../../check-33/results/{physical.json,gates.csv}`. Dimensions below are mm. Coordinates use the front frame from the top left, even for rear parts.

## P01 | Use the supplied tail and leave the speaker unplugged during insertion

EastRising ER-TFT1.54-3 preliminary 1.0 pp. 5–7, 15 and HC-FPC-0.5-30P-FH20 C19273934 Rev A sheet 1, row 30 and A–A apply. The panel page links ER-CON30HB-1, not the fitted HC.[1][2][4]

1. Screen the relaxed tip first. Require the complete measured width interval inside 15.41–15.51 and thickness inside 0.27–0.33. A 15.50 reading allows at most ±0.01 uncertainty. EastRising's looser side view permits 0.25–0.35. Check 3.5 minimum exposed and 4 minimum reinforced length. No forcing: “do not forcibly pull or bend the cable”.[1][2]
2. Model the bare assembly with both rear sockets fixed, tray, plug and speaker absent. Thread the untrimmed tip front to rear, straight on x=17.25. Hold the panel loose above its seat. Open J2 90° (reference height 3.6), fingers toward the PCB. Front projection pin 1 x=24.50, pin 30 x=10.00. Check 2 SYS_3V3 versus 29 LED_K, not the two ground ends. Page 7 calls 29 “LEDA” but describes the cathode. IM2:0 = 011 selects DB0–7, pins 9–16.[1][2]
3. Start with 2.70 extra lift normal to the board. Advance the tip toward smaller y from 21.635 to 18.935 while reducing lift one for one. Check the actual stop before latch closure. The closed face at 22.435 is not the approach datum. Keep the panel free until engagement. Reverse the sequence for removal. These are trial coordinates, not measured travel.[2]

New bound on the `check-30-fit/README.md` model: let d be remaining travel, h extra lift, y0 signed seated offset from slot center y=37.75. At each station let E be the greater shoulder reach from the contact midpoint including lateral error, t the local thickness. For fixed bends and perpendicular crossing require

`abs(y0 + (d-h)/2) < sqrt(0.90² - max(0,E-10.40)²) - t/2`.

At t=0.35, y0=0 and d=2.70, lift must exceed 1.250 for E≤10.40, 1.7084 at E=11 and 2.2254 at E=11.20 (rounded). Equal lift removes this drift, not a starting offset. A fixed panel could exploit an off-center start only if the entire crossing range fits. Even optimally biased, E≥10.696 fails for a constant 0.35 section through that stroke. The previous centered failure is not a proof against every fold.

More restrictive locally: J4 shell lands reach x=7.29 and J3 mounts x=27.23. They leave 9.96 and 9.98 from the axis, versus 10.45 and 10.38 to the respective Fab outlines. The widest allowed tip clears those lands by 2.205 and 2.225 laterally. These are plan limits only for J3/J4, not a swept-height check. A shoulder can pass the slot yet project onto a joint. Record both edge profiles versus distance from tip, thickness steps, actual crossing and minimum vertical gap over each overlap throughout threading, stroke and withdrawal. Reject contact, forced curvature, lost stop or unavailable latch access. Require the permitted bend radius separately.

J3 Molex 533980271 C122410 accepts the nominal family and pitch of Adafruit 4227, “Molex PicoBlade” 1.25, two positions. Fuxin RB-2030008G-046LR-E A0 PDF p.4 Fig.1 gives 13±3 from body edge to plug shoulder, AWG30, not 13 guaranteed. Check the routed path including bends against the 10 minimum with the plug seated vertically after latching. Check red to J3.1 SPK_P and black to .2 SPK_N, neither to ground. No extension or retermination.[7][8]

## P02 | Do not enlarge the holes or recenter the row

HRO TYPE-C-31-M-12 C165948. HRO's older one-sheet drawing A dated 2015.5.13 shows Ø0.50±0.05 posts on 5.78±0.10 centers. Treat this raster reading as a comparison, not lot limits. The newer product page links the combined file. The PDF returned 403 here. Local `check-31/parts.md` identifies only p.4 as unsuffixed, dated 2020.12.08.[3][5][6]

For free rigid alignment require each radial play `ri=(finished hole i − post i)/2` positive and absolute pitch mismatch below `r1+r2`. This is necessary, not sufficient once the shell constrains rotation. At Ø0.60 holes and Ø0.55 posts only 0.05 total remains. A 5.88 pair against 5.78 misses by 0.05 even with perfect holes. Nominal Ø0.50 posts at that pitch leave zero reserve. Accommodating the first case requires Ø0.65 just for tangency. Yet J4.1/12 allow at most `2(hypot(.53,.01)−.23)=.600189` at current centers under `Pocket.kicad_dru`. Centering the tails reduces the gap to .200100. Require paired lot extrema and finished hole coordinates plus simultaneous seating of all stakes and tails, not a single post gauge.

J4.1–12: GND, VBUS, NC, CC1, D−, D+, D−, D+, NC, CC2, VBUS, GND. Ground stakes 13–16 have no design paste. For 1.5384 nominal board thickness, the 1.01 stake in `check-13/reviews/02-ports.md` ends .5284 short. Empty capsule volumes are 1.4503 each for 13/14 and 1.1734 each for 15/16 before displacement. Require a solder source, fill and wetting limits and inspection of all four. “耐焊温度: 250±5°5s” is not a reflow profile. Resolve local note 6 (260 °C, 10 s) versus absent note on maker p.4 and J3's 245±5 °C test per pass. No uniform recipe inferred.[3]

## A01 | The other DA1 resolves only its own NC

For YTL YLLCGQ-01-2718-DA1 C49230424, local `../../study-33/reports/02-fit.md` and `../../../../bom/component-screen-01/sensor/findings.md` record p.3 grounded TM versus p.4 “1 TM（NC）测试脚（空接）” and p.5 FS01-2718-DA1. Source URL and digest: `../../check-30-fit/sources.csv` row 3, not fetched. Rear component view: 1/2/3 left to right at y=51.235. The bore and ring center are (18.80,52.81), not the pad anchor. Retain 1 isolated but soldered, 2 GATE, 3 CTRL_3V3, 4 GND provisionally. Require the exact reel-to-drawing identity and explicit pin instruction. No continuity check can authorize grounding a test input.

MEMSYS MAFS01A-2718-DA1 instead shows NC unwired in the application and “1 NC 空接” in Pin Definition, then GATE/VDD/GND. These figures apply only to this variant.[9][10][12]

Its 13-inch, 10000-piece reel explicitly retains MAFS01A. This is not proof of an alias.[14]
Its installation arrows do not label pressure polarity. Require signed port assignment, isolated reference and a leakage limit. Keep pickup off the port and retain the wave-code versus surface reflow hold.[9][11]

## H25 | Neither copying the drawing nor increasing foil thickness solves the joint

The MEMSYS stencil view specifies three rectangular cuts (.4/.3/.4 × .6), plus four sectors with .20 breaks, Ø1.45/.95 and a separate Ø.50 board hole. This corroborates the geometry reported for YTL p.4, not approval of the changed land.[13]

Subtract perpendicular .20 strips from that annulus: .741496 mm². Intersect with the present Ø1.07 inner boundary: .599436 remains. Copying those cuts therefore puts .142060 mm² inside the intended ring opening even perfectly centered. Restoring .95 copper leaves only .225 to the bore versus .250 required. Neither is a stencil-only correction.

Each native B.Paste polygon measures .131770 mm² with perimeter 1.902313, nearest web .197513. The .33 film totals .527075 mm². See `../../study-33/reports/02-fit.md` for the inherited .005324 paste-to-mask margin, not a production tolerance. For a conditional area ratio screen `area/(perimeter × foil) ≥ .66`, maximum foil is .10495. At .100 the ratio is .693, at .120 it fails at .577. Matching the reference volume at .100 would require .14068 and give only .492. This is a screen, not a vendor rule or deposited volume. A .025 lateral shift puts .02202 mm² outside the ideal annulus. The actual .33 In2 bore gap leaves .000447 above rule. Require production cut polygons, foil, registration and drill budgets, measured deposits and wetted seal continuity. Check both ports for blockage. Neither the customer film nor four visible cuts prove a seal.

Private desk work only. 10 searches, 20 public fetch attempts including failures. Drawing labels below are visual readings, not machine-verified quotes. SHA-256 by source:

```
1 eadd8e012b1b193edccc25c79bf111ef9dcfaee5eb19731df2be8c236a8ed876
2 dff7ab61f5a8fc5ce2e6097dedbbfdf617b1c6dad349befb5bf48e8209ef783e
3 8866d3598e3d1a2b70b13ddd6007b03f6fe098bcc336b45568fa7a3ad52a475a
4 567e6e987d405934a20a944cb38ebaa43161023764cc6ecdfea1f5e0f644e663
5 48cdae7bf9bf8ee675102faf38bee2e96f0d9a0f005b3ca6264e89f839b101d8
6 f541ab562df967d9a6d1f62196fa5294db32177b9c5ba6a3392a4adfba4251c1
7 84f442a963d164401bd2b7c2e72c4b3f3135b9f1a619c336edf74874126bd31d
8 b1d1995be7a57bda7323fb9385a349802d143c15909daf96df2927e2d3f6b2e0
9 2111094cd33e9a387023c8d65dcbe157bd14bfcf1d18f06b348dd834d7b04740
10 5de3d148f095c3037fb6af13f91b62ecb453d90e773c8410525181bd23ad4093
11 ed15a1dde21c29b29ca7c0c335705ae48fab32e5593fff62690e24997f75c792
12 bba714ace32b2b6c27e69ec162951a470b0e48630bbe7fe1f0f2a964d46a9c57
13 9c9ab202378b938207fdc02b99a74aeb8b05d5edadde1fac58d6506e47068667
14 1f5d344f69ee44363f0d9d0ba47579fb4f05c17420d4e6f359265a2f9b94a705
```

## Sources

[1] https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf
[2] http://www.hcdz2017.com/uploadfile/Products/20260818104712881288.pdf
[3] http://www.hroparts.com/1097.html
[4] https://www.buydisplay.com/square-1-54-inch-320x320-ips-tft-lcd-display-4-wire-spi-st7796s
[5] https://en.krhro.com/Product-Details/726.html
[6] http://www.hroparts.com/UploadFiles/2018-06-07/15283658293961469.gif
[7] https://www.adafruit.com/product/4227
[8] https://cdn-shop.adafruit.com/product-files/4227/C13238-001+spec+RB-2030008G-046LR-E+for+C13238-001++%281%29.pdf
[9] http://www.memsys.com.cn/product_show/902.html
[10] http://www.memsys.com.cn/upload/202511/03/202511031057276845.png
[11] http://www.memsys.com.cn/upload/202511/03/202511031057362088.png
[12] http://www.memsys.com.cn/upload/202511/03/202511031057459852.png
[13] http://www.memsys.com.cn/upload/202511/03/202511031057565116.png
[14] http://www.memsys.com.cn/upload/202511/03/202511031059064522.jpg
