# switch | independent high-side interruption and single-cell protection

**verified placement savings: 0. keep `TPS259474LRPWR` as the comparison, not as a proven output lockout.** its latch covers persistent moderate overcurrent. on a severe short it can turn back on after 30 µs in current limit [1]. a short beyond the converter may never trip it at all [1][2]. the closest stocked integrated alternative, `TPS25944LRVCR`, has a different startup timer but also restarts after fast trip [3]. the separate cell protector has a different job [22].

research only, stage 1s. no design approval. no battery, heater, order, board change, or physical test [24]. the modeled command pair still goes high in 8 of 1,134 forbidden restart cases; that is not a current measurement [28]. preserve two independent physical stops, hardware cable lockout including an unpowered plug, temperature vetoes, draw-only initiation, idle-only selection, unavailable-level indication and no game authority [23][30][32]. firmware is not assumed to make any of these safe [30].

## count the right boundary

- `review/bench-population.csv` has 161 unique fitted references [25][44]. `review/omit.csv` adds eight disjoint footprints: `J2 F1 Q2 Q3 U8 U6 L2 U5` [26]. together that is 169 positions, 168 with codes and an unresolved `F1` [27][44]. this is not a working or orderable 169-part bom. the copied r1 `core-bom.csv` still prices 96 board placements; use it for constraints and values, not the current fitted count [29][32].
- compare **seven** positions: the omitted `U8` plus six bench parts `C18` input bypass, `C19` ramp, `R20` current setting, `R28` enable bias, `R41` power-good threshold feed and `R45` bench status bias [25][26][27]. reserve a corrected status pull in the same count. `C14` belongs to the converter [29]. no credits for shared bypass, `U15` or its dividers, `U6`, `R19`, `R29`, `F1`, pack protection, fault detection/memory, charger or timeout circuitry. never add the alternative rows together [44].
- `J2.1 → F1 → BAT` splits to `U3.2` and `U8.5`. `U13.11 → STOP_A → U8.1` controls the positive feed to `BUCK_IN`; `U14.11 → STOP_B → U6.1` enables the separate buck. high means run. `U8.6 → U6.6 → U6.5 → L2 → OUT → X1.1` is the energy path. `U8` does not protect the upstream wiring, the charger branch or the disconnected pouch. without the omitted parts neither path has been physically exercised [26][27][44].

## reference: what actually trips

`TPS259474LRPWR` / `C2864845`, ti `SLVSFC9C` §§4–6, 7.1, 7.3.2–3, 7.3.5–11, tables 7-2/3/5, fig. 7-11. 2.7–23 V, 5.5 A continuous device rating, back-to-back switches with reverse blocking. the `A` suffix retries; the `470L/472L` alternatives limit rather than break on overload [1][8].

| event | first action and next conduction |
|---|---|
| cold start, converter input already short | valid input and high `EN/UVLO` start conduction. no floating enable allowed. `R28` provides 100 kΩ to ground when intact, not a guarantee against a driver high or detached receiver. current limiting applies during startup even on `474L`, without waiting for `ITIMER` (p. 33 note 3). no immediate latched open is promised [1][27][48]. |
| steady overload below fast trip | `U8.10` open gives minimum delay, not guaranteed zero. a transient ending before expiry resets the timer. persistent overload opens and latches on `L`. §6.6 gives 2 µs **typical** from expired timer and current above 1.2 times threshold to current falling, not a worst-case clearing time [1][27]. |
| severe short at `BUCK_IN` | fast trip near twice the programmed threshold, or fixed high trip. 500 ns typical for the specified steps, not an energy bound. **tries to conduct again after 30 µs**, now current-limited, potentially until thermal shutdown. table 7-3 labels short-to-ground **not latched**. the auto-retry-only footnote in fig. 7-11 applies to later timed retry, not this first reclosure [1]. |
| reset, brownout, release | thermal shutdown latches on `L` and needs cooling and reset. a true latch clears with `VIN` cycled to zero or `EN/UVLO` below `VSD` (0.74 V typical, 0.45 V minimum); dipping just under the ordinary enable threshold does not clear it. a normal logic-low `STOP_A` can therefore erase fault history. undervoltage itself does not latch; a held enable can restart after recovery [1][27]. |
| short at `OUT` | `TPS62827ADMQR` §§7.3.5–7, 7.4.1–2: 32 current-limit cycles (about 13 µs), high side off about 100 µs, soft start again, repeated while overloaded. `C14` and the switching conversion separate input from inductor current. an input trip is not assured. pulling `STOP_B` low enables active discharge **only while `VIN` remains**; removing `U8` power can defeat that discharge. `C15/C16` and `L2` still store energy [2][26][27]. |

