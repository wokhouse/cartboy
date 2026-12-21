# Pocket 2c.12 | power and control

Codes: C2073319 C49118551 C19725033 C15516 C112133
Refs: U101 U103 U105 U106 Q101

**No reversed package or pin swap found. Two land patterns differ from the maker examples. U106 shares a return path that merits review before freeze.**

I compared 62 numbered pads and 63 paste openings in the native board with the drawings below. The pad nets, part fields, placements and transformed local pads agree with the parts, pins and positions CSVs and `Trial65.pretty`. A simulated 1↔2 swap failed the net comparison on each device. This checks design intent, not the delivered parts.

## Pin 1 and orientation

View each populated face with the screen above the keys. Coordinates in mm start at that face’s upper left. Rear x = 34.5 − front x. Angles are native KiCad values, not feeder rotations. Each Fab diagonal identifies the pin 1 corner. None of these footprints has a silk index or visible reference. Mark pin 1 outside the body and pads. Use the last perimeter pin as a second check.

| Ref and exact part | Face, angle | Pin 1 (x,y) | Toward 2 | Across from 1 | Drawing check |
|---|---|---|---|---|---|
| U101 TPS62826DMQR | front 180° | 11.80,21.15 | up | 6 left | CL, DMQ. Invert Fig 5-1 bottom view vertically to match the top index. [1] |
| U103 CH32X035G8R6 | rear 90° | 4.9825,46.2675 | right | 28 above | QSOP28 dot, not G8U6 QFN. [2] |
| U105 BQ25185DLHR | rear 90° | 24.70,44.04 | right | 10 above | B185, DLH top view. [3] |
| U106 TPS63031DSKR | rear 90° | 20.65,47.75 | right | 10 above | DSK top view. Use CEF per order row. Table 1 also calls the adjustable part CEF, but its order row says CEE. [4] |
| Q101 AO6800 | rear 0° | 32.80,43.50 | up | 6 left | TSOP6 dot and top view, not underside. [5] |

## Contact and process checks

Dimensions in mm use package axes, length across rows × width along row. Mask openings nominally equal copper. Paste margins are zero, including on separate apertures. No drilled hole intersects these apertures. The smallest nominal aperture-to-bore clearance is 0.2625 at U103. Only U105 and U106 use exposed pads (EP). Neither has a via in the EP. TI shows optional vias and requires solder on both EPs. [3][4]

- **U101:** 0.50 pitch. Centers −0.65/+0.45 from body center match DMQ. Pins 1–3 match 0.60 × 0.25. Pins 4–6 expose 1.00 × **0.25** versus TI’s 1.00 × **0.20** opening. Both paste rows match. TI prefers mask-defined lands with ≥0.05 metal overlap all around. The board specifies none. Do not equate paste with mask. [1]
- **U105:** 0.40 pitch, rows 2.10 apart. Ten lands expose 0.50 × **0.25** versus 0.50 × **0.20** in DLH. Gap 0.15 versus 0.20. The local clearance exception permits 0.15. TI prefers copper-defined lands. Paste matches 0.50 × 0.20. EP 11 is 0.90 × 1.50 with one 0.85 × 1.38 window. Rounded area ratio to land is 86.87%, not exactly the drawing’s 88%. [3]
- **U106:** 0.50 pitch, rows 2.30 apart. Copper and paste match 0.60 × 0.25. EP 11 matches 1.20 × 2.00. Two 1.13 × 0.89 windows give 83.70% versus 84%, with a 0.21 web. TI prefers copper-defined lands. [4]
- **U103:** 0.635 pitch matches. WCH shows 3.9 × 9.9 body, 6.0 span and 0.25 leads. Board lands 1.625 × 0.40 span 6.90 overall with 3.65 inner gap. Centered nominal toe allowance 0.45 per side, lateral allowance 0.075. This is an outline comparison, not a maker stencil approval. [2]
- **Q101:** lands match 0.80 × 0.63, 0.95 pitch and 2.40 row spacing. The 3.20 outside span leaves 0.05 per side at 3.10 maximum lead span before placement error. Q101 and U103 use full land paste. [6]

## Electrical checks

- **U106 return:** pin 3 and EP 11 join control ground 9 locally. TI §11.1 recommends separate power and control paths with a nearby join. [4] The B.Cu return from 3/11 must pass the pin 9 neck to reach a ground via. In a copy of the filled copper union, removing x=13.075–13.625, y=45.800–45.810 isolated 3/11 from every via. These are **front** coordinates after subtracting (100,35). A 0.30-wide cut did not isolate them. The measured section was about 0.472 wide, including fill. The local via at (14.70,44.75) also serves C114. This is a shared impedance risk, not an open net or measured instability.
- **U106 straps:** 1 and 10 share CTRL_3V3 as required for fixed 3.3 V. Pins 2/4 reach L102.2/.1. Pins 5–8 share SYS: VIN, EN, PS/SYNC high, VINA. High PS/SYNC disables power save. [4]
- **U105:** 1 SYS, 2 PACK, 10 VBUS. Ground 5 and EP 11 reach In1 through the via at front (11.32,42.99). STAT2/STAT1 are 3/9, not 9/3. Pin 6 TS/MR reaches J102.2. Pin 7 uses R111 130 kΩ for ILIM500 and 4.1 V. Pin 8 uses R112 820 Ω for nominal 300/820 ≈ 0.366 A, not guaranteed delivered current. [3]
- **Q101:** G1/S1/D1 = 1/5/6, CE_GATE/GND/CE_N. G2/S2/D2 = 3/2/4, VBUS/GND/BUCK_EN. [5] RN104 biases the first gate low and /CE high. RN109 biases EN low. A half-turn would put VBUS on the part’s D1 instead of G2 and defeat the intended clamp. Q101 has a ±12 V absolute gate limit, regardless of charger input capability. [5]
- **U101:** adjustable 3 A PSM/PWM variant. EN/PG/FB/GND/SW/VIN = 1–6. Pin 5 reaches L101.1, pin 6 PACK. The OUT sense branch starts inside C102.1 at front (6.10,18.36), then feeds C104 and R101. Pin 2 is open drain. U103 PA5 needs the intended pull-up. PG does not measure current. [1]
- **U103:** 1/28 PC19 DCK/PC18 DIO, 6/7 supply/ground, 8 PC3 reset, 3 PC17 boot pulled low. Pins 9/10/11/13/15 use A0/A1/A2/A6/A4 for pack/CC1/CC2/bus/TS. None uses lot-restricted A3/A7/A11/A15. Pins 25/26 are default PB10 TX1/PB11 RX1. Pin 20 GATE shares PB1/PB5. Do not drive both aliases. Keep 2/4/5 unused and the PC10 boot alias passive. PB6 drives CE_GATE. PB9 drives PULSE through RN103, not directly into EN. [2]

## Open items

1. Resolve the U101 mask strategy and U105 extra exposed width with the assembler. Check final mask registration, dams and paste transfer. TI’s 0.125 mm stencil example gives U105 an aperture-to-wall area ratio of 0.596 for R0.05 corners, versus 0.745 at assumed 0.100 mm thickness. These are calculations, not process limits. [1][3]
2. Review U106 return separation and thermal spreading. Check the as-built EP joints, temperatures, switching noise, startup and clamp behavior before relying on them. Check C101/C102 effective values against 3/10 µF after bias. [1][4]
3. Check actual lot, package marks, placement preview and first article. No catalog, production film, firmware, thermal or powered qualification here.

## Drawing record

PDF page numbers. SHA-256 covers original bytes.

- [1] TI SLVSEF9I pp3, 14, 22, 27, 32–34. DMQ0006A 4222645/E. `8a309f2a40486a380242d3f178eb4bda3ef4dca3deca647fa82f763d14866f63`
- [2] WCH V2.3 pp13, 16–19, 22, 36, 38 §4.4. `a3f2a0f66cfc75368ed5d71b44cfba0d18170efe1a3295bc90a8b647a4913aba`
- [3] TI SLUSF65B pp4, 7, 16, 23, 26, 29–31. DLH0010A 4226298/A. `c73ed7d63e6532bb05e26df30edd37c6ac2de310c1222a84a77625e15e133684`
- [4] TI SLVS696D pp3, 17, 19, 24–26. DSK0010A 4218903/C. `7332b6b39605281419571ff4564e6bda5217dbaa2458b77b130bb81956d20a54`
- [5] AOS AO6800 Rev 5.1 p1. `3aee61d24655b16584ecbbf312ae3c4714003166c190bfc2c77715da2e467afc`
- [6] AOS PO-00002 I p1, metric drawing. `a1b295a16a130158fc30129dfd13e11e15f0bfb4b203ba30c7d44e6e922f45fc`

## Sources

[1] https://www.ti.com/lit/ds/symlink/tps62827a.pdf
[2] https://file.wch.cn/download/file?id=443
[3] https://www.ti.com/lit/ds/symlink/bq25185.pdf
[4] https://www.ti.com/lit/ds/symlink/tps63031.pdf
[5] https://www.aosmd.com/sites/default/files/res/datasheets/AO6800.pdf
[6] https://www.aosmd.com/sites/default/files/res/packaging_information/TSOP6.pdf

Board identity (added at reconciliation): `2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557`, covered by the 2c.12 input manifest.
