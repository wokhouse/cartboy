# safety lane · independent timeout and restart · 18 dec 2026 pt

**credit zero placement savings.** keep the two fixed timers and separate shutdown paths as the comparison control, not as a qualified design. the only part screened here that can interrupt a stuck power path itself is `STEC01PUR` [1][11]. investigate it as a separate series stop if the return can be isolated. it does not replace fresh-draw logic, the two independent stops, short-circuit memory or a cable interlock. the best like-for-like held-timeout candidate is `TPS3420DDRYR`, not the pulsed `TPS3422EGDRYR`; the swap saves nothing, changes input requirements, and stock is short for two per board at five boards [2][12][13].

**no order, no hardware changes, no physical tests.** `layout/stage-1-s` is a held bench comparison with the battery, sensor and output stages disconnected. none of the numbers below approves a draw duration, current, temperature or output level. retain the single dedicated controller only for normal policy and earlier withdrawal. do not let a verified program, game, watchdog, reset, button, charge status or plug notification grant heat. preserve draw-only operation, three regulated levels, idle-only selection, unavailable-level refusal and indication, and independent powered and unpowered cable inhibition.

## what was checked

- `inputs.sha256` pins the project files. `replay.py` compared all 781 numbered ports through 612 emitted `source_trace` pairs against the declared board by connected peers: 173 groups including 23 isolated terminals. it checked the bench list against the hold flags and pad owners. `peers.txt` lists the results; no routing, copper, package qualification or electrical safety proof follows.
- `bom/stage-1-r1/core-bom.csv`: 96 planned placements including 34 in `G7`; only one timer there. `holds.csv:G7` requires two independent stops, bounded timeout, retained lockout, no held restart or hot-swap pulse, and actual current decay. 1s instead has 161 fitted plus eight omitted positions = 169 allocated positions including unresolved `F1`, not 169 verified parts. the difference to 120 is 49 on that allocation, not permission to remove safety functions. do not add omitted parts again or combine r1 with 1s. `TP1`–`TP31` and `X1` are not fitted electronics.
- `J2 F1 Q2 Q3 U5 U6 U8 L2` are absent. without a fixture `R9` biases `RAW` low and `R44` biases `CABLE_FREE` low; `TP24` is not a plug detector. the model deliberately supplies valid levels to exercise starts. the bench cannot demonstrate powered cutoff. the 1s `review/ground-holds.txt` plating case at (96.0,64.3) mm loses `U22.2/.5/.6` and `C36.2`; a ground loss at (92.0,13.8) can isolate `U16` with `X1.2`. do not assume either device's response after loss of ground.

### different things being timed

1. **draw duration:** `U5.2 RAW → U12.1/U21.1 → IDLE/IDLE_B` at pin 6 → `U9.3/U22.3` active low [2][10]. pin 4 on each inverter produces `DRAW/DRAW_B` separately. the timers see continuous low at their own pins, **not** `STOP_A/B`, load voltage, current, a buck restart or even a fault forcing only pin 4 high. `U9.1 OK` shares a pull with `Q1`, `U15` and `U16`; `U22.1 OK_B` has its own pull. either low reaches both channels. `U13/U14` and `U29/U30` qualify the asynchronous clears of `U10/U11`. a cleared permission must survive the pulse ending [8][9].
2. **renewal:** separate `U1.16/.27` drive `U20.13/U23.13`; `U32/U33` read the two **RUN** outputs, not the final enables. `U36/U37.6 WAIT` drives `U34/U35.3 MR` [4][10]. `DONE_A/B` combine at both gates' pins 9/10. their rising conjunction clocks `U38.3/.11 CREDIT` and, inverted through `U40`, clears spent memory at `U27/U28.1`. idle rising at `U27/U28.3/.11` records release. an idle `REARM` rising edge at `U10/U11.11` can load readiness; a subsequent draw clocks pin 3. dropping a clock does not revoke a stored bit. an interval observed upstream is not proof either power element opened [8][9].
3. **power:** despite their names, high `STOP_A = U13.11 → U8.1` and high `STOP_B = U14.11 → U6.1` are enables. `TP11/TP12` are the command probes. `U1.20/.21` read conditioned draw and health through `U24` and `R49/R48`; `U1.22/.23` read separate power-good nets, not enable pins. `R19/R45` are bench pull-downs, unsuitable as the sole biases for the proposed open-drain power-good outputs. `ADC_O` senses the `OUT` node relative to board ground, not load current or voltage across a lifted return [5][6].

