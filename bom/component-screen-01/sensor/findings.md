# draw sensing · 1s component screen · 18 dec 2026

**keep `U5` as the design reference only** [10]. no qualified replacement or placement saving found. the assembly catalog has 20 `YLLCGQ-01-2718-DA1`, but neither service lists machine reflow for `C49230424` [2][48]. the maker specifies surface-mount reflow [1]. no factory exception is documented [2][10]. keep `G5` open. the separate `SDP36` alternative is credible for isolated dry-air measurements, not an equivalent physical draw switch [5][16][19].

## count the right parts

- the current 1s list contains 161 fitted designators [12][49]. eight disjoint omissions include `U5` and `F1` (an open protection allocation with no code) [13]. 169 is the number of positions if all are included, not the number of qualified placements [12][13][49]. only 168 have a code [49]. the historical 96/103 r1/r2 estimates are not 1s populations [14][15][49].
- count the front end once: `U5` + `C13` + `R9` [14][49]. `C13` and `R9` are already fitted; **1s uses 10 kΩ `C25804` at `R9`, not the 100 kΩ `C25803` in the inherited r1 csv** [12][14]. `netlist.py:19` changes the part and `terminals.csv:341–348` confirms the pull to ground [18][28]. `X8` represents external seals/air path, not a board placement [14][15].
- reference: **0 delta vs the three-position allocation, +1 vs isolated bench** if ever qualified [12][13][49]. r2 observation: replace `U5`, retain `C13` and change `R9` to 130 kΩ, then add `r2:U19`, `r2:C33`, `r2:R37–R41` (seven new placements, all seven names collide with active 1s parts) [12][15][28]. **10 total, +7 vs reference, +8 vs bench**, before any further hardware to combine and qualify the two comparator outputs [15][16][49]. do not overwrite the 1s references or count the new sensor twice [12][28].
- no credits for `U12/U21`, `C24/C35`, `R32/R47`, `U9/U22`, `C21/C36`, `R25/R46`, `U24` or `R48/R49` [12][28]. those functions are outside the three-position comparison [14][18]. no reduction toward 120 follows from pressure sensing [49].

## live assembly evidence

jlcpcb, 2026-12-18, pacific time (utc−08:00) [48]. time is the detail query start [50]. all three stock readings agreed per code [48]. each row has one exact code/model match in both searches and detail; brand, product/library type and all price bands matched across the three records [48][49]. service is from the exact part page, not an inference from retail inventory or package [48]. `both` means economic and standard, `wave` means page wave soldering plus `manualWeld/THT` in detail, `SMT` means `smtWeld/SMT` [2][6][48]. the actual board, process and fees are not approved.

| part · maker order when different | assembly code | process / tier | stock | time | evidence |
|---|---|---|---:|---|---|
| YTL `YLLCGQ-01-2718-DA1` | `C49230424` | wave / both | 20 | 10:50:06 | [1][2] |
| Sensirion `SDP36-500PA-TR-250PCS` · `1-101571-02` | `C3253775` | SMT / both | 209 | 10:50:12 | [5][6] |
| TI `TLV7012DDFR` | `C2871502` | SMT / both | 504 | 10:50:18 | [8][9] |
| Sensirion `SDP37-125PA-TR-250PCS` · `1-101572-02` | `C5886015` | SMT / both | 185 | 10:50:59 | [5][20] |
| INGHAi `GMI6025A3-912-1.2R` | `C5364396` | wave / both | 265 | 10:51:39 | [27][37] |
| Sencoch `GZP168-001S` | `C3037986` | SMT / both | 4 | 10:51:45 | [26][42] |
| ST `LPS22HHTR` | `C2827824` | SMT / standard only | 1,058 | 10:51:50 | [25][29] |
| Sensirion `SDP31-500PA-TR-250PCS` · `1-101567-02` | `C7075281` | SMT / both | 51 | 10:55:31 | [43][44] |

all eight above are extended [48]. support below is SMT on both services [48]. `parts.json` retains minimum, loss, preferred flag, stock triplet and service [48]. for a five-board quantity screen only, the larger combined demand per code across either full allocation, including catalog losses and minima, fits observed stock except `C3037986` [48][49]. no reservation, procurement or job quote.