**status is not a trip path.** `U8.4` labeled `LIMIT` is actually `PGTH`, fed from `BUCK_IN` through `R41` alone. it is not a current detector; `U8.9/R20` sets that [1][27]. `U8.3` is open-drain `PG`, not `FLT`; on a short its indication can depend on `PGTH` [1]. `U8.3 → U1.23` and `U6.2 → U1.22` terminate in controller inputs and grounded 1 kΩ bench pulls `R45/R19`, not in an independent cutoff [27]. these pulls cannot generate a valid high on release [1][2][46]. a fitted scheme needs compatible pull-ups, low-level current, unpowered-rail and injection checks. changing bias does not create retained fault memory [27][47].

`U8.2` is grounded, so do not credit programmable input overvoltage cutoff. §6.3 lists 0.5–1.5 V on `OVLO`, while §6.5 uses 0 V in its test setup. resolve the intended static strap before claiming compliance [1]. `ILM` open and short are different faults: table 7-3 lists a steady open as nonlatched, grounded as latched; fault detection still needs current [1][27].

## voltage and current screen, not approved settings

- `R20 = 1 kΩ`: §7.3.5.2 eq. 5 gives 3.334 A nominal, fast trip about 6.668 A [1][29][44]. a ±10% device/±1% resistor sensitivity screen gives 2.971–3.704 A for the ordinary threshold [44]. §6.5 does not tabulate the exact 1 kΩ single-cell operating point [1]. this is not a guaranteed pack-current ceiling. the pack maximum is 4 A and also supplies other branches [20][27].
- `U15 TPS3701DDCR`, §§5, 6.5: `R21/R23` watch `BAT` for undervoltage; `R22/R24` watch `OUT` for **over**voltage. `OK` is shared by both logic paths [7][27][51]. `Vtrip = Vpin × (1 + Rupper/Rlower)`. nominal `BAT` falling/release 3.260/3.305 V; `OUT` rising/release 3.548/3.499 V [7][29][44]. with ±1% resistor assumptions and threshold endpoints, ignoring input bias and dynamic error, trip ranges are 3.179–3.343 V and 3.460–3.639 V respectively [44]. a short pulling `OUT` low is not an overvoltage trip. sag can clear on load removal. neither comparator stores a fault; below supervisor power-on reset the outputs are uncertain [7]. do not delete either divider based on an eFuse undervoltage feature [7][27].
- the reference `FCC01` spans 1.3–1.5 Ω; 2–4 V is the vendor range, not three selected levels [31]. ideal `U6` eq. 4 and `R13–R16` give 2.400/2.797/3.195 V for zero/one/two closed equal branches, ignoring switch resistance [2][27][44]. **both individual one-branch codes give the same nominal voltage.** this arithmetic does not authorize both selected, which r1 calls out for fault review [29]. at 3.195 V and 1.3 Ω the modeled load is 2.457 A [44]. at 3.260 V `BAT` the 100%-duty path has only about 26.6 mΩ total loss budget, including breaker, buck, inductor and interconnect [2][44]. `U8` alone has a 45 mΩ maximum at the published 3 A test point [1]. not a bound at 2.457 A, but no full-range high-level guarantee. `U6` §6.3 specifies **2.5–5.5 V** for `827x`; §7.3.3 explains dropout [2]. inhibit and indicate rather than allow sag [23].

