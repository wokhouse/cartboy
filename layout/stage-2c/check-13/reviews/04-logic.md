# Pocket 2c.12 | Logic, USB and backlight

Codes: C11355 C2868382 C5186957 C2866750 C20917 C7519
Refs: U4 U5 U7 U117 Q1 D1

All 47 numbered lands agree with the selected package views and `pins.csv`. I found no reversed part or crossed pair. **U117 lacks a silk index. D1 must follow the dot, not the text.** ST permits a 90° marking change. A half-turn of D1 exchanges VBUS and ground.[9]

I read `pocket-12/Pocket.kicad_pcb` in KiCad 10.0.6 (SHA256 `2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557`). Native connected pad groups agree with the board nets at these sites. Order codes and poses come from `parts.csv` and `positions.csv`. U4, U7 and U117 match their local libraries. Swapping U4.6 and .7 in memory failed both pin checks.

## Assembly view

Look directly at the fitted side, display above keys. Front F has USB left. Rear B has USB right. Coordinates in mm subtract (100,35), then mirror rear x only as 34.5−x. Angles are KiCad values, not feeder settings. Arrows run from pin 1 toward 2.

| Ref and order | Face, angle | Pin 1 centre | Package landmark and board cue |
|---|---|---|---|
| U4 FSUSB42MUX | B 180° | 15.70,29.70 | MSOP10 `FSUSB42` dot upper left ↓, silk triangle. Not UMX.[1] |
| U5 TLV6700DDCR | F 0° | 2.2225,23.87 | DDC6 `1I51` index upper left ↓, triangle. Not DSE.[2] |
| U7 TXU0202DCUR | F 90° | 18.25,35.33 | DCU8 `2PCT` index lower left →, triangle. Not DTM.[3] |
| U117 TMUX1511PWR | F 0° | 9.30,28.65 | PW14 `MUX1511` dot upper left ↓. Fab diagonal only. Opposite corner .8 is PACK_ADC.[4] |
| Q1 AO3400A | B −90° | 22.06,10.1625 | Gate upper right ←, triangle. Single drain below. `X0` also marks AO3400AL. Use leads, not an assumed dot.[5][7][10] |
| D1 USBLC6-2SC6 | B 0° | 24.6375,32.40 | SOT23-6L `UL26` dot lower right ↑, triangle. Not P6.[6][9] |

All five silk triangles point closest to their own pad 1. U117 needs an unambiguous upper-left cue on the assembly drawing. The six reference fields are hidden. A half-turn also fits U4, U5, U7 and U117 lands. It places pin 1 on pads 6, 4, 5 and 8 respectively. A reversed Q1 misses all three land centres.

## Contacts and paste

Dimensions in mm: length along lead × width, row centres, projected inner gap, outer span. Pitch and adjacent gap run along one row. Arrows compare the drawing with the board.

| Ref | Pitch / board gap | Drawing → native copper and paste | Lead width max / height max |
|---|---|---|---|
| U4 | .50 / .20 | 1.40 min × (.30), 4.40, 3.00, 5.80 at minimum → same at minimum | .27 / 1.10 [1] |
| U5 | .95 / .35 | 1.10×.60, 2.70, 1.60, 3.80 → 1.325×.60, 2.275, .95, 3.60 | .50 / 1.10 [2] |
| U7 | .50 / .20 | .85×.30, 3.10, 2.25, 3.95 → same | .25 / .90 [3] |
| U117 | .65 / .20 | 1.50×.45, 5.80, 4.30, 7.30 → same | .30 / 1.20 [4] |
| Q1 | 1.90 / 1.30 | .80×.80, 2.40, 1.60, 3.20 → 1.475×.60, 1.875, .40, 3.35 | .50 / 1.25 [8] |
| D1 | .95 / .35 | 1.20×.60, 2.30, 1.10, 3.50 → 1.325×.60, 2.275, .95, 3.60 | .50 / 1.45 [9] |

