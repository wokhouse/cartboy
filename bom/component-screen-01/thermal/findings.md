# the three board sensors do not establish pouch temperature

retain the three sites, both voltage checks and the pack temperature lead. **credit zero fewer placements.** the smallest change worth screening is two local two-resistor packages instead of four pull-ups. it keeps both indications at each site but introduces common package faults. it does not close the pack protection gap.

stage 1s is for bench review only. do not order, connect the pouch or connect the heater. no physical tests. the dedicated controller may report faults, but neither it nor a game processor can be the only stop. no change to draw-only operation, three regulated levels, cable inhibition, independent interruption or restart requirements. 120 placements is a conditional target.

## which fitted parts count

`review/bench-population.csv` has 161 unique fitted references. `review/omit.csv` adds eight disjoint reservations: `J2 F1 Q2 Q3 U5 U6 U8 L2`. 169 positions include the unresolved `F1`, not a functional build. the historical r1 purchasing list omits later circuitry. the comparison below uses 1s, not r1.

| function | 1s references | count | physical observation |
|---|---|---:|---|
| connector area | `U18 R33 R34 R35 R36 C32` | 6 | (53,7), 19.026 mm from `J2` |
| charger area | `U26 R53 R54 R55 R56 C40` | 6 | (8,9), 8.944 mm from `U3` |
| socket and power area | `U16 C28` | 2 | (93,15), 18.682 mm from socket cutout center, 19.235 mm from `U6` |
| battery low, output high | `U15 R21 R23 R22 R24 C27` | 6 | `BAT` and `OUT`, separate observations |
| controller readings | `RN2 C30 C31` | 3 | `ADC_B` and `ADC_O`, not stops |

these 23 references include 14 thermal placements. coordinates use mm from the top left, y down. distances use package origins and the actual cutout at (111,20), not the `X1` fixture lands. `U18` and `U26` are 45.044 mm apart. none of these distances establishes temperature tracking. `U16` does not measure coil temperature. the pouch sensor is a fourth, off-board location.[15][26]

exclude shared `R25` on `OK`, `U3` and its support, charger switches, logic, timers, connector, fuse and external pack from this subtotal. retain them in the other budgets. `RN2` already counts as one package. if another lane owns the observation network, import only the other four rows. no change to any reference outside the table.

## which stop responds

`board.json`, `review/terminals.csv` and the gate truth table give these paths. the local check matched all 781 terminals and replayed all 64 ordinary charge combinations. it did not test current.[6]

- `U18.6/.4` feed `U20` and `U23`. each branch requires both hot and cold clearance. this affects charging and the load permits. `U26.6/.4` feed `U19` and `U25` for charge only. a charger-area trip alone does not remove `RUN_A/B`.
- with reset released and charge requested, either board window trip gives `Q2/Q3 = 00`. `R8` pulls `CE_N` toward `SYS`, so the proposed charger stays disabled. on the bench the switches are absent. for `HOT2_OK` low, forcing `U19.3` high gives `10`, forcing `U25.3` high gives `01`. neither makes a complete sink. losing the sole hot indication gives `11` and permits a sink. a `CE_N` short to ground bypasses both. `review/thermal-pair.csv` passes only when both sites actually trip and one indication fails. see `charge-blind.csv`, `charge-faults.csv` and `checks.txt`.[1][6]
- `U16.3` and `U15.1/.6` pull the common `OK` line low. `Q1` and `U9` also use it. both load chains consume `OK` and `OK_B`. the healthy `veto.csv` controls show `STOP_A/B` going from `11` to `00` for `OK`, `HOT_OK` or `COLD_OK` low. they are commands, not proof of current decay. `U1.21` reads combined status through `R48`, not the two switch pins. the temperature switches can recover automatically. `receiver-gate.txt` still records eight prohibited two-command restarts. retain the separate restart hold.

## thresholds and startup

