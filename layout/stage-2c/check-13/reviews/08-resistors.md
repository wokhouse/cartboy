# Pocket 2c.12 · resistor and array review

Codes: C11702 C25744 C865713 C865232 C25105 C25803 C25077 C874126 C25099 C4147 C25900 C22795 C23253 C711414 C173315 C515735 C861303 C425239
Refs: R1 R3 R4 R17 R18 R2 R5 R19 R20 R21 R22 R6 R7 R8 RN1 RN2 R10 R13 R14 R15 R16 R9 R23 RN3 R111 R112 RN104 RN111 RN113 R101 R104 RN102 RN103 RN109

**BOM blocker: R9 and R10 specify 270 Ω parts on 27 Ω USB nets.** Both board values and `parts.csv` say `27R`; both select row 9. UNI-ROYAL’s F-grade code `2700` means 270 × 10⁰ Ω, ten times the requirement. The 27 Ω resistance code would be `270J` (J = ×0.1). The manufacturer guide explicitly requires 27 Ω series termination close to the chip. U1 pads 51/52 to the respective first lands measure 5.04/3.91 mm centre-to-centre, not track lengths. No D± crossing found. This is an order identity error, not a land or polarity error. All other assigned values decode consistently. [4] [12] [13]

**Array pairs agree physically, not by YAGEO numbering.** The rear YC164 gap exceeds the mounting recommendation by 0.10 mm. This is a process question, not a demonstrated open.

Read-only KiCad 10.0.6 `Pocket.kicad_pcb` (`2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557`). As copied fields only, all 34 fitted positions (21 front, 13 rear), 18 MPN/code combinations and 122 numbered contacts agree with `parts.csv` and `pins.csv` after removing unique sheet prefixes. Compared pad geometry with the local libraries for their 13 placements too. No inference from 3D models.

## Identity and placement

The first column indexes the Codes line, in order. F/B means viewed from that face with the screen up, USB left on F and right on B. For singles, arrows run from pad 1 to 2. No polarity: a half-turn preserves the circuit. [1] [10] No separate anchor, exposed pad, mating end or special metal exclusion shown in these drawings. [3] [4]

| # | Exact MPN | Ω per element | Fitted positions | Connection or purpose |
|---|---|---:|---|---|
| 1 | 0402WGF1001TCE | 1000 | R1 F↑, R3 F←, R8 B← | crystal return, boot series, amp low |
| 2 | 0402WGF1002TCE | 10000 | R4 F←, R19 B←, R20 B←, R21 B→, R14 F←, R23 F↑ | RUN, LCD select/reset high; BL_PWM low; BUS_400 low leg; card select high |
| 3 | RT0805BRD07976KL | 976000 | R17 B↓ | SYS_3V3 → SYS_FB |
| 4 | RT0805BRD07180KL | 180000 | R18 B↑ | SYS_FB → GND |
| 5 | 0402WGF330JTCE | 33 | R2 F→, R6 F↑, R7 F↑ | REG_AVDD feed, clock and MOSI series |
| 6 | 0603WAF1003T5E | 100000 | R5 B→ | REG_EN low |
| 7 | 0402WGF100JTCE | 10 | R22 B← | LED_K → LED_SW |
| 8 | TC164-FR-0710KL | 4 × 10000 | RN1 F, RN2 F, RN3 F, RN104 B, RN102 F | concave; bias and sense |
| 9 | 0402WGF2700TCE | 270 | R10 F↓, R9 F↓ | **Value field 27R conflicts**; D+ → LINK_P; D− → LINK_N |
| 10 | 0402WGF9102TCE | 91000 | R13 F→ | VBUS → BUS_400 |
| 11 | 0402WGF4701TCE | 4700 | R15 F←, R16 F→ | USB_EN_N and BUS_OK high |
| 12 | 0603WAF1303T5E | 130000 | R111 B→ | ILIM → GND |
| 13 | 0603WAF8200T5E | 820 | R112 B→ | ISET → GND |
| 14 | YC164-FR-075K1L | 4 × 5100 | RN111 B | convex; CC and sense returns |
| 15 | 4D03WGF1003T5E | 4 × 100000 | RN113 B, RN109 F | convex; presets, drains and sense |
| 16 | RT0603BRD0710K2L | 10200 | R101 F→ | OUT → FB |
| 17 | RT0603BRD072K67L | 2670 | R104 F→ | FB → GND |
| 18 | 4D03WGF1001T5E | 4 × 1000 | RN103 F | convex; RGB and clamp path |