## decision table and placement deltas

mutually exclusive comparisons, relative to 1s. no deletes are authorized. fixed-timer group = `U9 U22 C21 C36 R25 R46` (six), of which `R25` is shared. wait-timer group = `U34 U35 C48 C49 R57 R58 R59 R60` (eight). `replay.log` also lists the distinct conditioning, mixed guard, renewal and grant packages. do not add those back as savings. none of the options eliminates their functions.

| option | local count including support | disposition |
|---|---|---|
| keep `TPS3422EGDRYR` | two ICs, two bypasses, two existing bus pulls; Δ0 | bounded pulse generator, not a maintained stop. keep clear and grant memory [2][12]. |
| `TPS3420DDRYR` | one for one at `U9` and/or `U22`; keep `C21/C36 R25/R46`; Δ0 before any extra input bias | maintained while both inputs stay low, not after either releases. screen as a stronger fixed veto only; not a drop-in approval [2][13]. |
| `STEC01PUR` | additive lower bound +3: IC, local 1 µF, timing resistor. +5 with fig. 3 two-resistor sensing divider. add one for a dedicated fault pull if read; the optional `HW_RESET` network adds three more, for nine with divider and separate pull. no parallel external FET assumed. | only plausible independent series interrupter in this comparison. in a **hypothetical** `U22 C36` replacement with `R46` reused, net +1 direct suitable signal, +3 divider, +6 with the extra notification network. these are parts floors, not a wired solution; signal conditioning, default bias, isolated sensing, transient control or fault capture can add more. do not subtract `U8`, `U6`, `Q2/Q3` (charge switches), or any restart logic [1][11]. |
| `LTC6993IS6-1#TRMPBF` | for a positive multi-second pulse comparable to the fixed range: IC, bypass, `RSET`, two divider resistors = five, +3 vs `U22 C36` retaining bus bias, before interface logic | push-pull window not compatible with a shared active-low fault bus. needs independent early veto, cancellation, bias and expired/fault memory; insufficient stock [3][14]. |
| `TPL5111DDCR` | IC, bypass and at least one timing resistor, +1 or more vs `U22 C36` before gating | reject: unsolicited startup pulse, manual high can extend the window; periodic mode retries by design [7][16]. |
| `TPS3808G33DBVR` | retain `U17` rail monitor separately; two wait groups of IC, bypass, `DONE` pull-up and `WAIT` pull-down. Δ0 | delayed return after reset, not a maximum-on timer or retained fault [4][15]. |
| `STM811SW16F` or `STM811TW16F` | compare `U34 U35` only. keep `C48 C49`; replace `R59 R60` one-for-one. removing `R57 R58` would nominally give six vs eight (−2), but adding two off-state `DONE` biases restores eight (Δ0). | reject direct substitution: changed rail thresholds, input bias, startup and wait timing; no credited deletion [23][24][25]. |

### why the part names are misleading

