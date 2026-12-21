# Pocket 2c.12 · 07-caps · independent desk review

Codes: C1548 C1525 C15850 C309062 C82453 C1779 C85980
Refs: C1 C2 C10 C11 C12 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C3 C4 C5 C6 C7 C8 C9 C24 C25 C26 C30 C33 C34 C27 C28 C29 C31 C32 C107 C110 C111 C112 C113 C114 C115 C101 C102 C104 C106 C108 C109

**Resolve C16 before freeze.** RP2354A pin 23 has 100 nF, not the recommended second 4.7 µF. No reversed or missing capacitor pair found. The clearest assembly question is the short 1210 land, not rotation.

## Electrical findings

- **Recommendation gap, not a proved failure.** Release 9 [21] §§6.1.3, 6.3.8.1 calls for 100 nF at the nearer DVDD pins and recommends 4.7 µF at the far pin, specifically QFN-60 pin 23. C15/C16/C17 at 6/23/39 are all 100 nF. C16.1 is 1.27 mm from U1.23, C5.1 is 10.05 mm away (pad centres). C5 is the only 4.7 µF on CORE_1V1, at the regulator. Resolve against the newer silicon guide rather than relying on the minimal example [9]. Figure 152 [21] shows pin 1 as IOVDD and 54 as QSPI_IOVDD despite Table 1679's IOVDD list. C6–C14 cover 1/11/20/30/38/45/44/53/54 individually. The 16 V bypasses differ from the example's 25 V, not a known rating violation.
- **C3/C4/C5:** front like U1 and L1. Correct nominal VIN / filtered AVDD (R2 33 Ω) / output roles [9][21]. §6.3.8.2 says CIN should be ≥4.7 µF, ≤50 mΩ. COUT must be 4.7 µF ±20%, ≤250 mΩ and ≤6 nH. It does not define the bias test here. Nominal values match. Operating margin does not follow: [1] p3 gives about 1.6 µF at 3.21 V (also near 3.20 V for C4), 3.76 µF at 1.1 V, already at the lower COUT edge. Read the 25 °C raster at x=202/105, y≈165/101, with x=55–375 for 0–7 V and y=73–213 for 0 to −100%. AC legend clipped. Not guaranteed. Derating 1 [20] suggests ~70% of rating at 85 °C (4.41 V), above nominal VIN.
- **Y1:** C1 on XIN/Y1.1 and C2 on Y1.3 before R1, not directly on U1.22. Series load 7.50 pF (7.125–7.875 pF initial), leaving 2.50 pF nominal parasitics for 10 pF [9]. Not a startup or frequency test.

### Converter checks · µF unless stated

Samsung [14][15][16][17]: exact packaging list, sorted DCBias/DeltaC points, linear interpolation, nominal × (1 + Δ%/100). Typical at 25 °C, 1 kHz/1 Vrms except 22 µF at 120 Hz/0.5 Vrms. Values apply to named parts only.

- U2 [10]. R17/R18 give 0.5×(1+976/180) = 3.211 V. L2 1.5 µH with C21–23 66 nominal, ~61.59 biased, inside Table 1's anticipated 33–79.2. C18/19 ~11.86 total at PACK 4.1 V. C20 and C114 are each 0.1 nominal at U2.1 and U106.8 respectively (0.22 ceiling on the individual VINA bypass [10][11]). Both share bulk input nets, not isolated banks.
- U105 [12]. R111 130 kΩ selects 4.1 V. C110 IN ~3.20 at 5 V, C111 SYS ~5.48 at regulated 4.5 V, C112 BAT ~3.59 at 4.1 V. All three individually screen above the >1 effective target. SYS nominal 20.1 including C113/114 vs 100 maximum. Primary IN/SYS parts meet the 25 V recommendation. **C27 on VBUS and C114 on SYS are 16 V**, not 25 V. No conflict at 5 V nominal. Do not extend C27 to the charger's 18 V operating entry or 25 V absolute limit. §5.4 lists 5.5 V max IN. VBUS total 4.8 nominal, not an inrush result.
- U106 [11]. C113 10 nominal (~5.48 at 4.5 V) vs ≥4.7 recommended. C115 10 nominal (~6.95 at 3.3 V) matches the nominal recommendation, not 10 effective. C107 adds ~3.94 on CTRL_3V3 but serves U117 locally.
- U101 [13]. C101 ~5.93 at PACK 4.1 V vs 3 effective minimum. With n=0/1/2 ideal grounded 100 kΩ legs of RN109 and others floating, OUT = 0.6×(1+10.2/2.67+0.102n) = 2.892/2.953/3.015 V. C102 ~21.02/20.93/20.83, above 10 effective and within Table 8-3's 14.3–26.4 for 470 nH/22. C104 spans OUT–FB like R101, not OUT–GND. Eq. 5 gives 4.49/4.61/4.73 nF vs fitted 4.7 ±5% (4.465–4.935). Not a control-loop proof or a claim about actual selector states.