UNI-ROYAL thick film: WG = 1/16 W, WA = 1/10 W, F = ±1%; the final value digit J multiplies by 0.1, not a 5% grade. T is tape, C/5 = 10k/5k pieces, E standard or lead-free per series. [2] [4] [10] YAGEO RT thin film: B ±0.1%, R tape, D 25 ppm/°C; YC/TC thick film: F ±1%, R paper, dash base spec. Both use 07 for 7-inch reel, K as decimal kΩ, L order suffix. Sn over Ni terminations. No ratio tracking assumed. [1] [3]

## Array registration and reversal test

YAGEO v11 p5 Fig 11 draws **1–5, 2–6, 3–7, 4–8** physically opposite, not perimeter numbering. Align its 1–4 row to PCB 1–4: maker 5/6/7/8 land on PCB 8/7/6/5. UNI-ROYAL 4D03 already numbers around the perimeter. Its older generic “concave” wording is misleading: both specific 4D03 drawings show convex ends. All are four independent equal elements, not bussed. [1] [2] [10]

PCB pad 1 centre in mm from face upper left (subtract 100,35; rear x = 34.5 − front x). Arrows give 1→4 then 1→8. Columns are **PCB** numbers, derived from actual pad centres, not assumed pin naming.

| Site | Pad 1 x,y | Along / across | 1–8 | 2–7 | 3–6 | 4–5 |
|---|---|---|---|---|---|---|
| RN1 F | 2.95, 38.15 | ↓ / → | SYS_3V3–KEY_UP | SYS_3V3–KEY_DOWN | SYS_3V3–KEY_LEFT | SYS_3V3–KEY_RIGHT |
| RN2 F | 2.65, 28.87 | ↓ / → | SYS_3V3–KEY_A | SYS_3V3–KEY_B | SYS_3V3–KEY_SELECT | SYS_3V3–KEY_START |
| RN3 F | 17.235, 25 | → / ↑ | SYS_3V3–CARD_D2 | SYS_3V3–CARD_MISO | SYS_3V3–BUS_MOSI | SYS_3V3–CARD_D1 |
| RN104 B | 15.36, 40.55 | ↓ / → | CE_N–SYS | CE_GATE–GND | PACK–BAT_S | BAT_S–GND |
| RN102 F | 25.71, 42.5 | ↑ / ← | BOOT–GND | STAT1–CTRL_3V3 | SAMPLE–GND | STAT2–CTRL_3V3 |
| RN111 B | 16.34, 35.39 | → / ↑ | CC1–GND | BUS_ADC–GND | PACK_ADC–GND | CC2–GND |
| RN113 B | 12.3, 35.45 | → / ↑ | CC1_ADC–GND | CC2_ADC–GND | TS_ADC–GND | VBUS–BUS_ADC |
| RN109 F | 13.84, 22.45 | ↓ / → | A–FB | B–FB | BUCK_EN–GND | GATE–GND |
| RN103 F | 20.02, 42.2 | → / ↑ | RED–RED_A | GREEN–GREEN_A | BLUE–BLUE_A | PULSE–BUCK_EN |

All nine arrays retain their physical pairs after 180° rotation. A quarter-turn cannot register. Applying YAGEO numbers as PCB numbers would reverse the return row: the BOOT/SAMPLE pulls become high and both status pulls low; CE_N would pull to ground instead of SYS. The all-ground YC return row alone would hide this mistake. A deliberate in-memory exchange of the rear TC pads 7/8 failed both net comparisons. Use the face map and exact reel identities for inspection, not a polarity dot or a generic “0603 × 4” substitute.

## Lands and paste · mm

All 122 are same-face Cu/Mask/Paste rounded rectangles, zero effective mask and paste margin. Below: pad length × width, inner gap, outside span across the two ends; widths along a row are outer/inner. Values compare bounding dimensions, not printed paste volume. [4] [5] [10]

