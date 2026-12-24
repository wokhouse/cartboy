# 01 · finished 1S pouch | HOLD — no verified five-pack path

**Do not change J102 for these packs.** The closest stocked, dimensioned assembly is Akyga **AKY1899**.[1]
Its own cell must stay below 470 mA discharge; the provisional simultaneous load exceeds even that boundary by **3.253 A**.[2]
A board-side mating header exists, but it cannot change this limit.[2][3][4]

## Closest stock assembly: Akyga LP702530, 470 mAh, not the 500 mAh variant

- Ropla showed “9 pcs on stock”, minimum one, 50 mm leads, PCM (protection board) and NTC (thermistor).[1]
No public net price verified; stock covers five numerically, not a confirmed five-unit sale or California shipment.[1]
- Akyga Release 1 (2024-01-12), PDF pp. 2–3, 5: **26 × 32.5 × 7.5 mm max** assembled, excluding lead, under 300 gf at 25 ±0.5 °C.[2]
The 30.5 mm cell length excludes tabs.[2]
Against 26 × 33 × 7.7 mm that leaves **0 / +0.5 / +0.2 mm** before allowances.[2]
No compression credit. Extra depth could accommodate thickness growth, not establish width, insulation, 50 mm lead turn, restraint or unplug clearance.[2]
- Stock **Molex 87439-0300** → **87437-0343** vertical or **87438-0343** right-angle surface-mount header.[4]
Molex p. 1 names both series and 87421 crimp; “Polarized to Mating Part” yes, separate keying none.[3]
Not uniquely coded against unrelated packs.[3][4]
- Even with p. 2 standard AWG24 UL1571, Molex/Waldom pp. 1, 3 say “3A max. using AWG #24 wires”: **−0.723 A** against the screen, no pulse exception established.[4]
Actual crimp and gauge unverified. Akyga’s pack drawing p. 5 labels red +, black −, yellow between; it does **not** number the keyed cavities or show the yellow connection in the circuit.[2]
Do not assign polarity by color order alone.[2][4]
- Akyga pp. 2, 7: both maxima 1C; “The cell shall be discharged at less than the maximum discharge current”.[2]
At 407 mA charge there is 63 mA to the ceiling, not a validated profile.[2]
Nominal 4.10 V is 100 mV below 4.20 V.[2]
The p. 3 quick test is 235 mA to 4.2 V then taper to ≤23.5 mA, 10–45 °C; standard is 0.2C, 0–45 °C.[2]
Neither validates this charger’s tolerance, precharge, taper or restart.[2]
Page 7 requests advance consultation outside documented conditions, not approval of a pulsed 510 heater alongside game electronics.[2]
- Pages 7–9 prescribe overcharge, undervoltage, overcurrent and short protection; these are requirements, not measured trip/recovery data.[2]
No verified cell bond, external resistance curve, sensor return or independent cold **and** hot charge interruption.[2]
A detached sensor staying at room temperature can fool every reader of that same wire.[2]

## Checks that rule out other shortcuts

**Small high-rate retail pack.** techiesms **TGFF-012** 702030, single 500 mAh, 20 × 30 × 7 mm listed, 30 shown in stock at ₹320 including GST (₹1,600 for five at displayed unit price, delivery unknown).[5]
Seller claims overcharge/overdischarge protection and recommends 500 mA charging.[5]
“25C” gives 12.5 A by multiplication only, not a rating through the board, leads and plug.[5]