## Physical check

Board `2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557`. KiCad 10.0.6 in-memory read. All 47 fitted values, MPNs, candidate codes and footprint names match parts.csv. All 94 numbered pads match pins.csv after checking unique net leaves and peer membership. No routed-continuity claim. F/B = 26 front / 21 rear, display up, USB left/right respectively. Arrow points **from pad 1 to 2** viewed from that face (subtract 100,35 mm, y down, rear x′=34.5−x). Named net on 1, GND on 2 except C104. Its front x positions 10.175/11.725 at y 18.36 give two mismatches if numbers swap.

- **C1548** XIN C1:F↓ · XTAL_RET C2:F←
- **C1525** SYS_3V3 C6:F↓ C7:F↓ C8:F→ C9:F↑ C10:F↑ C11:F↑ C12:F↑ C13:F← C14:F← C25:B↓ C28:B→ C29:F→ C30:B→ C31:F→ C33:F↑ · CORE_1V1 C15:F↓ C16:F→ C17:F↑ · PACK C20:B← · VBUS C27:B→ · CTRL_3V3 C34:F↓ C106:B↓ C109:B← · RESET C108:B↓ · SYS C114:B←
- **C15850** PACK C18:B↓ C19:B↓ C101:F→ · SYS_3V3 C24:B← C26:B↓ C32:F← · SYS C111:B↓ C113:B↑ · CTRL_3V3 C115:B↓
- **C309062** SYS_3V3 C21:B↓ C22:B↓ C23:B↓ · OUT C102:F↑
- **C82453** SYS_3V3 C3:F↑ · REG_AVDD C4:F← · CORE_1V1 C5:F↑
- **C1779** CTRL_3V3 C107:F↓ · VBUS C110:B← · PACK C112:B→
- **C85980** OUT→FB C104:F→

All are nonpolar two-end ceramics. Maker perspective drawings show opposing wrap ends, no unique pin 1, actuator, exposed pad, anchor or mating keepout. End-for-end rotation changes no function. A quarter-turn misses the pair. No polarity label warranted. FH N/T = nickel barrier, tin finish per structure, 7-inch tape. Samsung C/E = cardboard/embossed 7-inch, Cu ends with Sn finish. Murata D = 180 mm paper tape, GRM Ni/Sn family [18].

|Code × qty|Exact part · nominal, tolerance, dielectric, VDC|L × W × T mm (± applies to all unless split) · end band mm|Maker|
|---|---|---|---|
|C1548 ×2|0402CG150J500NT · 15 pF 5% C0G 50|1×0.5×0.5 ±0.05 · 0.20–0.30|[4][5]|
|C82453 ×3|GRM155R60J475ME47D · 4.7 µF 20% X5R 6.3|1×0.5×0.5 ±0.10 · 0.15–0.35|[1]|
|C1525 ×25|CL05B104KO5NNNC · 100 nF 10% X7R 16|1×0.5×0.5 ±0.05 · 0.15–0.35|[3][14]|
|C15850 ×9|CL21A106KAYNNNE · 10 µF 10% X5R 25|2×1.25×1.25 ±0.20 · 0.20–0.70|[6][15]|
|C1779 ×3|CL21A475KAQNNNE · 4.7 µF 10% X5R 25|2×1.25×1.25 ±0.15 · 0.20–0.70|[7][17]|
|C309062 ×4|CL32B226KAJNNNE · 22 µF 10% X7R 25|3.2±0.30 × 2.5±0.20 × 2.5±0.20 · 0.30–0.90|[2][16]|
|C85980 ×1|GRM1885C1H472JA01D · 4.7 nF 5% C0G 50|1.6×0.8×0.8 ±0.10 · 0.20–0.50|[8]|