| Family (index) | Body nominal L×W×H; underside wrap | Native pad; gap / span | Maker recommendation; assessment |
|---|---|---|---|
| 0402 WG (1,2,5,7,9–11) | 1×0.5×0.35; 0.25±0.10 | 0.54×0.64; 0.48 / 1.56 | 0.45×0.50; 0.50 / 1.40, each ±0.05. Length, width, span exceed maxima by 0.04, 0.09, 0.11. |
| 0603 WA (6,12,13) | 1.6×0.8×0.45; 0.30±0.20 | 0.80×0.95; 0.85 / 2.45 | 0.65×0.80; 0.90 / 2.10, each ±0.05. Exceed maxima by 0.10, 0.10, 0.30 respectively for length, width, span. Printed nominal gap + two lengths gives 2.20, not 2.10. |
| RT0805 (3,4) | 2×1.25×0.50; 0.35±0.20 | 1.025×1.40; 0.80 / 2.85 | 0.90×1.20; 1.20 / 3.00. Gap 0.40 smaller. |
| RT0603 (16,17) | 1.6×0.8×0.45; 0.25±0.15 | 0.80×0.95; 0.85 / 2.45 | 0.90×0.80; 0.80 / 2.60. Span 0.15 smaller. |
| TC164 (8) | 3.2×1.6×0.60; 0.30±0.15 | 0.90×0.40; 0.80 / 2.60 | Gap 0.80±0.10, width 0.45±0.05, span 2.60±0.20; within, width at lower edge. |
| YC164 (14) | as TC, convex | 0.80×0.50/0.40; 1.00 / 2.60 | Same recommendation as TC. **Gap above 0.90 max**; 0.10 less nominal inward reach per side vs target. |
| 4D03 (15,18) | 3.2×1.6×0.50; 0.30±0.15 | 0.80×0.50/0.40; 1.00 / 2.60 | Gap 1.0, widths and spaces 0.4, span 2.6, along-row total 2.8, each ±0.1. Within; end width and row total 2.90 at upper limits. |

All arrays have 0.80 pitch (body pitch ±0.05 YAGEO, ±0.10 UNI-ROYAL); same-row copper spaces 0.40 TC, 0.35 minimum convex. Outer/inner electrode widths 0.65/0.50 nominal for both convex families vs 0.50 TC. [1] [2] [10] Centred YC at minimum 1.45 body width still reaches (1.45−1.00)/2 = 0.225 past the inner land edge, versus 0.15 minimum wrap. This is axial overlap potential, not a placement tolerance. Actual corner radii: arrays and Trial65 singles 0.05, library 0402/0603/0805 0.135/0.20/0.25. Single-chip body and wrap dimensions from [3] [4].

## Electrical checks and limits

- At 70°C or below: WG, TC and YC 62.5 mW / 50 V; WA and RT0603 100 mW / 75 V; RT0805 125 mW / 150 V. Apply the lower of maximum voltage and √(PR); derate above 70°C. [1] [3] [4] At 5 V differential even 820 Ω −1% takes 30.8 mW. Four 1 kΩ −1% elements each seeing 3.3 V together take 44 mW. At +1% resistance the 33 Ω parts and intended 27 Ω parts reach 62.5 mW at 43.3/47.9 mA RMS, not sustained rail-short ratings. [4] [10]
- U2 pin 13 is tied to PACK, so use forced PWM. The 976/180 kΩ divider gives 0.500(1+976/180) = 3.211 V, not 3.300 V. Initial resistor and 495–505 mV reference corners give 3.174–3.249 V before line/load, drift and ripple. The display allows 3.3 V operating maximum. Its 45 mA point needs at least 2.9 + 0.045×9.9 = 3.3455 V before Q1 drop. At the 60 mA LED limit the 10 Ω +1% part takes 36.36 mW. No exact current follows from one LED voltage point. [7] [8]
- U5 inputs share the 91/10 kΩ tap. Rising trip ≈4.04 V, 3.928–4.155 V with ±1% resistors and 396–404 mV threshold alone. Both outputs have separate 4.7 kΩ pulls. With ideal closed sampling switches CC sees 5.1 kΩ ∥ 100 kΩ = 4.853 kΩ each, BAT_S drops from half PACK to 0.2525 PACK due to the 5.1 kΩ load, and TS gains a 100 kΩ shunt. BUS_ADC is separately 0.243 V at 5 V. [9]
- U105: 130 kΩ selects ILIM500 / 4.1 V, not the adjacent 100 kΩ ILIM1100 row. 820 Ω gives 300/820 = 366 mA nominal; 285–315 AΩ plus resistor tolerance alone gives 344–388 mA, not guaranteed delivered charge or concurrent-load headroom. U101: 10.2/2.67 kΩ gives 2.892 V at 0.6 V FB only with both preset legs high impedance. Each 100 kΩ leg driven to V adds 0.102(0.6−V) volts ideally. These are not fixed output guarantees. [6] [11]

## Unresolved