**`STEC01PUR`, ST DS13063 rev 2, tables 1 and 4, figs. 3, 5–9 and 23, §§6.1–6.4.** powered and idle, a valid rising edge starts T1 and closes a low-side transistor. a continuous high is allowed. on normal release the transistor **stays on until T2 expires**; it is not the immediate release switch. pulses with shorter gaps keep T1 running. a low longer than T2 before the deadline ends a normal cycle, with no T3 cooling. at timeout the transistor and `GDRV` turn off. a continuously high pin cannot exit that fault. a low lasting T2 starts T3; activity during T3 is ignored. after T3 a new electrical rise can restart. no independent draw, grant or physical fault clearance is checked. `GDRV` shares the same logic; it is not a second independent channel. `RESET/FAULT` is a 50/57/66 ms open-drain notification at the table conditions, not the duration of interruption [1]. `HW_RESET` is an edge notification, not a sustained cable veto. no credit for an asserted input across power rise, undervoltage recovery or the end of cooling, or for retention across lost supply [1].

**do not promise a six-second worst case.** table 4 defaults to 25 °C and 3.7 V. at both T1 straps low it specifies 4/5/6 s with **91 kΩ**; fig. 5 instead names **100 kΩ ±1%** for the minimum setting, and fig. 6 is typical [1]. T2 is 250/285/330 ms, grounded T3 is 60/69/80 s, not fixed 250 ms and 60 s. do not transfer these rows to a different resistor, voltage or temperature. resolve the resistor discrepancy, timer component opens/shorts, supply ramps and trip-to-current-decay bounds before selection [1].

**which signal drives it matters.** the maker's fig. 3 observes the switched load feed through a divider. a clean stuck-high enable is different from measured activity. monitoring a controller pin alone misses a failed stage it does not command. monitoring `OUT` alone can close the return on an already-live rail without a fresh draw. startup, low-level refusal, discharge tails, divided thresholds at all levels, and a missing signal with the transistor already shorted need separate tests. `X1.2` is now `GND`; an unmodified return, shell to chassis, test ground or shield can bypass a low-side switch. check the complete return, separate analog ground, power-ground and exposed-pad currents. fig. 23 shows 0.30 × 0.90 mm fingers on 0.50 mm pitch and 1.80 mm center land: nominal gap 0.20 mm. the 1s `process-sources.json` 0.25 mm pad and 0.15 mm different-net spacing screens each leave 0.05 mm nominal here, not an assembly, mask, same-net routing or reflow approval [1].

**fixed alternatives, TI SBVS211B §§5, 6.5–6.6, 7.3–7.4.** with `TS` grounded both use 6–9 s of valid continuous low. `TPS3422` has a PB1 pull-up and generates **one** 320–480 ms low, then releases even if held. two healthy pulses need not overlap; an early pulse can end 2,680 ms before the late one starts. `TPS3420` releases when either input goes high. 1s has pin 6 grounded, changing from `TST` to `PB2`; pin 3 still must remain low. do not assume the old pull-up or thresholds: `TPS3420` low must be ≤0.30 V, high ≥0.85 V. check the inverter at its real load and a detached input. the nominal open-drain output needs its bus pull. neither part is a power-on interlock: below 1.6 V the timing specs do not apply; below about 1.3 V even high impedance is not assured. if a monitored enable is itself removed by the timer, that low can reset the timer and let a stuck source try again [2][10].

**one-shots.** ADI rev F, pin functions, tables 1–2, figs. 3–4, start-up: `LTC6993-1` ignores edges during its positive pulse, starts with `OUT` low, and accepts another rising edge after recovery. it does not cancel on release or know whether a veto occurred. `-2` can extend indefinitely with repeated edges. even `-1` can hold an active pulse indefinitely if `ISET` falls below approximately 500 nA [3]; test an open setting path. TI SNAS659B §§5, 7.4, 7.5.2.1 and 9: `TPL5111` starts a pulse after power-on resistance measurement even in one-shot mode. when started manually, a long high can exceed the set duration and `DONE` is ignored while that input is high. neither is a direct safety replacement [3][7].

**supervisors.** TI SBVS050N tables 4-1, 5-1, §§6.5–6.6, 7.3.3, 7.4: `TPS3808G33` nominal 3.07 V, active-low open drain, holds reset while `MR` low or sense bad. open `CT` release is 12/20/28 ms under stated load. `MR` pulse width and assertion delay are typical only, not guaranteed cancellation bounds. reset is undefined below power-on reset. a high `WAIT` or missed cancel can grant a completion; the supervisor does not know whether drive ceased [4].