Q1 offsets the single lead by .95. Its nearest copper edges are .655 apart diagonally.[8]
U5 loses .10 of outer reach per side versus TI. Centred on the 3.05 maximum lead span, the lands still extend .275 beyond each tip.[2]

Native mask and paste margins are zero on all 47 lands. Corner radii: U4 .075, U7/U117 .05, others .15. TI uses .05 corners and .125 stencil examples. Its mask opening examples allow up to .07 expansion for U5 and .05 for U7/U117.[2][3][4] U7 and U117 match. U5 has 17.9% more aperture area than the example at equal thickness.[2][3][4]

I found no separate stencil dimensions for U4, Q1 or D1. No centre pads, anchors or package metal exclusion zones appear in these drawings. Closest native aperture to a via bore: D1.5, .253 nominal.

## Numbered paths

- **USB:** J4.5/7 → D1.1/6 (I/O1, USB_N) → U4.6 HSD1− ↔ .4 LINK_N → R9 → U1.51. J4.6/8 → D1.3/4 (I/O2, USB_P) → U4.7 HSD1+ ↔ .3 LINK_P → R10 → U1.52. Both resistors are 27 Ω. D1.2 is GND and .5 is VBUS. U4.1 takes SYS_3V3, .5 GND. SEL .2 grounded selects HSD1 when /OE .10 is low. HSD2−/+ .8/.9 are separate opens.[1][9]
- **Port gate:** U5.5/.2 take SYS_3V3/GND. R13/R14 (91k/10k) feed .3 INA+ and .4 INB− with VBUS/10.1. At settled 5 V, .1 OUTA releases BUS_OK to U1.3 and .6 OUTB pulls USB_EN_N low. At zero VBUS with SYS_3V3 valid, BUS_OK falls and /OE rises to disconnect. R16/R15 respectively pull the outputs to SYS_3V3 through 4.7k. Typical rising/falling trips are 4.040/3.984 V, ignoring bias. Separate comparators need not switch together.[1][2]
- **Serial:** U7.3 VCCA and .6 OE use SYS_3V3, .7 VCCB uses CTRL_3V3, .2 GND. With both 3.3 V rails valid: U103.25 CTRL_TX → .1 B2 → .4 A2Y → U1.13 AUX_RX. U1.12 AUX_TX → .5 A1 → .8 B1Y → U103.26 CTRL_RX. Either supply below 100 mV or disconnected disables outputs with the other valid. TI recommends low inputs before a rail floats. Weak input pulldowns do not assure idle high.[3]
- **Sampling:** U117.14/.7 take CTRL_3V3/GND. U103.27 drives SEL1–4 on .1/.4/.10/.13 together. RN102.3–6 biases low (open). High joins S→D: .2→3 CC1, .5→6 CC2, .9→8 BAT_S, .12→11 TS to U103.10/11/9/15 respectively. With ideal contacts and opposite array pairs, RN111 loads RN104: PACK_ADC ≈ 0.2525×PACK, not half. RN113 adds 100k to ground on TS and each CC line during sampling. Each 5.1k CC termination then becomes 4.853k nominal.[4]
- **Backlight:** U1.43 drives Q1.1 BL_PWM. R21 biases gate low through 10k. Source .2 is GND. Drain .3 LED_SW sinks J2.29 LED_K through R22 (10 Ω). Body diode points from ground to drain. AOS specifies 48 mΩ maximum at 2.5 V gate, 3 A, 25 °C, not at threshold.[5][10]

## Open checks