## alternatives for the positive feed

counts below include use-specific support and allow for corrected status bias, not an approval to populate the bench parts. replacement resistors, switches and bias components not qualified or assigned factory codes are blockers, not free placements [27][44].

| exact candidate | voltage, startup, fault and restart | placement impact vs seven |
|---|---|---|
| `TPS25944LRVCR` | 2.7–18 V. active high; defined low off. true reverse blocking. startup current limit runs the breaker timer; a steady overload below fast trip passes until 4 ms **typical**, or earlier thermal trip. `L` then stays off. a hard short first trips and **quickly restarts** into limited startup. `EN` low/high resets the latch. separate `FLT` is useful but not memory. ti §§5–7, 9.3.1–10, 9.4.3 table 1 [3][9]. | **7, Δ0** with `C18 C19 R28 R41`, revised `R20`, corrected `R45` and new IC. at 24.9 kΩ, §7.5 gives 3.25/3.53/3.81 A for 1 V drop; not the existing 1 kΩ. add a pull if using both status outputs. 64 mΩ max across stated full temperature range, 20-pin exposed pad. fixed timer conflicts with no intentional blanking [3][29][44]. |
| `TPS259807ONRGER` | 2.7–24 V, active high, no input overvoltage lockout. startup ramps; no proof of latch before full ramp. ground `RETRY_DLY` for latch mode; **both retry pins open permits four retries**; unused `LDSTRT` must be grounded. fast trip still restarts current-limited. latch resets below supply `VUVP(F)` or enable `VSD`. §6.3 limits `OUT` to `IN + 0.3 V`: no credit for equivalent always-on reverse blocking. §§4–6, 7.3.3–7, 7.4 table 7-3 [15][16]. | **6, Δ−1 conditional**: integrated relative `PG` removes `R41`; correct `R45`, resize `R20` and ramp, retain `C18 R28`. no analog monitor network counted. extra isolation, divider, filtering or fault capture can erase this. 24-pin part. lower resistance does not solve restart [15][44]. |
| `LTC4368HMS-1#PBF` | 2.5–60 V controller, not an integrated switch. best forward-latch lead: `SHDN` high enables; low is a slow shutdown. grounded `RETRY` latches forward overcurrent including qualifying inrush instead of scheduled retry. low/high `SHDN` can reset it (fig. 9); not retained across ordinary commands. `−1` conducts both ways below trip. reverse overcurrent auto-recovers; reverse sensing requires `VOUT` to clear its lockout. do not transfer the 12 V collapsed-output timing to one cell. see rev C electrical characteristics and figs. 7–10; rev B mirror p. 7 for pin details [39][40][43]. | **11, Δ+4** example: controller, `C18 R28`, two external transistors, sense resistor, gate resistor and capacitor, unused-UV bias, local output cap and fault pull-up. possibly one fewer if `C14` meets the local effective-capacitance requirement. `FAULT` is not equivalent to `PG`. verify switch safe operating area, shunt error, reverse flow, cold short and reset [39][43][44]. |
| `LTC4361ITS8-1#TRMPBF` | 2.5–5.5 V. `ON` low or open enables by default; incompatible with a default-low positive enable. about 130 ms startup, 50 mV nominal shunt trip with 10 µs filter. `−1` latches; input undervoltage or a sufficiently long high on `ON` clears it. ordinary shutdown is slow. single external transistor allows reverse body-diode current. rev C pin functions, start-up, overcurrent, `ON` input, fig. 3 [33][34]. | **9, Δ+2** illustrative floor with controller, `C18 R28`, two transistors, shunt, inverter, bypass and `ON` bias. status adaptation, inrush and surge support unresolved. active-low `PWRGD` has an internal pull to `OUT`. reject default-on after receiver open [33][44]. |
| `MAX20314EWC+T` | 2.5–5.5 V, active high. limits first. latch requires persistent current limit and sufficient `VIN−VOUT`; 12/15/18 ms blanking at 4.3 V. short pulses reset timer. enable toggle or input cycle resets. thermal shutdown can recover. rev 2, electrical characteristics, programmable current-limit threshold, latchoff and selector table [13][17]. | **6, Δ−1 provisional**: IC, `C18`, dedicated local output cap, `R28`, set resistor, fault pull. loses `PG` and adjustable ramp. zero stock and no proof of prompt lockout [13][44]. |
| `TPS25210LRPWR` | 2.7–5.7 V, active high, startup current limiting. pin 2 grounded selects 3.8 V clamp; open 5.7 V. persistent overload and short do **not** latch; thermal latch resets by power cycle or deep enable low. §§5–7, 8.3.4–9, tables 8-1/3 [4][10]. | same seven roles, **Δ0**, with settings rechecked; grounded clamp conflicts with full cell. reject even if restrapped [4][27]. |
| `TPS259482LYWPR` | 3.5–23 V: already outside operating range above the nominal 3.26 V veto. active high, supply-good not output-good, `RCBCTRL` floating enables reverse blocking. current limit and short response not latched; deep enable low or zero supply clears real latches. §§4–6, 7.3.7 table 7-2 [35][36][44]. | reject before support optimization. loss of equivalent output supervision; no savings. |
| `SiP32437ADN-T5E3` | 2.7–23 V, active high. vishay 61536 rev A pp. 2, 7, 19, 21, 23: startup limits, no breaker during ramp. persistent moderate overload latches. p. 7 calls severe overload nonlatched with current limit; p. 23 says latched for `37x`. power cycle or deep enable low resets. do not resolve the conflict by assumption [14]. | same seven functional positions with reselected values, **Δ0**. exact jlc search returned zero rows at 10:54:16 pt, followed by stocked `C2868416` control. code, service and stock unknown [37][38]. |

