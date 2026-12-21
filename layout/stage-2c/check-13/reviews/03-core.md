# 2c.12 · core, clock, magnetics and sound

Codes: C41378174 C20625731 C42411119 C3033018 C15483 C910544
Refs: U1 Y1 L1 L2 U2 U3

**Escalate the core converter layout and audio land pattern before freeze.** No pin swap or reversed net pair found. That does not clear assembly. The L1 winding direction matters even if continuity passes.

Scope: `pocket-12/Pocket.kicad_pcb` (SHA-256 `2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557`), `parts.csv`, `pins.csv`, local footprints. KiCad 10.0.6 in-memory board, saved fills, no refill. All 101 distinct ref/pad keys match after removing sheet prefixes and mapping individual unconnected nets to NC; repeated U2.15 shapes checked together. No tracks/vias on the ten scoped open nets. Dimensions in mm; **component-side** views, display up, y down; subtract (100,35) then mirror x about 17.25 for rear. Coordinates below are pad centers, not placement angles.

## Core and clock

**U1 · RP2354A** — front, dot lower left, 1 (10.05,14.60) → 15 rightwards; 16 up right side. QFN-60 7×7, not 80-pin or flashless. [1] Figs 2, 147–148, 152; §§14.3–14.4, Tables 1675–79. Copper pitch/width/gap 0.40/0.20/0.20, grounded exposed pad (EP) 61 square 3.40 match. Length 0.80 vs 0.875 recommended; outer/inner spans 7.70/6.10 vs 7.75/6.00. 0.875 follows from the spans; Fig 148 also labels the corner offset 0.975. Still covers nominal 0.40 terminal radially; review toe/heel margin. Nine rounded 0.91-square paste windows, 61.0% area.

- [1] Table 1679 duplicates 54 under IOVDD and QSPI_IOVDD and omits 1. Both top views put IOVDD at 1 and QSPI_IOVDD at 54. Board powers both: 1/11/20/30/38/45, ADC 44, VIN 49, USB/OTP 53 and QSPI_IOVDD 54 on SYS_3V3; 46 via 33 Ω/C4 4.7 µF, 47 GND, 48 LX, 50 feedback from C5 to DVDD 6/23/39. USB 51−/52+ through R9/R10 27 Ω respectively. 24/25 SWCLK/SWDIO to TP3/4, 26 RUN_N to TP5 with 10 kΩ pull-up.
- 2 MB stacked flash shares 55–59 (SD3/CLK/SD0/SD2/SD1); correctly left unrouted, **not** spare GPIO. 60 SS → R3 1 kΩ → TP6 BOOT_N: low at reset selects BOOTSEL; no external flash required. Confirm actual variant/stepping, not just dot. GPIO0/1 card CS/bus sense, 2–7 directions/A/B, 8/9 UART1 TX/RX, 10/11 Select/Start, 12–15 audio, 16/18/19 SPI0 RX/clock/TX, 17 panel CS, 20–26 D1–7, 27–29 DC/reset/backlight fit [1] §1.2.3; firmware must arbitrate shared bus and generate I²S.

**L1 · AOTA-B201610S3R3-101-T** — front. **White dot down on 1 (4.60,9.65), CORE_1V1; not up on 2 (4.60,7.65), CORE_LX.** Rotate [1] Fig 26 with U1; the dot goes to COUT. [6] p4 winding-current sketch is not an instruction to mark LX. 2.0×1.6×1.0 max height, 0.60±0.20 ends; lands 1.0×1.6, gap 1.0 exactly. [6] p1 shielded 3.3 µH M, 140 mΩ max, 20 V, 30%-drop Isat 2.8 A typ (2.4 under “Max”, not a guaranteed minimum). Exact recommended part [1] §6.3.8, target ±20%, ≤250 mΩ, ≥1.5 A saturation.

**Layout departure, not just missing silk:** [1] §§6.1.3, 6.3.8, Figs 26–27. Correct side and feedback at C5, but 0.21-wide LX takes 6.16 mm around C3/C5. In1.Cu GND covers 1.60 mm² under *each* L1 land and overlaps all six LX segments instead of the requested cutout. Union of saved F.Cu ground fill, tracks, pads and via annuli minus bores: C3/C5 share one via at (4.85,8.65) **under L1**, not two adjacent returns. U1.47 and EP share a separate front island with one via at (15.36,11.16); C4 returns separately. Rework or validate this loop against the reference. Far DVDD 23 has C16 100 nF, not the recommended additional 4.7 µF. Confirm effective CIN C3 ≥4.7 µF/≤50 mΩ and COUT C5 4.7 µF ±20%/≤250 mΩ/≤6 nH, not just nominal BOM values.