- Before any assembled build, reconcile both USB part identities with 27 Ω ±1%, then independently check the corrected schematic, board fields, supplier selection and assembly BOM. No replacement approved here. Check USB signal integrity on the first article. [13]
- Process: obtain explicit acceptance of the rear YC gap and single-chip land deviations, including rounded aperture area, paste balance, two-sided reflow and inspection. They differ from recommendations, not proven hard fit failures. Verify actual stencil, feeder rotation and first-article joints. Family decoding does not certify supplier code-to-reel identity or substitutions.
- Electrical: confirm backlight brightness/current and rail peaks, dynamic series stress and local temperatures. Check leakage and settling with switches on/off, CC and thermistor loading, reset/preset states, charge headroom and feedback stability. No film, hardware, thermal, live sourcing or release sign-off here.

## Sources

Inspected drawings, revision and PDF SHA-256:

[1] https://yageogroup.com/content/Resource%20Library/Datasheet/PYU-YC_TC_GROUP_51_ROHS_L.pdf\
YAGEO YC/TC v11 pp2–8, esp. Figs 11–12, Tables 1–2 · `6feddc41c4b0a670e8f6e525d1d7155a67977882d6a7fa7188f8d42e56b9b270`

[2] https://datasheet.lcsc.com/datasheet/pdf/27ea7f29d169b3fd0e42802e546ced43.pdf?productCode=C173315\
UNI-ROYAL JLC-01-015 ed.1 pp4–6,12, 4D03 column · `6fc9dd06b3e4137a162b71b4057364f43615fd111871d3998918100a604aa0bc`

[3] https://yageogroup.com/content/datasheet/asset/file/PYU-RT_1-TO-0-01_ROHS_L\
YAGEO RT v17 pp2,4–6, Fig 5 and Tables 1–2 · `00a9148c2958122200e8a93292e389392a795adcfe40562d6ca4f690d1e5d7d1`

[4] https://www.uni-royal.cn/images/userfile/file/1787191733c56505e6d9ab55c7.pdf\
UNI-ROYAL SMD-SP-001 v11 pp2–7,9 §11.3 · `d27e4cdcdf8fdb4c066ff6030cfc1f46b99efe2a38fe5673fa18a2ee4c7220d3`

[5] https://yageogroup.com/content/Resource%20Library/Product%20Guide-Catalog/yageo_PYu-R_Mount_10_19050818_343.pdf\
YAGEO Mounting v10 pp4–5 Figs 4–5, reflow Tables 1,3 · `591634ace247f61e9c6a263ca1ac98d7672fc163f5e87334c3460956f5c68b7b`

[6] https://www.ti.com/lit/ds/symlink/bq25185.pdf\
TI BQ25185 SLUSF65B pp7,15–16, Table 6-1 · `c73ed7d63e6532bb05e26df30edd37c6ac2de310c1222a84a77625e15e133684`

[7] https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf\
EastRising ER-TFT1.54-3 preliminary 1.0 p8 §§4.3–4.4 · `eadd8e012b1b193edccc25c79bf111ef9dcfaee5eb19731df2be8c236a8ed876`

[8] https://www.ti.com/lit/ds/symlink/tps63020.pdf\
TI TPS63020 SLVS916I pp4,6,15 Eq 3 · `d117773bb7370fd79377bc70ce987eec3469ea5979547a09df52fca5f95b2e69`

[9] https://www.ti.com/lit/ds/symlink/tlv6700.pdf\
TI TLV6700 SNVSAV2B p5 §7.5 · `b97ac5c46caafd69bb762ee3da123e7906fb68394f552455a51b41385890c2fc`

[10] https://www.uni-royal.cn/images/userfile/file/1669017722ca80ea886141ad5e.pdf\
UNI-ROYAL SMD-SP-024 v6 pp2,4–6 §§5–8 · `13bb1151cf2490ab4f5c3a41f1048bea4152c0b7d3878eeba03e8d46eb0c3b02`

[11] https://www.ti.com/lit/ds/symlink/tps62827a.pdf\
TI TPS6282x SLVSEF9I pp5,12 Eq 4 · `8a309f2a40486a380242d3f178eb4bda3ef4dca3deca647fa82f763d14866f63`

[12] https://datasheet.lcsc.com/datasheet/pdf/0a975aaa49b7c97f38a963127be4a823.pdf?productCode=C25099\
UNI-ROYAL thick film v3 p2 §§2.3–2.5, supplier PDF for row 9 · `11cd644d5d8a34a6d12775afb80bf58d8fc11f0c3b700dbd0f7a59942ceaa5ef`

[13] https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf\
Raspberry Pi Hardware design with RP2350 release 3, PDF p16 (printed 15), §5.1 Fig 11 · `cef88bc7d87e67b4262ee15f2b94b03566667143f4e8daf6931828bef6408059`