- `TMP390A2DRLR` at both sites: `2.15 kΩ` on pin 1 selects 40 °C hot. `18.7 kΩ` on pin 2 selects **5 °C cold, not 10 °C**. 10 °C is cold reset. hot reset is 35 °C. the earlier `layout/stage-1-e/electrical.md:34` misreads table 7-2. at 2.5–5.5 V and 0–70 °C the specified die trip intervals are 3.5–6.5 and 38.5–41.5 °C. they exclude lag and gradients. check the 1% setting resistors, temperature coefficient, aging and 50 pF input limit. the chip samples resistors at power-up. invalid settings can hold an output low. a different valid value can silently change a trip. reset in the hysteresis band can release a previous trip. 10 ms reset and 0.5 s sampling are typical, not worst-case. an open output with a working pull-up can look healthy. [2] §§6.5, 7.3, tables 7-1/7-2 and §§8.2.1–8.2.2.
- `TMP302ADRLR`: grounded trip and hysteresis pins select 50 °C and 5 °C hysteresis. the trip accuracy row specifies ±2 °C. figure 8 shows an initially high output during hot startup before it pulls low. do not grant immediate permission. the 1s plating-loss case at (92.0,13.8) separates all four grounded `U16` pads, `C28.2` and `X1.2` from ground. resulting voltage is unknown. [3] §§6.5–6.6, 7–8 and `review/ground-holds.txt`.
- `TPS3701DDCR`: falling `BAT` via 71.5/10 kΩ gives 3.260 V nominal, rising `OUT` via 78.7/10 kΩ gives 3.548 V. typical returns are 3.305 and 3.499 V. the 397–403 mV entry limits and ±1% resistors alone give 3.179–3.343 and 3.460–3.639 V. input current, wiring, transient duration and actual operating limits remain open. these are not approved setpoints. between power-on reset and undervoltage lockout, output A pulls low and B floats. below reset, assume no reliable veto. 155 µs startup at 5 V is typical. `U15` cannot detect current or replace the pack cutoff. [4] §§5, 6.5–6.6, 7.3–7.4 and figure 24.

## the missing pack stop

`J2.2` connects only to `U3.6 TS/MR`. the protected `CU-J484` is conditional. its linked cell lists 0–45 °C for charge and maximum-rate discharge. that is the screening envelope, not a finished-pack guarantee. the linked protector automatically recovers from shorts. check the pack, sensor bond, curve, allowable current and lead ratings. [26][27][28]

for `BQ25185DLHR` with the adapter present, multiply 36.5–39.5 µA by each scanned resistance interval. `3602.pdf` page 1 matches the r1 hash. its header specifies 10 kΩ ±3%, B25/85 3450 K ±1%. the charger example uses 3435 K. [1] §§5.5, 6.3.8–6.3.9. [15]

| true °C | bare input, mV | result from normal charging |
|---:|---:|---|
| −1 | 974.95–1176.78 | low corner misses a 1057.5 mV cold entry |
| 0 | 931.88–1129.94 | cold stop not guaranteed |
| 25 | 354.05–406.85 | no trip, also plausible with a detached sensor |
| 45 | 173.30–205.43 | even minimum exceeds highest hot entry by 48.30 mV |
| 46 | 167.60–198.98 | still no hot trip |

entry requires below 105–125 mV hot or above 957.5–1057.5 mV cold. returns use 125–145 and 777.5–860 mV respectively. the zero-margin boundaries are 28.973 kΩ minimum cold and 2.658 kΩ maximum hot, rounded. even a perfect fixed bias would need more than 41.42 µA cold and less than 20.19 µA hot. changing only constant current cannot satisfy both. a simple positive series or shunt resistor to compress the resistance ratio cannot meet both limits.[1][15]

`TS/MR` suspends charge and timers, not the direct `BAT → U8` discharge path. a floating pin invokes a clamp. check the open response rather than assuming its voltage. a sustained short can also request factory mode upon adapter removal. the charger's own thermal shutdown measures its die. neither replacing the pouch sensor with a fixed resistor nor relying on `CE_N` alone meets `G3/G8`. an intact but detached sensor can report 25 °C while the cell crosses either limit. prove a separate physical contact or bond-loss stop and check both current directions through reset, reseating and recovery.[1][15]

## alternatives and placement accounting

positive Δ means fewer 1s placements. all alternatives are mutually exclusive where they touch the same references. the figures below are screens, not credits.