**Y1 · ABM8-272-T3** — front, long axis vertical. 1 lower right (23.45,13.10) XIN → 2 above GND; 3 upper left XTAL_RET via R1 1 kΩ to XOUT; 4 GND. Half-turn equivalent; quarter-turn wrong. Chamfer can be 1, 3 or 4 [5] printed pp2,4, top vs underside. 3.2×2.5, contacts 0.90×0.70 nominal. Along long/short axes board pads 1.40×1.20, gaps 0.80/0.50 vs **family** [9] p2 1.30×1.05, gaps 1.00/0.70; exact drawing lacks land recommendation. 12 MHz, 50 Ω max ESR, 200 µW max; C1/C2 15 pF give 7.5 pF plus parasitics, need 2.5 pF for 10 pF. XIN track sum 9.88 mm. [2] Fig 10 and §4.1 tune 1 kΩ at 3.3 V, explicitly require testing at other voltages. Check cold start, drive and frequency at actual rail corners.

## Game supply and sound

**U2 · TPS63020DSJR** — rear, PS63020, dot upper left 1 (23.95,4.62) → 7 down, 8 bottom right. [3] pp4,6,13–16,23,27,31–33. Input 1.8–5.5 V (allow 2.0 V for startup); 1 VINA/10–11 VIN/13 PS-SYNC to PACK (forced PWM), 2 ground, 3 FB, 4–5 output, 6–7 SW_B, 8–9 SW_A, 12 EN via SW1.2 with R5 100 kΩ down, 14 open PG permitted. C18/19 2×10 µF, C20 100 nF, C21–23 3×22 µF nominal align. Check Table 1 derating assumptions (L −30%, C −50%). R17/R18 976/180 kΩ: 0.500(1+976/180) = 3.211 V. 495–505 mV and opposing 0.1% errors alone give 3.174–3.249 V. Low end leaves **39 mV** over USB/OTP minimum, **32 mV** over VREG_AVDD after illustrative 200 µA × 33 Ω [2] §2; excludes line/load, ripple, trace loss and transient droop. [1] Table 1688 and §14.3 together imply 2.97–3.60 V at stacked-flash supply; 3.135–3.63 V at 46/53. Measure at pins.

DSJ 3×4. 0.24×0.60 rounded lands, 0.50 pitch, 0.26 gap, rows 2.80 match 4210895-2/E. PGND 15 must be soldered: 1.58×2.85 plus eight overlapping 0.23×0.85 fingers, pitch 0.46, total length 4.40. TI shows **0.20** fingers (0.23 is center offset). Paste 4×0.66×1.25 plus 8×0.20×0.85 = 4.66/5.9335 mm², 78.5% vs example 81% on 0.125 stencil. Zero nominal mask expansion vs example +0.07. No central vias vs optional 15×Ø0.20. Review thermal path and noise: pin 2 and EP share rear copper, R18 ground on another rear island, not a demonstrated quiet local sense return [3] §10.

**L2 · XFL4020-152MEC** — rear, pad 1 right (26.535,11.22) SW_A to U2.8/9, 2 left (24.165,11.22) SW_B to U2.6/7. [4] pp1,3: 4.0±0.3 square, 2.10 max height, tin-silver over copper, C reel. Contacts 0.82±0.05 × 3.25 typ length; 0.98×3.40 lands on 2.37 centers (gap 1.39) exactly. Stripe marks short winding start; favor high-dv/dt end for EMI. Both ends switch across buck/boost; 180° not an electrical reversal, 90° mislands. Document stripe convention. 1.5 µH ±20%, 15.8 mΩ max, 20 V. Use [4] 4.1/4.4/4.6 A at 10/20/30% drop, **not** 5.1 A from [3] Table 2. Verify peak plus 20% reserve at minimum loaded PACK, hot derating and effective capacitance.

