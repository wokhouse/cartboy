# draw timing and safety logic · study 01

17 dec 2026, pacific time · **pre-placement study only** · [working list](../mm510-v2-16-pouch/non-passive-bom.md) · [comparison csv](safety-comparison.csv) · [test output](results.txt)

**let firmware end a normal draw. keep an independent limit and a way to stay off.** this was the intent of the existing timer line, not a reason for two chips to run the user interface. no candidate here qualifies a part for removal or releases the working list.

## division of responsibility

- **RP2354A:** handle the normal deadline, button debounce, level selection while idle, indicator, availability checks and diagnostics. on expiry withdraw permission, not just the indicator or a temporary output request. do not resume a held draw when software recovers. no preheat. game or update code gets no authority to create, renew or clear a safety grant.
- **independent hardware:** require a fresh physical draw, remove drive on release or veto, bound a sustained request even with a stuck controller, and discard the old grant after a stop. a fault lockout must survive automatic retries; ordinary release and a new draw alone are not fault clearance. default off during startup, invalid supply, reset, charging, programming and unrestricted game mode. a software mode flag is not an independent interlock.
- **why both:** a timer interrupt asks the processor to run code. a stalled handler can leave its previous request asserted. a still-running task could keep servicing the watchdog. the [RP2350 datasheet](https://pip-assets.raspberrypi.com/categories/1214-rp2350/documents/RP-008373-DS-4-rp2350-datasheet.pdf) includes the RP2354A, describes timer interrupts (§12.8.1), selectable watchdog reset scope (§12.9.4), reload and optional debug pauses (tables 1359–1360). use the watchdog to recover, not as proof the load turned off.

## what the timing parts actually do

- [B55 · TPS3422EGDRYR](https://www.ti.com/lit/ds/symlink/tps3422.pdf) has a **6–9 s** interval for continuous low at PB1 with TS grounded, then **one 320–480 ms reset pulse**, even if PB1 stays low (§6.6, table 2, §7.3.2.3). the pulse must cancel stored permission. never count it as maintained shutdown. these are device specifications, **not approved draw times**. a qualified upper limit must include sensing, logic, current decay and any restart energy. the latest normal stop needs margin before the earliest hardware intervention. replace the timer if either bound fails.
- [B56 · SN74LVC1G74DCUR](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) is the proposed memory, not a second timer. loss of clear, wrong startup state, a new edge during release of clear, or a stuck output can defeat it. validate reset assertion, timing, default-off and actual current interruption. a separate persistent fault policy is still missing.
- [B33 · YTL switch](https://file.icallin.com/static/lcsc/documents/2026-01-22/fa2eb09bb983524a9b942efd66802ecb.pdf) lists 12 s in the **typical** column at 3.7 V and 25 °C, not a maximum (p. 2). its test-pin diagram and table also disagree (pp. 3–4). do not substitute this for an independently bounded stop. recurring false edges are a different problem from a held-high signal.

## priced comparison

five-board consumption tiers, usd per board. unchanged passive quantities in every case. the two savings options overlap; do not add them. these are deltas on the priced subset only, not supplier quotes or approved substitutions.

| option | safety packages | safety $ | non-passive placements | non-passive $ | reduction $ |
|---|---:|---:|---:|---:|---:|
| working list | 9 | 5.7630 | 20 | 13.8970 | — |
| reprice B58 only · investigate | 9 | 5.2798 | 20 | 13.4138 | 0.4832 |
| combine B57/B58 · hold | 8 | 5.0802 | 19 | 13.2142 | 0.6828 |
| delete B55 · reject | 8 | 5.3621 | 19 | 13.4961 | 0.4009 |

**first check B58.** two [SN74HCS08DYYR](https://jlcpcb.com/partdetail/C5217079) packages instead of two `SN74LVC2G08DCTR` packages retain the separate signal conditioner and allow separate final drives. this buys no placement reduction, uses more pins and leaves spare gates. price advantage alone does not imply equivalence. the two new packages together cost $0.3172 at the consumption tier, versus $0.8004. unused inputs must have defined states.

**one fewer package:** replace B57 and both B58 packages with one [SN74HCS00DYYR](https://jlcpcb.com/partdetail/C5217356) and one `SN74HCS08DYYR`. each contains four gates with input hysteresis for noisy signals. this saves only another $0.1996 over repricing. keep the two final drives in separate packages. the trial grouping below **fails a shared-package fault**; do not adopt it. a single package driving both power controls would also create a common failure.

[TI NAND](https://www.ti.com/lit/ds/symlink/sn74hcs00.pdf) and [TI AND](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) tables 4-1 and 7-1 establish gate count and logic only. neither is a footprint swap. check thresholds at actual 3.3 V corners (no dedicated 3.3 V threshold row), input clamps with an unpowered rail, output loading, startup and the [flip-flop](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) edge-rate and setup requirements. the [catalog check](alternates.json) found both DYY codes in extended, SMT, economic and standard. no assembly or electrical qualification is implied.

## replay and fault check

```text
physical signal  →  independent timeout and release logic  →  stored permission
firmware         →  earlier veto, never a grant on its own
fault inputs     →  clear / lockout                    →  two separate stop requests
```

run `python3 -B bom/simplification-01/check.py` from the project root. this compares ideal requests, not a schematic or a test of switch current. the input stream records draw, hardware ok (including the timer pulse), and software permission, in that order. a separate run request is assumed stuck on. the model starts blocked, assumes an observable inactive draw, and assumes ordered events with no analog delay.

| held request | before | draw | deadline event | pulse over | still held |
|---|---:|---:|---:|---:|---:|
| stalled firmware, no hardware deadline | 0 | 1 | 1 | 1 | 1 |
| timer pulse without memory | 0 | 1 | 0 | 1 | 1 |
| timer pulse clears remembered permission | 0 | 1 | 0 | 0 | 0 |

the trial assigns input inversion, clock conditioning and one output to the NAND package. the AND package qualifies clear and the other output. a real sensor polarity, timer capture and startup release detector are **not established**. results of [the replay](check.py):

- all 8 prior sequences replayed. the trial matches the edge rule on 40 stable transitions across 5 reachable states, including checks with one final output forced on at a time. in 512 held continuations after an earlier firmware withdrawal or independent trip, varying the software request did not resume drive.
- **counterexample:** after a legitimate start, force the AND package permissive as one fault. this can lose the clear command while holding one drive high. the other drive still sees the old grant and a held draw. the timer pulse no longer stops the request. losing the timer observation, a stuck grant or a common stuck-high drive also defeats the ideal protection. this is not proof the baseline is better: it has no pin-level implementation yet.
- two spurious edges can still look like two draws. the model does not generate or qualify the fault bus. test chatter, short false releases, power loss, unplugging, hanging software, stuck outputs, and new requests through persistent faults separately. require a valid start as well as successful stops.

## other savings rejected for now

- B51 and B59: retain physical interruption and independent voltage monitoring. the [breaker](https://www.ti.com/lit/ds/symlink/tps25947.pdf) observes input current; table 7-3 distinguishes latched faults from other events. pulling enable low can also clear a latch. the [converter](https://www.ti.com/lit/ds/symlink/tps62827.pdf) can restart under overload. none of those proves output-short lockout.
- B63: board temperature is not cell or cartridge temperature. do not trade it for a processor temperature reading. retain the independent cell protection requirement.
- B64: [logic regulator power-good](https://www.ti.com/lit/ds/symlink/tps63070.pdf) falling threshold can be 90% of nominal, or 2.970 V for nominal 3.3 V, and has operating conditions. the [supervisor](https://www.ti.com/lit/ds/symlink/tps3808.pdf) has a nominal 3.07 V threshold and a reset delay. these are not the same guarantee. neither observes every controller reset.

**next gate:** before placement, trace the actual stop paths and reset domains. use a current-limited source with an inert load, no cartridge or live cell. force the software request high and hold the input through expiry, pulse release and reset. verify current stays off until a valid fresh event. repeat with either interruption path ineffective, and verify persistent fault lockout separately. no physical measurements, operating times, game isolation or safety approvals are claimed.

[component counts](safety-comparison.csv) are package counts, not gate counts. [saved tiers](../assembly-stock.json) and [new lookups](alternates.json) use the same date, not a simultaneous quote. [results](results.txt) also show a separate minimum-and-loss scenario. socket, pack, unresolved protection, fabrication, assembly and fees are excluded. [source index with file digests](sources.csv).