### Land deviations · recommendations, not absolute limits

All dimensions mm. A/B/C = inner gap / one land along body / transverse width, as in reflow diagrams. Pitch = A+B. Native rounded rectangles on component-side copper, paste and mask, zero effective expansion. Copper dimensions, corner radius and pitch agree with resolved libraries, not necessarily with maker guidance. C1–34 use Capacitor_SMD, C1xx use Trial65. Paste follows each pad, not a rectangular area guarantee.

|Inch|Board A/B/C · pitch · span|Radius standard / Trial65|Maker comparison|
|---|---|---|---|
|0402|0.40/0.56/0.62 · 0.96 · 1.52|0.14 / 0.05|FH ±0.05 [5] and GRM15 ±0.10 [18]: 0.30–0.50/0.35–0.45/0.40–0.60. B/C high 0.11/0.02. Samsung 1005 ±0.05 [19]: 0.36–0.44/0.49–0.57/0.51–0.59. C high 0.03.|
|0603|0.65/0.90/0.95 · 1.55 · 2.45|— / 0.05|GRM18 ±0.10 [18]: 0.60–0.80/0.60–0.70/0.60–0.80. B/C high 0.20/0.15.|
|0805|0.90/1.00/1.45 · 1.90 · 2.90|0.25 / 0.05|2012 ±0.20 [6][19]: 0.83–0.93/0.91–1.01/1.35–1.45 fits 10 µF. ±0.15 [7]: 0.81–0.91/0.90–1.00/1.30–1.40. C high 0.05 for 4.7 µF.|
|1210|1.80/1.15/2.70 · 2.95 · 4.10|0.25 / 0.05|3225 ±0.30 [19]: 1.69–1.81/1.32–1.44/2.74–2.86. B/C short 0.17/0.04. Even ±0.20 row wants B ≥1.29 and span ≥4.22.|

**Version conflict:** [2][3] §5-4 legacy reflow rows give 3225 A 2.00–2.40, B 1.00–1.40, C 1.80–2.20 and 1005 ±0.05 B ≤0.47, C ≤0.55. Neither clears these patterns. Prefer the newer [19] screen pending exact production guidance. Do not use the reliability-test PCB. The 1210 span remains larger than the 3.50 maximum body. A recommendation miss does not prove an open joint.

## Open items

1. Resolve far DVDD decoupling and confirm how Raspberry Pi specifies bias and parasitics. Check return paths, regulator transients, oscillator startup, temperature, aging, ripple and actual lots. No guaranteed effective minima or power tests here.
2. Confirm reflow lands and actual stencil, especially C21–23/C102 and oversized C104. Check wetting, solder balance, bending cracks and two-sided retention. Maximum 1210 height 2.70 vs 2.50 in models.csv before solder. No physical fit, film or process signoff.
3. Candidate codes are board/CSV identities only. Supplier mapping, substitutes, reel orientation and lot approval remain separate for all seven. No independent validation of every downstream load or GPIO mode.

PDF page indices unless noted, SHA256 for drawings.

## Sources