- **Assembly:** Obtain placement confirmation by the landmarks above, especially U117 and D1. Check Q1, U5 and D1 alternate lands, paste and mask registration.[2][8][9] These are pattern differences, not proven lead misses. Check U4 at the minimum length and .015 nominal side allowance with a centred maximum-width lead.[1] No factory preview or films checked.
- **USB:** Check both plug orientations through reset, absent VBUS, attach and rail decay. U4 specifies 2.4–4.4 V operation and ±2 µA off leakage at VCC=0 for 0–4.3 V ports.[1] This excludes intermediate supply voltages. U5 allows 450 µs startup above 1.8 V. Check rail slew: §10 calls for 100 Ω/10 nF above 1 V/µs or possible >20 V surges. The board has direct SYS_3V3 and C29 100 nF. That paragraph names TLV6700-Q1 within the TLV6700 sheet. Check applicability if triggered.[2]
- **ESD:** Data passes through D1 lands, but VBUS branches to .5 through two vias, unlike ST’s preferred through route. From .5 to the second via the planar segments total 3.399 mm. Ground .2 reaches a via in 1.1375 mm. ST gives no trace length limit. Its 5.25 V leakage test does not qualify higher continuous VBUS. Check transient performance separately.[9]
- **Power and signals:** Same-face bypasses: C27/C28/C29/C33/C34 at 100 nF, C107 at 4.7 µF. Check serial idle through rail changes and actual backlight drive. Check ADC settling, charger TS bias and CC limits across SAMPLE states. U117 allows 3.6 V on analog ports below 1.5 V supply, then min(2×VDD, 5.5 V). These limits do not rate the ADC.[4] No physical tests or release decision.

## Drawing register

PDF positions start at 1. SHA256 follows each revision.

- FSUSB42/D rev 3 pp1–3,7,9 (846AP O).[1] `059cff5b5e3fcf5be1476f4cd8bd12fd5bb69e0c5504987a7968c16369293ee5`
- SNVSAV2B pp3–5,18,21,25–27,32,36–38 (4214841/B,E, height minima .847/.70).[2] `b97ac5c46caafd69bb762ee3da123e7906fb68394f552455a51b41385890c2fc`
- SCES942A pp4,6,21–23,26,28,32–34 (4225266/A).[3] `f8e3f51edcccf12c7e991bec54cf1747a7fd84dccd23b875f326a3e631241ef2`
- SCDS390B pp3–4,6,22,26,31,42–44 (4220202/B).[4] `04291b41a68347fedbbb0776aa44f500eaca65f2ca3af0e022ee60d41c7b1e9f`
- AO3400A rev 3 pp1–2.[5] `e5bfeef6cd3aa209f2e191ba42d5616259e8e7143ff01ed6c532b8ec3b13ab73`
- ST 11265 rev 5 pp1,5,12–13.[6] `8ba7ab4ec1781b7f6052f5999a2304bd611c0ed2b5e8f36ffa5092552932a42e`
- PD-00659 C p1.[7] `1509889690255bbb7e1a88d3aeb722672bd5f9b4d9194688f0e55283e633fa19`
- PO-00001 N p1.[8] `b6fac64d55f133ce74dd85ddddc618c3d5408e9531cb21e660f6a8ef3d8c5408`
- ST DS4260 rev 7 pp1–2,6,12–13,16,18.[9] `bc30154f310cd631043214ed52571daefe04270587ec55072d49a23bd18b9068`
- AO3400A rev 3.1 pp1–2.[10] `9c60d0b6c1ddc7609a4b788a91181468d8ffe6c3e9ba425c3d8ffc5ba88c5033`

## Sources

[1] https://www.onsemi.com/download/data-sheet/pdf/fsusb42-d.pdf
[2] https://www.ti.com/lit/ds/symlink/tlv6700.pdf
[3] https://www.ti.com/lit/ds/symlink/txu0202.pdf
[4] https://www.ti.com/lit/ds/symlink/tmux1511.pdf
[5] https://datasheet.lcsc.com/datasheet/pdf/130876b936da464599428c58fd8de8f6.pdf?productCode=C20917
[6] https://datasheet.lcsc.com/datasheet/pdf/0d3a2ab954b34651a0695e7ccf534db0.pdf?productCode=C7519
[7] https://www.aosmd.com/sites/default/files/res/markings/AO3400A.pdf
[8] https://www.aosmd.com/sites/default/files/res/package/SOT23.pdf
[9] https://www.st.com/resource/en/datasheet/usblc6-2.pdf
[10] https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf
