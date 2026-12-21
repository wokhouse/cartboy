# 03 · protected pouch and harness | Pocket 2c.08

**No finished stock pack verified.** Keep `LPHD7725030` only as a **custom feasibility lead**: 450 mAh and 15C describe the cell, not a protected pack with bonded temperature sensor and correct plug.[14][30]
Screen for one protected 1S assembly with factory AUH harness: **26 × 33 × 7.7 mm** trial body, **3.723 A** discharge stress, **≥407 mA** charge acceptance. Only thickness has explicit flexibility here.[3][5][7]
The clearest counterexample is `LPHD8020030`: 5.25 A by cell arithmetic, **2 A peak** on the actual protected drawing, 1.723 A short of the combined stress case.[14][22][7]
Extra rear depth cannot fix the current rating, wrong plug or a lead that cannot turn at the case edge. Hold battery selection, connection and charge; no pack-specific veto on a disconnected PCB-only trial. No release or design change.

## What the maker actually offers

Body = width × length × thickness in mm; drawing maxima exclude free leads and plug. Listings do not guarantee finished bounds. PCM = protection circuit module; NTC = negative-temperature-coefficient thermistor. Currents are pack ratings unless marked. C-rate × capacity in Ah gives amperes.

| Assembly / evidence | Body | Max charge | Discharge | Disposition |
|---|---|---:|---|---|
| LiPol `LP602530` 400 mAh, Molex 78172-0003 drawing | 25.5 × 31 × 6.3 | 200 mA | 0.40 A continuous | Body fits the box; **fail** both currents, 30 AWG, wrong plug and 10 kΩ B3380. PCM; three leads, 50 ±3 mm. Return not established.[24] |
| `LP602530` 400 mAh, JST PHR-3 listing | 25 × 31 × 6 listed | 200 mA | 0.40 A max | **Fail** currents and plug. PCM and 10 kΩ advertised but prose says two wires; no cavity proof. Stock lead time conditional, not inventory. Do not import the Molex drawing.[23] |
| LiPol `LPHD8020030` 350 mAh, PCM drawing | 20.5 × 32 × 8.3 | 700 mA | 1.50 A standard / 2.00 A peak | **Fail** even with depth relief. No NTC, two 30 AWG leads; overcurrent detection 2–2.5 A after 8–16 ms. Not a 15C assembly rating.[22] |
| LiPol `LP802530` 600 mAh / `LP902530` 650 mAh, PCM drawings | 25.5 × 32 × 8.3 / 25.5 × 32 × 9.3 | 300 / 325 mA | 0.60 / 0.65 A continuous | **Fail** currents and harness; NTC explicitly absent, two leads. Both exceed trial thickness.[17][16] |
| YDL `902530` 700 mAh, retail listing | 25 × 32 × 9 incl. PCM | 350 mA | 0.35 A | **Fail** 0.5C max both ways; 26 AWG PHR-2, no TS contact. Different product from LiPol.[25] |
| `THOR-802530` 600 mAh, configurable | 25 × 30 × 8 bare; ~32 long with PCM | 600 mA | 0.60 A continuous | **Fail** published continuous screen; NTC optional. No qualified pulse or finished max. Higher-rate option needs engineering review.[19] |
| LiPol `LPHD7430085` 2 Ah, PCM + NTC drawing | 30.5 × 87 × 7.7 | 2000 mA | 2.5 A standard / 5 A max | **Fail** by 4.5 width and 54 length. Molex 43645-0300, 22 AWG callout, not the AUH harness. Its 6–6.5 A trip with 8–16 ms delay does not protect a 5 A path by rating alone.[12][11] |

**Cell rows, not assemblies.** `LPHD7725030` (25 × 30 × 7.7) leaves **1 × 3 × 0 total** before unlisted additions.[14][3][5]
`LPHD8125030` has the same footprint, capacity and rate but is 8.1 thick; neither row establishes protection, charging limit, loaded voltage or connector.[14]
At 450 mAh the unrounded screens need ~8.27C discharge and ~0.903C charge; even a hypothetical 0.5C charge limit would miss by 181.5 mA.[14][7][8]
The 6.75 A label product is neither demand nor permission to pass that much through J102.[14][11]
`LPHD5523024` (23 × 24.5 × 5.5) misses by 0.123 A even taking 180 mAh × 20C at face value.[15][7]
LiPol offers custom wiring but lists **ADHR-03V-H**, not proof of a stocked **AUHR-03V-H** pack. No adapter, re-crimp or bare-cell substitution assumed.[26][6]

## Mechanical acceptance: two independent limits

- **Body:** both boards show the same `User.3` gauge, x 0.6–26.6, y 1.2–34.2 relative to front upper left (100,35).[28][3]
  The 2c.05 trial assumes 7.7 height from rear z 6.25, not a guaranteed 2c.07 cavity.[5]
- **Depth:** for installed thickness T, the gap under the overlapping cylinder is `20.95 − 10.5/2 − 6.25 − T = 9.45 − T`.[5]
  At T = 7.7 / 8.3 / 9.3 the nominal gaps are 1.75 / 1.15 / 0.15; 9.45 means contact, **not** usable thickness.[5]
  Preserving 1.75 at 8.3 / 9.3 would imply 27.55 / 28.55 rear reach instead of 26.95 before walls if only axis depth followed the extra thickness. No such fit is verified.[5]
- Bound wrap, PCM, tabs, sensor, root, insulation, retention, tolerances, movement and end-of-life growth within 26 × 33 with positive clearances and no pouch compression. Check heat, vent and removal. The two modeled leads in the 2c.05 wire study run from `P101/P102` to the socket, **not** J102.[5][29]
- **Lead exit:** J102 is unchanged at rear (3.31,22.08), wires toward decreasing board x.[4][28][11]
  JST pp.2–3 reference outlines: right pad edge `3.31 + 2.15 + 1.05/2 = 5.985`; inferred plug exit `5.985 − 0.55 + 0.2 − 5.2 ≈ 0.435`.[3][11]
  That leaves **1.935** to the trial *outside* at x = −1.50.[3][11]
  For a straight exit then a 90° turn parallel to the wall, straight + centreline radius ≤ **1.355** at 1.16 OD before wall, clearance or drift.[3][11]
  This is not bend permission. Require actual straight, radius, lead length with datums, strain relief and vertical mate/unmate sweep. Extra depth alone does not prove the turn.

## J102 acceptance at the plug

`BM03B-AUHKS-GA-TB(LF)(SN)` → `AUHR-03V-H`.[1][6][11]
JST p.2 mounting surface, terminal lands right, wires left: 1 at top, then 2, 3.[11]
In the **front** board datum looking through to the back, all three land centres have x 5.46; y decreases 23.58 → 22.08 → 20.58. Do not transfer this to the wire-end view.[3][4]

| Circuit → mating cavity | Board net / required function | Crimp | AWG / insulation OD mm | Simultaneous A |
|---|---|---|---|---:|
| 1 → 1 | PACK / protected + | SAUH-001G-M0.2 | 22 / 0.98–1.16 | 5 |
| 2 → 2 | TS / NTC to protected − | SACH-003G-P0.2 | 28 / 0.50–0.63 | 1 |
| 3 → 3 | GND / protected − | SAUH-001G-M0.2 | 22 / 0.98–1.16 | 5 |

`pins.csv` lines 108–110 agree with the inherited harness map; reversing the power nets in a desk control fails both.[2][6]
JST assigns **class**, not polarity: the series pair carries 5 A, not 10; 24/26 AWG rows fall to 4/3.5 A.[11]
Require keyed cavity views and inert continuity, tooling, pull, retention and heating evidence, not colors.

## Electrical acceptance at the finished terminals

- **Discharge:** inert DC maximum plus planning loads give `I = ((3.0145197 × 2.283727) + 3.3 × (0.590 + 0.030))/(η × V) + 0.002`.[8][9]
  At 3.2 V loaded: 3.285 A at 85%, **3.723 A** at 75%; even game + control alone at 75% is 0.8545 A. These are sensitivities, not measured peaks.[7][8][9]
  Require rated continuous capability for the sustained load and documented coverage of peaks, duration, repetition, inrush, temperature and age. The 200/100 scan draw/preheat model (1/0.5 s at assumed 5 ms) is **not** a guaranteed cutoff.[10][7][29]
  U105 BAT-to-SYS protection does not interrupt either U101.6 or U2.10 directly on PACK.[2][13]
- **Sag:** 3.4 → 3.2 V allows `0.2/I` = 60.9 mΩ at 85% or 53.7 mΩ at 75%.[7][8]
  Budgeting both mated power contacts at JST p.1 post-environment maximum (20 mΩ each) leaves **13.7 mΩ** in the latter case for cell, PCM, leads, crimps and board. This is not a measurement or a usable 3.4 V start.[11][7]
  With RN104 (10 kΩ/10 kΩ), RN111 (5.1 kΩ) and an assumed 2 Ω switch, nominal sample gain = `5100/20204` (4095 counts at 3.3 V); 3.2 V is about 1002 counts.[1][2][27]
  Host high-level admission/first scan and sustain are 1130/1080 (~3.607/3.448 V); lower levels 1080/1030 (~3.448/3.288 V). Thus 3.2 V is below even the lower sustain screen; require loaded waveforms with error bounds, not just cutoff or AC impedance.[10][27]
- **Charge:** BQ25185DLHR, R111 130 kΩ → 4.1 V (4.0795–4.1205 at ±0.5%), 500 mA **input** class.[1][2][13]
  R112 820 Ω gives 365.9 mA nominal; at 5 V use ±10% and ±1% resistor once: `300000 × (0.90/828.2 … 1.10/811.8)` = 326.0–406.5 mA.[1][8][13]
  Require **≥407 mA** permitted throughout the enabled range. Do not stack the narrower gain tolerance or count on throttling.[7][13]
  Check recovery, ~73.2 mA typical precharge, taper and restart; 36.6 mA typical termination is below a 50 mA game load at BAT.[7][13]
  Keep concurrent charging off pending signed cell-current evidence; permission defaults false.[10][29]
- **Temperature:** require bonded 10 kΩ ±1% at 25 °C, β(25/85) 3435 K, resistance limits versus temperature, protected-negative return and permitted charge/discharge ranges.[6][13]
  J102.2 feeds U105.6 and U117.12→11, with RN113’s 100 kΩ readback.[1][2]
  At 38 µA the ideal TS voltage is 380 mV at 25 °C, ~345 mV sampled.[13][27]
  With `R = 10k × exp(3435 × (1/T_kelvin − 1/298.15))`, 9 °C / 46 °C give ~730 / 178 mV unsampled: inside TI’s nominal 115–1007.5 mV entry window yet outside the large reference pack’s +10…+45 °C. Its limits cannot transfer to a custom build.[13][12]
  The host’s 300–555 count check is separate; qualify bias before permission, sampling load, ground shift, open/short, a detached but plausible NTC, and lag.[10][13]
  TI p.19 has no battery-only TS measurement. Do not credit this as discharge thermal protection.[13]

**Stop at maker evidence.** One finished assembly revision must bind these limits to its maximum drawing, lowest trip threshold and guaranteed no-trip envelope, worst fault current and interruption time, short/overcharge/undervoltage behavior and recovery, and actual stock or custom availability. No such record verified. No contact, reservation, physical checks, firmware, assembly or powered work.

Evidence basis: local `62c92b55853067b30dc17cb1d3c2fec483c364e9`, checked 2026-12-21 PT. Public pages accessed that date; listings undated unless noted. JST and the large LiPol reference are local maker copies `bom/stage-2a/minimum-04/evidence/JST-AUH.pdf` and `bom/stage-2a/interfaces-01/evidence/pack.pdf`.[11][12]

## Sources

[1] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/parts.csv
[2] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/pins.csv
[3] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/Pocket.kicad_pcb
[4] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/positions.csv
[5] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-05/carrier.py
[6] ../../../../../projects/gameyboy-cart/bom/stage-2a/minimum-04/harness.csv
[7] ../../../../../projects/gameyboy-cart/schematic/stage-2c/pocket-01/review.md
[8] ../../../../../projects/gameyboy-cart/schematic/stage-2c/pocket-01/screens.py
[9] ../../../../../projects/gameyboy-cart/bom/stage-2a/vape-14/results.json
[10] ../../../../../projects/gameyboy-cart/schematic/stage-2c/pocket-01/link.py
[11] https://www.jst.com/wp-content/uploads/2025/06/eAUH.pdf — JST AUH, pp.1–3, 3 circuits (undated; PDF metadata 2024-10-11)
[12] https://www.lipoly-battery.com/wp-content/uploads/2024/05/LPHD7430085-2000mAh-5A-with-Molex-43645-0300.pdf — LiPol LPHD7430085 • FD_6121_10 • 2022-09-03 • p.1
[13] https://www.ti.com/lit/ds/symlink/bq25185.pdf — TI BQ25185 • SLUSF65B • Aug 2026 • pp.4, 6–8, 12, 16–19
[14] https://www.lipolbattery.com/15C-LiPo-Battery.html — LiPol 15C cell table • rows LPHD7725030, LPHD8125030, LPHD8020030
[15] https://www.lipolbattery.com/20C-LiPo-Battery.html — LiPol 20C cell table • row LPHD5523024
[16] https://www.lipolbattery.com/LiPo-Battery-Datahseet/LiPo_Battery_LP902530.pdf — LiPol LP902530 • FD_2530_90 • 2021-06-28 • p.1
[17] https://www.lipo-battery.com/wp-content/uploads/2021/03/LP802530.pdf — LiPol LP802530 • FD_2530_70 • 2021-03-03 • p.1
[19] https://thorbattery.com/product/thor-802530 — THOR-802530 • description and battery specification
[22] https://www.lithium-polymer-batteries.com/wp-content/uploads/2022/06/Lithium-ion-Polymer-Battery-LPHD8020030-3.7V-350mAh-15C-1.5A.pdf — LiPol LPHD8020030 • FD_0030_70 • 2022-01-18 • p.1
[23] https://www.lipobattery.us/lipo-battery-lp602530-3-7v-400mah-1-48wh-with-protection-circuit-and-wires-50mm-and-10k-ntc-and-jst-phr-3 — LP602530 • JST PHR-3 version • lead times and specification
[24] https://www.lipolbattery.com/LiPo-Battery-Datahseet/LiPo_Battery_LP602530_3.7V_400mAh.pdf — LiPol LP602530 • FD_2530_70 • 2019-05-20 • p.1
[25] https://ydlbattery.com/products/ydl-902530-700mah-3-7v-lithium-polymer-battery-9x25x32mm-with-ph2-0-connector — YDL 902530 • specification and description
[26] https://www.lipolbattery.com/li-po-battery-connectors.html — LiPol connector options • introduction and JST ADHR-03V-H entry
[27] ../../../../../projects/gameyboy-cart/bom/stage-2a/vape-14/bench.py
[28] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-05/Pocket.kicad_pcb
[29] ../../../../../projects/gameyboy-cart/layout/stage-2c/route-review/README.md
[30] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-03/README.md