| function | exact part | code | stock | time | evidence |
|---|---|---|---:|---|---|
| `C13`, also `r2:C33` | `CL05B104KO5NNNC` | `C1525` | 29,844,731 | 10:53:45 | [30] |
| 1s `R9` | `0603WAF1002T5E` | `C25804` | 41,670,964 | 10:53:50 | [31] |
| r1 `R9`, `r2:R40/R41` | `0603WAF1003T5E` | `C25803` | 17,786,722 | 10:53:56 | [32] |
| `r2:R9` | `0603WAF1303T5E` | `C22795` | 301,974 | 10:54:01 | [33] |
| `r2:R37` | `0603WAF4701T5E` | `C23162` | 17,146,300 | 10:54:07 | [34] |
| `r2:R38` | `0603WAF3002T5E` | `C22984` | 2,223,217 | 10:54:13 | [35] |
| `r2:R39` | `0603WAF7152T5E` | `C23103` | 18,879 | 10:54:19 | [36] |

## reference: the assembly mismatch is real

1. the page calls the part `SMD-4P,2.7x1.8mm` but assigns wave [2][48]. the maker's sheet 1 says surface-mount reflow; sheet 4 has bottom contacts, no through-hole pins [1]. jlcpcb's stencil rules ii–iii generate openings from verified surface-mount data, not a customer's footprint alone [3]. the air hole does not make this a through-hole component [1]. switching tiers or sending paste art cannot settle pickup, orientation or process [1][2][3].
2. sheet 3 grounds `TM`; sheet 4 says `1 TM（NC）测试脚（空接）` (test, leave open), `2 GATE`, `3 VDD`, `4 GND` [1]. 1s leaves pin 1 open [28][47]. sheet 5 names `FS01-2718-DA1` in the reel table and warns against vacuum pickup on the port [1]. do not assume an alias, choose a different connection or infer top-view pin 1 from an unmirrored bottom view [1][10].
3. sheet 3 shows upward airflow arrows above the can, **not** a labeled high/low connection [1]. sheet 4 shows a 0.50 mm lid opening, 0.20 mm feature within the bottom ring and a separate 0.50 mm nonplated board bore [1]. confirm which face sees suction vs ambient with the maker and a signed pressure sweep [1][10]. the bore alone does not identify the sample side [1].
4. checked the 1s `Cart:U5` footprint, lines 9109–9229, not production films: bore and annulus center `(108,43.41)` mm, not the pad-4 anchor `(108,42.81)` mm [47][49]. 1.45/0.95 mm outer/inner diameter, 0.225 mm nominal bore-to-ring gap, 1.275 mm to the nearest rectangular row edge from center [1][47][49]. **no paste in this omitted footprint**; the ring export explicitly omits paste even apart from the generic hold rule [46][47]. compare the factory overlay with the three rectangles and four annular segments separated by 0.20 mm on sheet 4 [1]. require drill, mask and paste tolerance review [10][19].
5. jlcpcb quotes economic 255 ±5 °C and standard 240 ±5 °C, leaving 0 and 15 °C to a 260 °C ceiling at the upper extremes [1][4][49]. standard is the inquiry basis only [4][16]. require a component temperature trace meeting sheet 6: preheat 150–200 °C over 60–180 s, 200→217 °C at 1.5–2 °C/s, average liquidus-to-peak ≤3 °C/s, 60–150 s above 217 °C, 20–40 s within 5 °C of peak, cooling ≤6 °C/s and 25 °C to peak ≤8 min [1]. sheet 7 covers storage (<75% humidity, recommended ≤4 weeks unpacked), **not** oil, condensate or wash survival in service [1].

at order preparation only, require an exact corrected SMT entry or written machine-placement exception, reel and pin clarification, port-safe nozzle/handling, production overlay, no wash and verified profile [1][16][19]. obtain approval before sending the existing inquiry [10]. no hand fit, consignment or silent omission [10].

## electrical and pneumatic failure analysis

**published limits.** YTL sheet 2 gives 2.4–4.2 V and 5 µA maximum quiescent [1]. at the stated 3.7 V, 25 °C conditions **−100 Pa, 30 ms `T-EN` and 12 s `TMAX` are typical only** [1]. no guaranteed onset/release band, hysteresis, inactive polarity, output drive/topology, power-up state, undervoltage behavior or held-pressure retry behavior was established [1]. a typical output-start delay is not a power-valid guarantee [1]. the claim about reset reliability on sheet 1 supplies no missing limits [1].

**what 1s can observe.** `U5.2` drives one `RAW` net with `R9.1`, `TP10`, `U12.1` and `U21.1` [28]. each dual inverter generates idle then draw [28][39]. the netlist expects high `RAW` for draw; this does not prove YTL's polarity [1][18][39]. `U24.4/.5 → .6` combines the two draws; `R49 → U1.20` therefore reports agreement high, not independent physical intent or either stop command [28][41]. `U1.21` similarly receives combined `OK` via `R48` [28][41]. verify `STOP_A/B` separately at `TP11/12`; `10` and `01` are not `00`, and commands are not measured interruption [28][45].

- **open vs stuck.** a high-impedance output with intact pull, ground, receivers and negligible leakage tends low [28][39]. a receiver-side break, open pull, lost ground, sensor rail loss or contamination bridge can instead leave one or both inputs indeterminate [28][39]. at 3.3 V the 10 kΩ load alone demands 330 µA for a full high [12][49]. two illustrative 5 µA leakage contributions yield 0.10 V vs 1.0 V with the historical pull [14][39][49]. TI §5.5 specifies that leakage at ground or 5.5 V input; its 3 V threshold row is not a guarantee at 3.3 V [39]. require measured margins and maker output limits [1][39].
- **shared fault.** a short to supply or false low→high pulse reaches both channels like a real request [28][39]. a short low masks a draw; intermittent recovery while pressure persists can imitate a release and fresh edge [28]. a single conditioned channel high with its peer low can disappear from `BOTH_DRAW` [28][41]. neither two conditioners nor agreement can diagnose the common sensor [28][41]. require a known idle and genuine fresh event, not restart on restored power, cable removal, timer recovery or a cleared blockage [19][45].
- **timer and recovery.** `U9/U22` monitor the idle signals; `TPS3422EGDRYR` produces a fixed-duration reset pulse, not a held cutoff (§7.3.2.3) [28][40]. §7.4.3 does not guarantee high impedance under all power-on-reset conditions [40]. retain independent maintained interruption, cable-present lockout, thermal and fault vetoes, and no game authority. firmware must not be the only shutdown. the existing 1s test reports eight forbidden `11` restarts in 1,134 cases [11][45]. this is not a sensor test [45].
- **documentation caveat.** TI `SCES200P` page 3 figure 4-1 shows six pins despite a five-pin caption; table 4-1 gives `GND`/2 and `2A`/3 by name and type, but swaps their descriptions [39]. 1s follows the figure and names [28][39]. verify the exact `SN74LVC2G14DCKR` pinout rather than changing it from the description column [39].
- **port faults (engineering inferences).** a leak or shared air volume can erase the signal. a plugged sample or trapped reference can retain differential after release; blockage clearing, backflow or a common pressure step can create false edges [5][19]. droplets can occlude a port; oil residue may alter response after drying [7]. require a clear inlet, independently vented reference, isolated dry side, leak and release evidence through the actual `MM510 V2 Squonker` ref `624` and `ILEVA FCC01` 1.0 ml path [10][17][19]. thread fit and bottom feed do not establish this [10][17].

## what the pressure alternatives actually buy

**analog `SDP36` and `SDP37`.** analog v1.2 §§1–3: noncondensing air, nitrogen or oxygen; 2.7–5.5 V, 3.8 mA typical / 5.5 mA max; first reliable measurement up to 25 ms [5]. pin 9 is ratiometric analog, not digital `RAW`; zero differential is half supply in bidirectional square-root mode [5]. retain 100 nF at the sensor [5]. 130 kΩ to ground in r2 avoids the recommendation for an extra 1 nF below 100 kΩ; loading must include the entire interface [5][15]. pins 12–16 stay open [5].

**window limits.** checked the r2 ladder with ambient on `High +`, sample on `Low −`, and 4.7/30/71.5 kΩ in order from supply [15][16]. the lower threshold is 0.67326 of supply, equivalent to +98.50 Pa for `SDP36` (93.54–103.55 Pa with ±1% resistors alone), but only +24.95 Pa on `SDP37` with that same ladder [5][49]. **the upper threshold is 0.95574 of supply, above the specified 0.90 output maximum even at resistor corners** [5][49]. it cannot reject a valid-range positive saturation or a stuck in-window signal [5][49]. a rising rail short can cross the window [16]. no threshold equivalence or general fault coverage follows. `TLV7012DDFR` holds both push-pull outputs low while its own power-on reset is active, then follows the inputs; that reset does not guarantee sensor readiness [5][8]. never tie those outputs together [8][16].