[1] https://img.eecart.com/erp/file/part/spec/GRM155R60J475ME47D-Murata.pdf — Murata GRM155R60J475ME47, 2020-05-07 pp1–3, D + DC plot. `c8d1e056201143580a4b8f06ef4e51adb8644e18b49e99d555ad7d0455e167e2`
[2] https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL32B226KAJNNNE_Spec.pdf — Samsung CL32B226KAJNNNE, effective 2013-03-01 pp1–2,22,32. `c7f3dd67557d6601083fbed418ee7de6e34ed537f8bb75be13af761a41fc5311`
[3] https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL05B104KO5NNNC.pdf — Samsung CL05B104KO5NNNC, effective 2013-03-01 pp1–2,22,32. `15246a554bc21ea32ddc8f4a217d7c18822dd84ab6cfbbd9ff02612b3d0572d9`
[4] https://www.fhcomp.com/en/product_info/?prod_code=0402CG150J500NT — FengHua 0402CG150J500NT, Characteristic / Size. `HTML`
[5] https://www.fhcomp.com/uploads/20260922/110905_General%20Series%20Multi-layer%20Ceramic%20Capacitors-A0006.pdf — FengHua General Series A0006, A0006 PDF pp3–4,28. `fcbcad908c6c321869c5ef7948315c2fe84700c50cf2e2e415e12de023482b2a`
[6] https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/5545/CL21A106KAYNNNE%20Spec.pdf — Samsung CL21A106KAYNNNE, 2023-06-02 pp1–2,24,34. `8921d5828082edacfe5c7517d142ac66c31904ad81524c8333f7341d2ff7ae47`
[7] https://media.digikey.com/pdf/Data%20Sheets/Samsung%20PDFs/CL21A475KAQNNNE_Spec.pdf — Samsung CL21A475KAQNNNE, undated pp1–2,22,32. `a6d7af70de336658898248bfddc17a26113b7bc42a88bfcca7510cc17c474256`
[8] https://datasheet.octopart.com/GRM1885C1H472JA01D-Murata-datasheet-149523126.pdf — Murata GRM1885C1H472JA01, 2020-06-06 pp1–2. `2284a537e4ef3f2937c176244df5db6af4a191f283d0b58ef2dd703eabb1d4c1`
[9] https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf — RP2350 hardware design, release 3 PDF pp8–9,14,23. `cef88bc7d87e67b4262ee15f2b94b03566667143f4e8daf6931828bef6408059`
[10] https://www.ti.com/lit/ds/symlink/tps63020.pdf — TI TPS63020, SLVS916I pp4,13,15–16. `d117773bb7370fd79377bc70ce987eec3469ea5979547a09df52fca5f95b2e69`
[11] https://www.ti.com/lit/ds/symlink/tps63031.pdf — TI TPS63031, SLVS696D pp3,12. `7332b6b39605281419571ff4564e6bda5217dbaa2458b77b130bb81956d20a54`
[12] https://www.ti.com/lit/ds/symlink/bq25185.pdf — TI BQ25185, SLUSF65B pp4–7,16,21. `c73ed7d63e6532bb05e26df30edd37c6ac2de310c1222a84a77625e15e133684`
[13] https://www.ti.com/lit/ds/symlink/tps62827a.pdf — TI TPS62826, SLVSEF9I pp12–14. `8a309f2a40486a380242d3f178eb4bda3ef4dca3deca647fa82f763d14866f63`
[14] https://product.samsungsem.com/mlcc/CL05B104KO5NNN.do — Samsung CL05B104KO5NNNC data, package list + DCBias. `HTML`
[15] https://product.samsungsem.com/mlcc/CL21A106KAYNNN.do — Samsung CL21A106KAYNNNE data, package list + DCBias. `HTML`
[16] https://product.samsungsem.com/mlcc/CL32B226KAJNNN.do — Samsung CL32B226KAJNNNE data, package list + DCBias. `HTML`
[17] https://product.samsungsem.com/mlcc/CL21A475KAQNNN.do — Samsung CL21A475KAQNNNE data, package list + DCBias. `HTML`
[18] https://cdn-reichelt.de/documents/datenblatt/B300/MURATA_MLCC_ENG_TDS.pdf — Murata chip monolithic ceramic capacitors, C02E-19 printed pp17,158 Table 2. `4f4e005df418074f70e6f53cc4c5bc789a0e9b3984b3b358bf2d511a29d91a77`
[19] https://www.samsungsem.com/resources/file/global/support/product_catalog/MLCC_2512.pdf — Samsung MLCC December 2025, Dec 2025 p48 Reflow. `99f87a705209ab4e097df75e0bdaf61cb7abd162b60e88fdb376d121f952e0b7`
[20] https://datasheet.chipsmall.com/GRM155R60J475ME47D/391096.pdf — Murata C02E symbol guide, C02E Nov 2017 PDF p5 Derating 1. `4d4b3a4dd6c6e4661e27f37a10df93d608c30ccaffdfceea33787086650ed33a`
[21] https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf — RP2350 data sheet, release 9 PDF pp401–402,411–413,1331,1335–36,1342. `b048edd5bed92643912697e04c70f3e482c9b7db88375863d21faf1cae09c537`