**least disruptive experiment on paper:** keep the reference. leaving `dVdt` open could omit `C19` (−1), if inrush, droop and converter sequencing pass [1][29]. for `C14` alone, 4.7 µF nominal, eqs. 3–4 predict about 7.8 mA with 1.2 nF; the 2.7 V open-pin typical slew example gives 57 mA [1][29][44]. neither covers a starting converter or capacitor corners. `R41` is one series resistor, not a divider; direct `PGTH` sensing could remove one more only if its 5 V operating limit, reverse/transient protection and fault isolation are proven [1][27]. this is the **same** `R41` opportunity as the `807` row. the conditional allocation would be 168 or 167, not a route to 120. no credit now [44].

## separate cell protection

`CU-J484`, open leads, external to the board. supplier lists 4.2 V peak, 2.75 V cutoff, 4 A **maximum**, a 5 A protection board and shared negative/thermistor return [20]. linked 605060 cell lists 3.0 V discharge cutoff, 2 A charge maximum vs 2.45 A pack and 0–45 °C at 2C discharge [21]. linked `PCB-S1A6`: overcharge 4.300 ±0.050 V, overdischarge 2.40 ±0.10 V, overcurrent 7–9 A, short **automatic recovery** [22]. these are not operating targets. exact fitted protector, delay, first connection, recovery conditions, physical cell count, harness, continuous envelope and coordination with `F1` remain unverified [30][32]. no substitute for an independent stop or fault history [22][30].

adding these to a board after a protected pack cannot protect removed-pouch leads or sense a disconnected raw cell. a return-side switch also raises bypass and thermistor-reference questions [20][27]. counts are incremental to the protected-pack baseline, **not** substitutes for `F1`, `U8` or `U15` [29][44].