**assembly and material limits.** analog §§3.6–7 and handling note v0.6: two top pressure ports, three locating pegs, split center land and stencil with the die vent open [5][7]. no reuse of the YTL bore [5][16]. require actual peg fit, soft radial seals, protected ports including depaneling, moisture level 3 (168 h at ≤30 °C/60% relative humidity or compliant recovery), only one final reflow, ≤260 °C, ≤150 s above 200 °C, liquidus <220 °C, <150 s above liquidus, peak dwell ≤30 s, rise/fall ≤3/6 °C/s above liquidus, no-clean paste and no board wash [5][6][7]. keep dust, flux, coating, liquids and oily vapor out [5][7]. recovery after complete water evaporation is not validation of oil exposure or operation while wet [7].

**hard limit on isolation.** Sensirion's engineering guide §§2.4–3 states that gas flows through the sensor; it is unsuitable when airtight separation of the two zones is required [38]. a sealed dead-end barrier can give an initial transient and lose the sustained reading as pressure equalizes [38]. assess any permeable protection for transmission, drift, reverse contamination and release under sustained pressure [7][38]. the analog and digital sheets explicitly exclude safety/emergency stops and applications where sensor failure could injure someone [5][43]. no product use or safety credit established [5][43].

| other lead | rejection or remaining blocker |
|---|---|
| `SDP31` digital | digital v1.1 §§3–6: up to 25 ms to ready, then a measurement command; **`IRQn` is low after power-on or soft reset until commanded**, then indicates available data, not pressure threshold [43]. never substitute it for `RAW`. isolated observation with grounded address, 100 nF and two discrete bus pulls would be four placements (+1 vs three), not a complete replacement [28][49]. no qualified shared bus or hardware decision path. reject stale, missing or corrupt readings; a valid checksum cannot detect blocked ports. same flow and use restrictions [38][43][44]. |
| `LPS22HHTR` | absolute barometer. boots to power-down; threshold interrupt compares with a stored sample, not simultaneous ambient. a common pressure change can masquerade as suction. no independent draw equivalence. see `AN5209` §§3, 8.1.2 and sensor sheet §§9.1–9.3 [24][25][29]. |
| `GZP168-001S` | only four shown for a five-unit screen. raw bridge, no defined default logic. v1.2 §§6–10: at the maker's 5 V test point a 1 kPa span of 15–45 mV gives an ideal 1.5–4.5 mV change for 100 Pa, smaller than possible ±10 mV offset. needs calibrated conditioning and thresholding. §12.3 excludes condensation. no 3.3 V or reel qualification [26][42][49]. |
| `GMI6025A3-912-1.2R` | wave/manual classification and sheet 2 contradiction: terminal `R` described as heater drive vs `G` in the controller diagram. not a verified logic switch, default unknown [27][37][48]. |
| other dedicated switches | Hotchip `MS2201AA-M10` and `MS2202AB-M08` describe an oil-resistant film, not proof of contamination tolerance here [21][22]. `MAFS01A-2718-DB1` describes reflow [23]. none of these, `MAFS01-2718-DA1`, `FS01-2718-DA1`, `ML-0625-RPGB-EC01` or `ML-2718-K01` returned an exact factory hit, 10:50:42–10:51:36; populated `C5364396` control at 10:51:38. no verified assembly code/service, not evidence of worldwide unavailability [49][50]. |

## release boundary and replay

any later tests need separate authorization. keep the battery and heater disconnected [11]. use a current-limited isolated sensor fixture with a pressure reference, not a human draw [16]. compare idle, both pressure signs, hold and release, slow and fast rail ramps, reset under pressure, interrupted supply/ground/output, blocked ports individually, leaks and reverse pressure. challenge a representative barrier separately for ingress. reject any no-draw start, missed release, unintended rearm, or unsafe response to a bad sensor or cable transition; qualify thresholds and recovery limits before scoring. observe both independent channels and physical interruption separately [28][45]. no operating levels, board change, order or vendor contact here.