1. **two local pull-up pairs: conditional Δ +2.** replace `R35/R36` and `R55/R56` with one `2D02WGF1002TCE` (`C2769303`) per site. retain both capacitors and all four setting resistors. two isolated 10 kΩ ±1% elements, pins 1–4 and 2–3. no new bias needed. retain separate output nets and probes. check element shorts, common damage, receiver opens, startup and the factory process. one failed package can affect both indications at one site. do not share a package between sites or use `RN1` for safety. the existing `4D03WGJ0103T5E` (`C29718`) gives four 5% elements, not two 1% elements.[18][19] §§2, 5–7.
2. **tying hot and cold together: reject.** one fewer pull-up at each site also suggests Δ +2. the 64 ordinary combinations agree. a common stuck-high node can now mask either excursion and loses separate diagnosis. TI shows two pulls and discusses tying some outputs, not fault isolation. no logic package credit.[2][6]
3. **fixed windows: reject.** `TMP303BDRLR` (`C2864775`) starts high, signals faults high and needs no pull-up. its 0/55 °C window is the closest listed, not 5/40. hysteresis does not change those trip points. startup takes 20–35 ms and later responses take 0.985–1 s. replacing both six-part groups with two sensors, two retained bypasses and two separate inverters with bypasses would use eight before input fault bias. no spare inverter assumed. `MAX6507UT0528+T` is the 5/40 °C code derived from table 4, not proof of availability. its window output would need a pull-up and bypass per site. ±5.5 °C maximum error and obsolete status exclude it. [22] §§5, 7.5, 8.3.2, 9. [25][8][9]
4. **remote reporting: reject as replacement.** `TMP464AIRGTR` (`C485569`) plus one bypass, two remote transistors and two bus pulls gives six placements for three board sites. using both alarms adds two pulls. two optional filter resistors and one capacitor per remote raise that case to 14. no free bus or qualified remote transistor assumed. the device starts locked with a 125 °C first limit. both alarms detect excess heat, not cold. open-channel flags do not force an alarm. settings disappear on power loss. the package and common return can lose multiple readings together. it cannot read the pack thermistor. distributed thermistors read by the controller alone have the same missing independent action. [5] §§7.5.3, 7.6.1.4–6, figure 20. [12]
5. **pack protection IC: reject the listed options.** `ablic-screen.csv` checks all 13 `S-82D1A` rows against both limits, granting perfect coupling and immediate interruption. even with each specified thermistor, the best paired choice `S-82D1AAM-A8T2U7` allows −1 and 46 °C trips. it requires 100 kΩ, 4250 K. `S-82D1AAD-A8T2U7` (`C3681739`) needs 10 kΩ ±1%, 3380 K ±1%. it can trip as late as −10 and 45 °C. `S-82D1AAE-A8T2U7` (`C3682916`) distinguishes charge from discharge but needs 100 kΩ. two consecutive samples and automatic thermal recovery are not a retained stop. initial battery attachment may require a charger. figure 16 adds eight onboard placements with discrete switches, the IC, `R1–R4` and `C1`, plus the specified off-board sensor. this is a pack architecture, not a deletion of `U15`, `U16`, `U18` or `U26`. [7] tables 6, 13–14, operation §§1 and 7. [13][14]
6. **separate pouch comparator: research only, Δ −6 or worse.** `TLV7032DDFR` (`C2871498`) could compare a separately bonded thermistor to two thresholds. budget the dual comparator, bypass, bias and three ladder resistors before fault bias, filtering, interfaces or interruption. push-pull outputs stay low during power-on reset. 200 µs startup is typical, not a maximum. no assumed second sensor on the three-wire pack. sharing `TS/MR` changes the bias and preserves the same detachment fault. the analog temperature and single-threshold examples are not two independent pouch stops.[20] §§5.9–5.10, 6.4, 7. [21][23][24]
7. **voltage consolidation: no credit.** `TPS37A010122DSKR` (`C3685740`) uses two adjustable 0.8 V inputs. two dividers, the IC and a local bypass still cost six with the shared pull. a suitable fixed version could avoid four resistors, but no exact qualified fixed pair follows from a naming table. `TPS37043DJOFDDFR` (`C30057073`) lists undervoltage-only thresholds, not the required `OUT` overvoltage channel. both families assert reset in undervoltage lockout and do not specify a valid output below power-on reset. neither the charger nor pack protector watches the regulated socket. [10] §§5, 8.3, 9–10. [11] table 4-1 and §7.4. [16][17]