ST Doc ID 9873 rev 5, fig. 4, §§2.1–2.4, tables 5, 8–9: `STM811` is push-pull, low while reset is asserted and for 140–280 ms after release; output opens below 1 V. pins 1/2/3/4 are ground, reset, manual reset, supply. `S` trips at 2.85–3.00 V, `T` at 3.00–3.15 V over −40 to 85 °C. **both JLC descriptions say 4.63 V**, inconsistent with ST. verify reel and marking; do not select from metadata [23][24][25].

`screen.log`: if the `WAIT` driver opens but the board bias stays attached, ignoring leakage, `V_MR/VDD = Rdown/(Rdown + Rup)`. existing 18.7 kΩ ±1% with `TPS3808` minimum 70 kΩ pull-up gives a worst divider fraction of 0.21248 vs 0.30 low limit (rounded) [4][22]. with `STM811` 10–30 kΩ pull-up the range is 0.38161–0.65382, **never a guaranteed low** against 0.25 [23]. a 2.15 kΩ ±1% trial gives 0.17841 worst case but draws up to 1.5504 mA at 3.3 V [26]. `U36/U37` TI SCLS778D §5.5 provides no such loaded high guarantee at 3.3 V. a receiver joint opening can defeat even the stronger external bias. do not eliminate either bias by assuming an intact driver [9].

## failed assumptions and executable checks

`replay.py` uses the existing `timed.py` settle rules on the matched board, not a second independent implementation. 553 sampled event rows in `states.csv`. `A` drives both arm requests, `X` only A, `D` draw, `K` rearm, `R/U` reset/cable veto, `F/B` injected low on `OK/OK_B`. bits are in A,B order. `11` is both commanded, **not measured power**. assumed good supply, ideal gate settling, no analog delays. the fixed timers are external veto inputs, not simulated clocks. `timer_cases.py` separately exercises device timing abstractions.

| challenge | observed result |
|---|---|
| accepted start; held request; either timer alone or both injected at 9 s for 320 ms; restore while held; release and redraw without grant | each trace `11 → 00 → 00 → 00 → 00`. omit both vetoes: `11 → 11 → 11 → 00 → 00`. pulse-only level gating in `historical.log` resumed (`01011`), pulse plus remembered cancellation did not (`01000`). |
| force only one final enable high through the same test; separately force a whole package permissive | after timeout `10` for A, `01` for B, `11` if both forced. all outputs high in `U13` or `U14` also left one command high. all high in `U29` or `U30` held one until release. losing both clears on one `U10/U11` also left one high. the remaining path must interrupt by itself. |
| force `DRAW` or `DRAW_B` after the timer tap while raw idle and already granted | `10` or `01`; both forced gave `11` for a 10 s sample with both PB pins high, no timer demand. the paired override is a stress case, not a demonstrated single defect. after a good pulse `U1.20/.21` could read `11` with either `11` or `00` commands. |
| spent grant: requalify for 40 ms then draw with absent / continuously held / new idle `REARM` | `00 / 00 / 11`. two 6 ms disarms with a break, even with new grant: `00`. reset, cable veto or arm withdrawal and restoration under held draw did not resume. ideal reset plus already-high draw stayed `00`. replacing only the wait delays with 140/280 ms after spending the grant rejected 40 ms and accepted 281 ms plus new grant. |
| unused credit before first draw | after an earlier qualified wait, 1 ms disarm cleared `READY` but `CREDIT` survived. no new grant: `00`; new idle grant then draw: `11` without another full wait. an idle `OK` veto and restoration before use likewise permitted a new grant. not a post-use restart or proof of a physical release. |
| 1s receiver negatives | rescored the saved 1,134 negatives and replayed all eight `11` rows. **all eight require a new grant and a healed output fault**, not a missing grant. example: `U20` pins 3/6/8/11 forced `0010`, `ARM-low=01` for 40 ms after release. both `RUN` read low even though arm A never did. remove force, issue new idle grant and draw: `11`. the timer timed the wrong evidence. |
| ST state machine, not a device test | each sequence exercised 27 combinations of the table's min/typ/max points, not a joint tolerance rating. constant high stayed faulted; a recognized low, cooldown and new electrical edge restarted without independent clearance. two 3 s bursts separated by 0.5 s low each ended normally without cooldown; a 0.1 s gap did not reset T1. a level high spanning the end of cooling or power-up was deliberately not assumed safe [1]. |
| non-retriggerable window vs a short external veto | normalized active window, request held, veto comes and goes: `1 → 0 → 1 → 0`. no new trigger was required for the second high. the timing window alone did not consume permission [3]. |

**retry is faster than a draw timeout and may never be reported to it.** `U6 TPS62827ADMQR` TI SLVSEF9I §§7.3.5–7.4.2 can turn the high side off for about 100 µs after 32 current-limited cycles and retry by soft start while overload persists. it also resumes after cooling. its active discharge requires input voltage, so opening `U8` is not evidence of discharge [5]. `U8 TPS259474LRPWR` TI SLVSFC9C §4, §§7.3.5.2, 7.3.5.4, 7.3.8–9, table 7-3: persistent breaker overcurrent can latch; the output-short row says **not latched**, and fast trip can reapply current after a short deglitch interval (30 µs described). a latched event can clear on input power cycling or `EN/UVLO` below shutdown [6]. an upstream input breaker need not even see a buck-output short as persistent overcurrent [5][6].

with no independent fault indication, three successive 100 µs held samples stayed `11`; this is a control-path blind spot, **not simulated current pulses**. even after an injected timeout and successful stop, normal disarm, grant and draw could restore `11` without a distinct fault-clear event. a regulator retry during a live window also need not produce a new ST input edge: its switch may still conduct through the gap. the documented timer behavior for valid inputs is not a guarantee for arbitrary short-circuit waveforms [1][5][6].

## sourcing snapshot

18 dec 2026 pacific (UTC−08:00), exact C-code search/detail times. **all listed codes**: JLCPCB source, `smtWeld` / `SMT`, public part page “Economic and Standard”. ICs extended. `availability.csv` includes manufacturer, exact package, model-query and page timestamps, price-band matching, loss, minimums and preferred flags. counts matched at model, code and detail calls. no reservation, service/job confirmation, reel, stencil or reflow qualification. fees not returned are unknown. five-board screens are examples, not an order.

| exact part | code | stock | code/detail pt | note |
|---|---|---:|---|---|
| `STEC01PUR` | `C2965227` | 30 | 10:50:26 / 10:50:28 | one per board covers five; ST 16-lead VFQFPN, factory VFQFN-16(3x3) [11]. |
| `TPS3422EGDRYR` | `C70288` | 7,288 | 10:49:48 / 10:49:51 | two per comparison board [12]. |
| `TPS3420DDRYR` | `C1848416` | 5 | 10:50:50 / 10:50:52 | need ten for paired use; `minPurchaseNum=17` may separately constrain purchase. JLC says 400 ms; TI says PB-dependent [2][13]. |
| `LTC6993IS6-1#TRMPBF` | `C581045` | 2 | 10:50:54 / 10:50:56 | short even at one per board [14]. |
| `TPS3808G33DBVR` | `C43698` | 9,893 | 10:49:56 / 10:49:59 | three including `U17` [15]. |
| `TPL5111DDCR` | `C2870554` | 2,917 | 10:50:58 / 10:51:00 | function rejected [16]. |
| `STM811SW16F` | `C124715` | 15,146 | 10:58:47 / 10:58:49 | threshold conflict [24]. |
| `STM811TW16F` | `C112246` | 0 | 10:58:51 / 10:58:53 | threshold conflict; no stock [25]. |