| comparator | startup, nominal thresholds and recovery | illustrative added positions |
|---|---|---|
| `XB5353A` | xysemi rev 0.4 figs. 1/6, pp. 3, 5–7. integrated low-side switches. first connection can require charger wake; 0 V charging supported. overcharge trip/release 4.30/4.10 V, discharge 2.4/3.0 V. at 3.5 V, 25 °C: discharge trip 2.1–3.9 A, short 10–30 A. release possible on load removal. not a fixed 3 A operating guarantee [41][42]. | **+3**: IC, 100 Ω and 0.1 µF as drawn, despite the one-external-component headline. with 54 mΩ typical measured at 1 A, a constant-resistance extrapolation gives 0.486 W at 3 A versus 0.4 W at 25 °C. not a pulse-temperature prediction. reject [42][44]. |
| `BQ29700DSER` | low-side controller (`BAT` recommended −0.3 to 8 V in §6.3, not a discharge operating window). first attachment may not enable discharge; charger can wake it. 4.275/2.800 V over/under trip; discharge 100 mV/20 ms and short 500 mV/250 µs measured across external path. load removal or charger can restore discharge. voltage recovery depends on charger and `V−`. §§4–6, 8.4.1–5, fig. 9-1 [6][11]. | **+6**: IC, two transistors, two resistors, cap. +5 with a qualified dual; §5.1 and fig. 9-1 also require review of optional gate bleeds [6][44]. |
| `BQ298000RUGR` / `BQ298217RUGR` / `BQ298218RUGR` | high-side **drivers**, 1.5–5.5 V supply. respectively 4.475/2.600, 4.250/2.600, 4.200/2.500 V nominal over/under trips. all have `UV_SHUT` enabled; power up assuming undervoltage, requiring battery recovery and charger detection for normal operation. `000` supports depleted-cell charging; `217/218` disable that mode. discharge/short trip pairs across shunt: 8/20, 60/200, 40/120 mV. `DSG` can return when `VBAT−VPACK < 400 mV` indicates load removal. `000/217` control input can re-enable on release; `218` uses that pin for a positive-temperature-coefficient sensor, not a host stop or the pack's negative-coefficient probe. §§4, 6.3, 7.3–4, figs. 8-6/13/14 [5][12][18][19]. | **+8** with control disabled: IC, two transistors, shunt, `RVDD RBAT RPACK CVDD`; **+9** for the `218` sensor example. optional override/filter/bleed parts additional. no validated transistor, sense resistor or pulse-energy budget [5][44]. |

all three families release under electrical conditions other than a deliberate new draw [5][6][42]. none establishes retained socket-short lockout or replaces independent temperature control [30].

## outstanding evidence

on an isolated, current-limited inert fixture only, separate faults before the breaker, at `BUCK_IN` and at `OUT`. compare a short already present at start, moderate overload, hard fault after ramp and a current-limited source that never reaches trip [1][2][27]. record both enable pins, both rails and actual current through first opening, earliest reclosure and decay. require hardware cancellation and remembered inhibit **before the first new energy pulse**, even when the converter retries and the breaker never trips [2][30]. test held request, release without rearm, fresh idle grant, pack recovery/reseat, reset, cable changes, one failed-high package or switch short and missing power-good indication. no detector, memory, thermal, fuse or support-network removal until those gates close [24][28][30].

## assembly snapshots
18 dec 2026, pacific time. all rows below were marked jlcpcb source and smt assembly. `E+S` means economic and standard. counts come from live assembly api reads, not distributor retail inventory. the code and detail timestamps are shown separately. model, code and detail agreed on stock, manufacturer, model, package, product/library types and every price tier. exact-code filtering excluded lookalikes. `stock-summary.csv` includes the earlier model lookup, public page time, minimums, losses and five-board screen. no reservation, quote, process qualification or approval of a particular job [45].