## sourcing limits and reproducibility

the first live JLCPCB search for `TMP390A2DRLR` returned HTTP 429 at 2026-12-18 10:50:11 PT. `stock-stop.txt` records the response. no retries. **all current JLCPCB stock, service, assembly eligibility and code confirmations remain unknown.** no consignment, hand assembly or substitution. the codes for new alternatives are LCSC identity leads only, not factory availability. the `MAX6507` and `S-82D1AAM` assembly codes are unknown.

these four baseline rows are from the 2026-12-17 PT r1 snapshot only. each listed extended SMT, Economic and Standard. `historical-jlc.csv` includes exact passive codes, search/detail times, quantities, losses and part URLs. none is a reservation.

| reference | MPN | code | previous stock | detail PT |
|---|---|---|---:|---|
| `U18 U26` | `TMP390A2DRLR` | `C5219772` | 33503 | 23:00:44 |
| `U16` | `TMP302ADRLR` | `C2877557` | 37850 | 22:56:06 |
| `U15` | `TPS3701DDCR` | `C132788` | 19587 | 22:51:37 |
| `U3` | `BQ25185DLHR` | `C19725033` | 4893 | 22:48:27 |

run `sha256sum -c --quiet sources.sha256` before `python3 -B evidence.py` in this folder. `checks.txt` records the calculation and terminal checks. the evidence files stay here. `ledger.json` holds source excerpts. references 26–28 use the r1 archived pack evidence, not a new product selection. reference 15 uses the matching scan, visual column checks and archived OCR. references 7–9 use publisher text extracts after direct retrieval failed. check the original tables before part selection. no release, quote, order or board change.

Sources:
[1] https://www.ti.com/lit/ds/symlink/bq25185.pdf
[2] https://www.ti.com/lit/ds/symlink/tmp390.pdf
[3] https://www.ti.com/lit/ds/symlink/tmp302.pdf
[4] https://www.ti.com/lit/ds/symlink/tps3701.pdf
[5] https://www.ti.com/lit/ds/symlink/tmp464.pdf
[6] https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf
[7] https://www.ablic.com/en/doc/datasheet/battery_protection/S82D1A_E.pdf
[8] https://www.analog.com/media/en/technical-documentation/data-sheets/MAX6505-MAX6508.pdf
[9] https://www.analog.com/en/products/max6507.html
[10] https://www.ti.com/lit/ds/symlink/tps37.pdf
[11] https://www.ti.com/lit/ds/symlink/tps3704.pdf
[12] https://www.lcsc.com/product-detail/C485569.html
[13] https://www.lcsc.com/product-detail/C3681739.html
[14] https://www.lcsc.com/product-detail/C3682916.html
[15] https://www.batteryspace.com/prod-specs/3602.pdf
[16] https://www.lcsc.com/product-detail/C3685740.html
[17] https://www.lcsc.com/product-detail/C30057073.html
[18] https://www.lcsc.com/product-detail/C2769303.html
[19] https://www.uni-royal.cn/en/images/userfile/file/1780022352ca80ea886141ad5e.pdf
[20] https://www.ti.com/lit/ds/symlink/tlv7032.pdf
[21] https://www.lcsc.com/product-detail/C2871498.html
[22] https://www.ti.com/lit/ds/symlink/tmp303.pdf
[23] https://www.ti.com/lit/ab/sbva048/sbva048.pdf
[24] https://www.ti.com/lit/ab/snoaa02a/snoaa02a.pdf
[25] https://www.lcsc.com/product-detail/C2864775.html
[26] https://www.batteryspace.com/custom-polymer-li-ion-battery-3-7v-2000mah-7-4-wh-4a-rate-with-10k-thermistor.aspx
[27] https://www.batteryspace.com/index.asp?PageAction=VIEWPROD&ProdID=4357
[28] https://www.batteryspace.com/PCB-for-3.7V-Li-Ion-Battery-5.0A-limit.aspx