support examples, not a selected BOM: 100 kΩ `0603WAF1003T5E C25803` [17]. 1 µF `CL21B105KBFNNNE C28323` [18], 91 kΩ `0603WAF9102T5E C23265` [19]. 100 nF `CL05B104KO5NNNC C1525` [20], 10 kΩ `0603WAF1002T5E C25804` [21]. 18.7 kΩ `0603WAF1872T5E C22893` [22]. 2.15 kΩ `0603WAF2151T5E C22901` [26]. stock, time and process for each in `availability.csv`. the two possible ST timing resistors are alternatives, not both used or qualified. divider values, transient measures, active conditioning and retained fault capture remain unresolved; a complete fitted count is still open.

## next decision gate

require a latest normal stop earlier than the earliest independent trip and a worst-case trip plus detection, propagation, switch opening, stored-energy decay and any retries below a separately justified safe envelope. neither bound is approved. independently detect and retain an output fault **before the first retry**, or establish that all permitted energy during detection and disconnect is safe. ordinary grant and cable or power recovery must not clear a persistent fault. require a verified physical release, both actual paths inactive, qualified idle, a new grant and a new draw. a shared sensor stuck cycling can mimic that history; challenge it separately.

before any live use, a separately authorized, current-limited inert-load test must measure both enables, switched nodes, differential load voltage and current, and integrate restart energy. exercise held draw and controller, each welded path, missing pulse, stuck timing resistor, return bypass, false release, power and reset skew, replug, each cable state, regulator retry, short removal, and sustained fault through ordinary rearm. reject any unqualified start or resumed current. no cell or heater on 1s.

## reproduction and sources

from this lane run `sha256sum -c inputs.sha256`, `python -B replay.py`, `python -B timer_cases.py`, `python -B stock_check.py`, `python -B screen.py`. the last two use captured records only. `historical.log` is the separate pinned `bom/simplification-01/check.py` run. `srcN.json` records manufacturer or page retrievals and checksums; `srcN.txt` is extracted text. [3] uses `adiweb.txt`, a full web extraction of the manufacturer PDF after direct byte download failed; no original-byte hash claimed for that document. `ledger.json` contains exact excerpts. manufacturer tables and JLC listings serve different purposes.

Sources:
[1] https://www.st.com/resource/en/datasheet/stec01.pdf
[2] https://www.ti.com/lit/ds/symlink/tps3422.pdf
[3] https://www.analog.com/media/en/technical-documentation/data-sheets/ltc6993-6993-1-6993-2-6993-3-6993-4.pdf
[4] https://www.ti.com/lit/ds/symlink/tps3808.pdf
[5] https://www.ti.com/lit/ds/symlink/tps62827a.pdf
[6] https://www.ti.com/lit/ds/symlink/tps25947.pdf
[7] https://www.ti.com/lit/ds/symlink/tpl5111.pdf
[8] https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf
[9] https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf
[10] https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf
[11] https://jlcpcb.com/partdetail/C2965227
[12] https://jlcpcb.com/partdetail/C70288
[13] https://jlcpcb.com/partdetail/C1848416
[14] https://jlcpcb.com/partdetail/C581045
[15] https://jlcpcb.com/partdetail/C43698
[16] https://jlcpcb.com/partdetail/C2870554
[17] https://jlcpcb.com/partdetail/C25803
[18] https://jlcpcb.com/partdetail/C28323
[19] https://jlcpcb.com/partdetail/C23265
[20] https://jlcpcb.com/partdetail/C1525
[21] https://jlcpcb.com/partdetail/C25804
[22] https://jlcpcb.com/partdetail/C22893
[23] https://www.st.com/resource/en/datasheet/stm811.pdf
[24] https://jlcpcb.com/partdetail/C124715
[25] https://jlcpcb.com/partdetail/C112246
[26] https://jlcpcb.com/partdetail/C22901