| exact manufacturer part | code | package | library / service | stock | code / detail pt | page |
|---|---|---|---|---:|---|---|
| `TPS259474LRPWR` | `C2864845` | VQFN-10-HR(2x2) | extended / E+S | 6,672 | 10:50:37 / 10:50:39 | [8] |
| `TPS25944LRVCR` | `C2653826` | WQFN-20-EP(3x4) | extended / E+S | 14,645 | 10:51:45 / 10:51:47 | [9] |
| `TPS25210LRPWR` | `C2861226` | VQFN-10-HR(2x2) | extended / E+S | 2,833 | 10:51:49 / 10:51:51 | [10] |
| `BQ29700DSER` | `C183096` | WSON-6(1.5x1.5) | extended / E+S | 30 | 10:51:52 / 10:51:54 | [11] |
| `BQ298000RUGR` | `C2876101` | X2-QFN-8(1.5x1.5) | extended / E+S | 82 | 10:51:56 / 10:51:58 | [12] |
| `TPS259807ONRGER` | `C2868416` | VQFN-24-EP(4x4) | extended / E+S | 2,470 | 10:54:19 / 10:54:21 | [16] |
| `MAX20314EWC+T` | `C2155835` | WLP-12(1.65x1.45) | extended / standard only | 0 | 10:54:23 / 10:54:25 | [17] |
| `BQ298218RUGR` | `C36857140` | X2QFN-8(1.5x1.5) | extended / E+S | 370 | 10:55:35 / 10:55:37 | [18] |
| `BQ298217RUGR` | `C20345239` | X2-QFN-8(1.5x1.5) | extended / E+S | 207 | 10:55:38 / 10:55:40 | [19] |
| `LTC4361ITS8-1#TRMPBF` | `C688270` | TSOT-23-8 | extended / E+S | 23 | 10:59:05 / 10:59:08 | [34] |
| `TPS259482LYWPR` | `C29997757` | PWCSP-12 | extended / standard only | 13 | 10:59:20 / 10:59:21 | [36] |
| `LTC4368HMS-1#PBF` | `C688391` | MSOP-10 | extended / E+S | 11 | 10:59:51 / 10:59:53 | [40] |
| `XB5353A` | `C80628` | SOT-23-5 | extended / E+S | 3,015 | 10:59:55 / 10:59:58 | [41] |
| `0603WAF1001T5E` | `C21190` | 0603 | basic / E+S | 31,597,836 | 11:04:04 / 11:04:06 | [46] |
| `0603WAF1002T5E` | `C25804` | 0603 | basic / E+S | 41,670,375 | 11:04:10 / 11:04:12 | [47] |
| `0603WAF1003T5E` | `C25803` | 0603 | basic / E+S | 17,787,197 | 11:04:16 / 11:04:18 | [48] |
| `CL21B105KBFNNNE` | `C28323` | 0805 | basic / E+S | 4,040,647 | 11:04:22 / 11:04:24 | [49] |
| `CL10B122KB8NNNC` | `C30615` | 0603 | extended / E+S | 1,288 | 11:04:28 / 11:04:30 | [50] |
| `TPS3701DDCR` | `C132788` | SOT-23-Thin-6 | extended / E+S | 19,566 | 11:04:33 / 11:04:35 | [51] |

`C21190` covers `R20 R45` in the bench comparison, `C25804` covers `R41`, `C25803` covers `R28`, `C28323` covers `C18` and `C30615` covers `C19` [25][27][45]. this does not promote the bench pull-downs to a powered configuration. no approval for any unsourced support part or a missing factory process. `F1` remains an open allocation, not a selected fuse [26].

### evidence and repeatability

`python3 -B check.py` in this directory checks the reference sets against `terminals.csv`, prints grouped pins, computes `calculations.txt` and compares stored assembly records without network access. `baseline-hashes.txt` pins the project files; `sha256sum -c baseline-hashes.txt` checks them. numeric models exclude unmeasured parasitics, tolerance interactions, time-domain response and temperature unless explicitly stated. no saved order or build files [44][45].

manufacturer files use the cited urls. `*.txt` are page-indexed extracts for local pdf files; numbered pngs show the original tables and diagrams. `*-web.md` are fallback extracts from manufacturer or catalog document links; the analog devices direct downloads for `MAX20314` and `LTC4361` timed out, so the cited manufacturer web extracts were used [13][33]. `LTC4368` rev C web extract is partial; separate rev B pin table used as noted, not proof that all revisions are identical [39][43]. `XB5353A` is a manufacturer document mirrored at lcsc, not a source of stock data [42]. `page-C*.txt` hold public page text; each code has a corresponding search and detail json. raw search terms with `#` or `+` are literal filenames [45].