`python3 -B screen.py` is offline [49]. `sha256sum -c --strict --quiet all-inputs.sha256 snapshots.sha256` checks sources, code and the selected assembly captures from this directory. `results.txt` gives calculations and zero-result checks; `parts.json` indexes raw filtered searches and detail records [48][49][50]. `srcN.pdf` or `srcN.txt` corresponds to source N, `srcN.meta.json` records fetch metadata, `pN-page.png` records selected visual checks. pdf sources 1, 37 and 42 are manufacturer documents hosted by distributors [1][37][42]. stock is a snapshot, not a factory commitment [48].

## Sources

[1] https://file.icallin.com/static/lcsc/documents/2026-01-22/fa2eb09bb983524a9b942efd66802ecb.pdf
[2] https://jlcpcb.com/partdetail/C49230424
[3] https://jlcpcb.com/help/article/smt-stencil-data-prepared-for-smt-orders
[4] https://jlcpcb.com/capabilities/pcb-assembly-capabilities
[5] https://sensirion.com/media/documents/EEAE95FF/6667FEA3/DP_DS_SDP3x_analog.pdf
[6] https://jlcpcb.com/partdetail/C3253775
[7] https://sensirion.com/media/documents/E7205274/646DFE93/DP_AN_SDP3x_Handling_Instructions.pdf
[8] https://www.ti.com/lit/ds/symlink/tlv7022.pdf
[9] https://jlcpcb.com/partdetail/C2871502
[10] ../../../../../projects/gameyboy-cart/README.md
[11] ../../../../../projects/gameyboy-cart/layout/stage-1-s/README.md
[12] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/bench-population.csv
[13] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/omit.csv
[14] ../../../../../projects/gameyboy-cart/layout/stage-1-s/core-bom.csv
[15] ../../../../../projects/gameyboy-cart/bom/stage-1-r2/core-bom.csv
[16] ../../../../../projects/gameyboy-cart/bom/stage-1-r2/README.md
[17] ../../../../../projects/gameyboy-cart/layout/stage-1-a/cartridge.md
[18] ../../../../../projects/gameyboy-cart/layout/stage-1-s/netlist.py
[19] ../../../../../projects/gameyboy-cart/layout/stage-1-s/holds.csv
[20] https://jlcpcb.com/partdetail/C5886015
[21] https://hotchiptech.com/ms2201aa-m10
[22] https://www.hotchip.com.cn/ms2202ab-m08
[23] http://www.memsys.com.cn/product_show/901.html
[24] https://www.st.com/resource/en/application_note/an5209-lps22hh-mems-nano-pressure-sensor-stmicroelectronics.pdf
[25] https://jlcpcb.com/partdetail/C2827824
[26] https://jlcpcb.com/partdetail/C3037986
[27] https://jlcpcb.com/partdetail/C5364396
[28] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/terminals.csv
[29] https://www.st.com/resource/en/datasheet/lps22hh.pdf
[30] https://jlcpcb.com/partdetail/C1525
[31] https://jlcpcb.com/partdetail/C25804
[32] https://jlcpcb.com/partdetail/C25803
[33] https://jlcpcb.com/partdetail/C22795
[34] https://jlcpcb.com/partdetail/C23162
[35] https://jlcpcb.com/partdetail/C22984
[36] https://jlcpcb.com/partdetail/C23103
[37] https://xonstorage.z8.web.core.windows.net/pdf/inghai_gmi6025a391212r_apr22_xonlink.pdf
[38] https://sensirion.com/media/documents/C3059EE6/667E9FD4/DP_AN_Engineering_Guide_V1.0.pdf
[39] https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf
[40] https://www.ti.com/lit/ds/symlink/tps3422.pdf
[41] https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf
[42] https://xonstorage.z8.web.core.windows.net/pdf/sencochsemiconductor_gzp168001s_xonlink.pdf
[43] https://sensirion.com/media/documents/4D045D69/6375F34F/DP_DS_SDP3x_digital_D1.pdf
[44] https://jlcpcb.com/partdetail/C7075281
[45] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/receiver-gate.txt
[46] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review.py
[47] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/cart.kicad_pcb
[48] parts.json
[49] screen.py
[50] stock.py