**U3 · MAX98357AETE+T** — rear, +AKK lower-left index, 1 (8.58,32.0475) → 4 right. [8] pp7,15,17–18,28–29,33–38. A = I²S, not B; supply 2.5–5.5 V. GP12/13/14 → DIN1/BCLK16/LRCLK14; GP15 → SD_MODE4, R8 1 kΩ down. >1.50 V left, <0.08 V guaranteed shutdown; verify low during reset and GPIO drive (~3.25 mA high). GAIN2 to VDD = 6 dB. 7/8 supply, 3/11/15 and EP17 ground, 5/6/12/13 open. 9 OUTP → J3.1, 10 OUTN → J3.2: **floating pair, neither ground**. Verify speaker >10 µH, 0.16-wide switched output routes, bypass loop (C25 100 nF supply pad 3.69 mm from pin 7; C26 10 µF 1.98 mm), and LRCLK start within half a frame of BCLK. At 256 kHz follow all seven startup steps [8] p18, added after [7].

**Wrong pattern reference:** embedded description names T1633-5/90-0032; [8] specifies T1633+4/21-0136 and [10] 90-0031 C. Pitch 0.50 and ground square 1.23 agree; package slug 0.95–1.25. Board width × length 0.25×0.825, row centers 2.875, gap 0.25 vs recommended 0.30×0.80, 2.85, gap 0.20. All three dimension deltas exceed drawing note 3 ±0.02. Same inner span 2.05; not proof of failure. Resolve with exact pattern or assembly approval. Four rounded 0.50-square windows, 62.6% area; confirm EP heat transfer to plane.

## Still open

All six refs hidden. Retain U1/U3 pin-one polygons; add unmistakable L1 dot and U2 pin-one cue (neither footprint has silk), Y1 axis, L2 stripe convention and indexed assembly views. Label service BOOT/RUN/SWD, game-only power and speaker +/− where accessible. Check actual reel orientation, placement preview, printed legibility, wetting and EP voids. Native pads show zero paste/mask margins, full perimeter/passive paste, no via bore in paste; percentages are aperture union over EP land union, not solder yield. No films, catalog identity, lot, assembly or powered behavior verified.

## Drawing key · SHA-256

- [1] Raspberry Pi RP2350 release 9, §§1.2, 6.1, 6.3.8, 14.1–4, 14.8–9  `b048edd5bed92643912697e04c70f3e482c9b7db88375863d21faf1cae09c537`
- [2] Hardware design with RP2350 release 3, §§2–4  `cef88bc7d87e67b4262ee15f2b94b03566667143f4e8daf6931828bef6408059`
- [3] TI SLVS916I, DSJ drawing 4210895-2/E (02/16)  `d117773bb7370fd79377bc70ce987eec3469ea5979547a09df52fca5f95b2e69`
- [4] Coilcraft 745, revised 03/10/26, pp1,3  `6dca915ac1daa47210f7708a7540221ffef4f34a88a8621c94bd50cdf48647e6`
- [5] Abracon 456603 B, printed pp2,4,6  `aead22b6bd9d6f8ad4472352f70fce3ade633e90b9772ba80fabe8fd0856ae91`
- [6] Abracon rev A (9/13/2024), pp1,4  `b15dcb32224c50ddf5c7643358bdef49177b451d72933d7fbb02f3756aca7827`
- [7] Maxim 19-6779 rev 7, pp15,18,29,34–35 (legacy)  `abac92d3522a204f093c911257c0e0ffa958d8f8acc1da3103a291d0403e8cd9`
- [8] ADI 19-6779 rev 16, pp7,15,17–18,28–29,33–38  `dea228ad619901d34c2f5f106243bdb9b9e95e38989d4d66fd6c6c489bfa6f1c`
- [9] Abracon ABM8, revised 07-29-20, p2 (family only)  `564ac331d8bf38b4ae1222444b0d9cfea3a6ba29148a8be906b2e0ffe40471d8`
- [10] Maxim 90-0031 C, sheet 1/1, rendered drawing and notes  `5661318725986f79e664adb5fd24d80c2b444c1d48d3aa4c1b0d51ebfa53f4c8`

## Sources

[1] https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf
[2] https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf
[3] https://www.ti.com/lit/ds/symlink/tps63020.pdf
[4] https://www.coilcraft.com/pdfs/xfl4020.pdf
[5] https://abracon.com/datasheets/ABM8-272-T3.pdf
[6] https://abracon.com/datasheets/AOTA-B201610S3R3-101-T.pdf
[7] https://cdn-shop.adafruit.com/product-files/3006/MAX98357A-MAX98357B.pdf
[8] https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf
[9] https://abracon.com/Resonators/abm8.pdf
[10] https://www.analog.com/media/en/package-pcb-resources/land-pattern/tqfn/90-0031.pdf