## Sources

[1] https://www.ti.com/lit/ds/symlink/tps25947.pdf
[2] https://www.ti.com/lit/ds/symlink/tps62827a.pdf
[3] https://www.ti.com/lit/ds/symlink/tps25942l.pdf
[4] https://www.ti.com/lit/ds/symlink/tps2521.pdf
[5] https://www.ti.com/lit/ds/symlink/bq2980.pdf
[6] https://www.ti.com/lit/ds/symlink/bq2970.pdf
[7] https://www.ti.com/lit/ds/symlink/tps3701.pdf
[8] https://jlcpcb.com/partdetail/C2864845
[9] https://jlcpcb.com/partdetail/C2653826
[10] https://jlcpcb.com/partdetail/C2861226
[11] https://jlcpcb.com/partdetail/C183096
[12] https://jlcpcb.com/partdetail/C2876101
[13] https://www.analog.com/media/en/technical-documentation/data-sheets/MAX20313-MAX20316.pdf
[14] https://www.vishay.com/docs/61536/sip32435_sip32436_sip32437.pdf
[15] https://www.ti.com/lit/ds/symlink/tps25980.pdf
[16] https://jlcpcb.com/partdetail/C2868416
[17] https://jlcpcb.com/partdetail/C2155835
[18] https://jlcpcb.com/partdetail/C36857140
[19] https://jlcpcb.com/partdetail/C20345239
[20] https://www.batteryspace.com/custom-polymer-li-ion-battery-3-7v-2000mah-7-4-wh-4a-rate-with-10k-thermistor.aspx
[21] https://www.batteryspace.com/Polymer-Li-Ion-Cell-3.7V-2000mAh-605060-2C-7.4Wh-4A-rate.aspx
[22] https://www.batteryspace.com/PCB-for-3.7V-Li-Ion-Battery-5.0A-limit.aspx
[23] ../../../../../projects/gameyboy-cart/README.md
[24] ../../../../../projects/gameyboy-cart/layout/stage-1-s/README.md
[25] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/bench-population.csv
[26] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/omit.csv
[27] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/terminals.csv
[28] ../../../../../projects/gameyboy-cart/layout/stage-1-s/review/receiver-gate.txt
[29] ../../../../../projects/gameyboy-cart/layout/stage-1-s/core-bom.csv
[30] ../../../../../projects/gameyboy-cart/layout/stage-1-s/holds.csv
[31] ../../../../../projects/gameyboy-cart/layout/stage-1-a/cartridge.md
[32] ../../../../../projects/gameyboy-cart/bom/stage-1-r1/README.md
[33] https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4361-1-4361-2.pdf
[34] https://jlcpcb.com/partdetail/C688270
[35] https://www.ti.com/lit/ds/symlink/tps25948.pdf
[36] https://jlcpcb.com/partdetail/C29997757
[37] SiP32437ADN-T5E3.json
[38] C2868416.json
[39] https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4368.pdf
[40] https://jlcpcb.com/partdetail/C688391
[41] https://jlcpcb.com/partdetail/C80628
[42] https://datasheet.lcsc.com/datasheet/pdf/c17a78852ebc4428bb7f125f4725039c.pdf?productCode=C80628
[43] https://datasheet.lcsc.com/datasheet/pdf/0c43e094421fa3c665b3e3d1d19985ba.pdf
[44] calculations.txt
[45] stock-summary.csv
[46] https://jlcpcb.com/partdetail/C21190
[47] https://jlcpcb.com/partdetail/C25804
[48] https://jlcpcb.com/partdetail/C25803
[49] https://jlcpcb.com/partdetail/C28323
[50] https://jlcpcb.com/partdetail/C30615
[51] https://jlcpcb.com/partdetail/C132788