“JST-PH 2.0 2-Pin” provides no separate TS.[5]
If genuine PH, **PHR-2 → B2B-PH-SM4-TB** top-entry (JST PH pp. 2–3); p. 1 specifies “2A AC, DC (AWG #24)”, **−1.723 A** even there.[6]
No confirmed plug polarity, wire gauge or independent temperature protection.[5]
A different PCB mate cannot create a third conductor.[5][6]

**Explicit 4 A continuous claim.** LiPol **LPHD6955072**, 1S1P, 3200 mAh, protection, 10K NTC, JST XHP-3, “Max. Continuous discharge current: 4A”, max charge 3.2 A.[7]
Five-piece sample minimum advertised, not proof of a stocked fixed harness.[7]
Listed 43 × 80 × 5.2 mm already misses by 17 and 47 mm; even the smaller face dimension exceeds the available width at any flat angle.[7]
No exact sensor curve or pin map verified.[7]

**XHP-3 → B3B-XH-A**, through-hole, JST XH pp. 2–3.[13]
Page 1 rates **3 A with AWG22**, not 4 A.[13]
The apparent +0.277 A becomes −0.723 A on the connector screen.[13]
Neither more depth nor moving the header fixes this conflict.[7][13]

**Other high-current claims.** Ufine **UFX0020-10 / 753040-5C** lists protection, no NTC, 800 mA charge and 4000 mA maximum discharge, but “Overcurrent Detection 2.5A to 4.5A” after 5–10 ms.[8]
Detection could start 1.223 A below demand; no guaranteed sustained output or verified stock termination.[8]

LiPol **LPHD8024037** lists 9 A maximum and protection, but “Thermistor(NTC): No Connector: No”.[12]
Its 24 × 37 × 8 mm cell alone exceeds the straight length budget by 4 mm.[12]
No credit for optional customization.[12]

**OEM replacement channel.** AMPLUS **AMPBR-JoyCon** for HAC-006 is explicitly aftermarket, 525 mAh, prewired JST, advertised overcharge/short protection, AUD 14.30 in stock; quantity five unknown.[9]
iFixit **IF378-014-3** showed US$16.99 ready to ship **as a Fix Kit**, not a bare pack quote.[10]
Neither establishes ≥4 A terminals, 407 mA charge acceptance, exact mating pair or thermistor curve.[9][10]

BlockBoy’s V3 guide describes a 5 × 22 × 50 mm space and proprietary two-pin interface for HAC-006 alternatives.[11]
This is a host reference, not a maker dimension or pinout for either seller.[11]
A full 50 mm body would exceed even the plan diagonal (50² > 26² + 33²).[11]
No genuine OEM qualification inferred.[11]

## Decision boundary

Local inputs: `pocket-33/pins.csv` lines 121–123, 495–505; `check-33/electrical.md` lines 37–44; `check-34/{charge.py:14–46,inquiry.md,packs.md,decisions.csv,results/starts.csv}`. J102 `BM03B-AUHKS-GA-TB(LF)(SN)` / `AUHR-03V-H`: 1 PACK → U105.2 and game/heater feeds, 2 TS → U105.6 and probe/buffer, 3 protected return. Independently recomputed planning values 3.722975 A at loaded 3.2 V and 406.504 mA, rounded up to **3.723 A / 407 mA**, not measurements.

Reopen only on an unchanged catalog assembly with suitable intended use, documented current through its actual protected terminals and keyed mating pair, sustained and repeated pulse/sag limits through aging, and a numbered external sensor with resistance versus temperature and tolerances. Require separate hot/cold cutoff evidence, delays, fault release and safe depleted recovery. Keep all board protections and both-orientation 19/20 °C startup checks. No pack here establishes the example 10 kΩ ±1%, B25/85 3435 K curve or a characterized substitute. No qualification, order or power authority.

Public listings checked 2026-12-23 PT. 15 searches, 28 page requests including failed opens. Prices are displayed offers for rejected variants, not delivered cost. No supplier contact or assembly catalog queries. PDF pages are one-based. PDF SHA-256 by source (no revision verified except Akyga; Molex summary generated 2022-09-28):

- 2: `542e14d4881f6acd210fd4172578c53fb87bee087504f0faaf5ef04c38400b7b`
- 3: `7fd5ea8ae284e8f5262f9a88abe90fe60e172589ed57618ae2e876e904aaf1e4`
- 4: `7e95c823626b8d24be79970639781489f6be0977560540dadf9bdcebe2a8697d`
- 6: `68ed156847160e1e6a8e826131640767aeec3219f05ee25922e28a9493c29f76`
- 13: `b3013c9b743486dff89b0e9f14ad456a90bde744c8e12397f35452611070ab5e`

## Sources

[1] https://elektronik.ropla.eu/en/magazyn/magazyn/?ic=AKY1899 — Ropla • AKY1899 stock / technical data
[2] https://elektronik.ropla.eu/pdf/stock/aky/aky1899.pdf — Akyga • LP702530 470 mAh Release 1, pp. 1–3, 5–9
[3] https://assets.testequity.com/te1/Documents/pdf/Molex/Molex_87439-0300_Headers-and-Wire-Housings_Datasheet.pdf — Molex • 0874390300, p. 1, TestEquity mirror
[4] https://media.digikey.com/PDF/Data%20Sheets/Molex%20PDFs/76650-0003.pdf — Molex/Waldom • 76650-0003, pp. 1, 3, DigiKey mirror
[5] https://techiesms.com/product/500mah-3-7v-li-po-battery-5 — techiesms • TGFF-012, price and Specifications
[6] https://pdf.datasheet.cloud/146d98ac/jst.com/PHR-2.pdf — JST • PH, pp. 1–3, Datasheet Cloud mirror
[7] https://li-polymer-battery.com/high-rate-discharge-li-polymer-battery-lphd6955072-3200mah-with-pcm-ntc-wires-jst-connector — LiPol • LPHD6955072, Battery Specification & Details
[8] https://www.ufinebattery.com/products/3-7-v-800mah-high-rate-discharge-battery-753040-5c — Ufine • 753040-5C, Electrical Specification / Cell protection
[9] https://jpcmobileaccessories.com.au/products/nintendo-switch-joy-con-battery-hac-006-amplus — JPC Mobile • AMPLUS AMPBR-JoyCon
[10] https://www.ifixit.com/products/nintendo-switch-joy-con-controller-replacement-battery — iFixit • IF378-014-3, Specifications
[11] https://blockboy.nl/pages/battery — BlockBoy • V3 Battery Guide, Compatible battery
[12] https://lipo-battery.com/high-rate-discharge-lipo-battery-lphd8024037-3-7v-600mah-15c-with-pcm-and-wires — LiPol • LPHD8024037, Specification
[13] https://www.jst.com/wp-content/uploads/2021/01/eXH.pdf — JST • XH, Specifications, Housing and Header
