# r02 · why this architecture misses the budget

**return for architecture review.** the count crossed the review line in the interface group, before the final protection estimates. do not adopt this as a 112-part design. it is a cost and package test of one approach. no proven reduction versus `r01`.

## counting rule

[inventory.csv](inventory.csv) is the only list of proposed positions. `step=0` reconciles the original subtotal. `1` accounts for the output bank change. `2–5` are conditional groups. `S` is a semiconductor excluding the indicator, `N` another non-passive, `P` a passive including magnetics. one row per physical package, not per resistor in an array. `H01–H13` identify possible increments or redesigns, **not 13 components**. a question mark is not zero. rows with quantity 1 but no part number still count. no pads, external pack, crimp, socket, seals, fixture or game board in these counts. no layout side or footprint approval.

keep the five electronics and four interfaces by exact order code from the [commercial allocation](../commercial-delta-01/commercial-delta.csv). the nine photographed sites are comparison evidence only: substitute `USB1 → J1`, `SW1 → SW1`, `LED2 → D1`, combine `LED1` into `D1`, substitute commercial `U1 → U4` and `U4 → U1`, replace `Q1`'s presumed switching role with regulated `U11`. commercial `U10` and `Q4` belong to the same protected pack function, not two board stops. add `U6`, `U3` and `J2`. commercial photographs do not establish safety parity.

| choice | positions including support | reason and condition |
|---|---:|---|
| `CH32X035G8R6` | 3 | single owner, two supply capacitors. internal clock and timers. no separate normal sequencer |
| `BQ25185DLHR` | 6 | three reservoirs and two program resistors. no second charger. leave unobserved status outputs unused. independent actual-current evidence remains necessary |
| `TPS63031DSKR` | 6 | one magnetic and four capacitors. keep the regulated logic rail. do not omit it merely because the controller accepts a wider range |
| `TPS62827ADMQR` | 7 originally, 8 now | one magnetic, input capacitor, output bank, two feedback resistors and feedforward capacitor. no standalone power-good indicator. the fixed divider alone cannot select three levels |
| `YLLCGQ-01-2718-DA1` | 2 | switch and bypass. no assumption about drive polarity |
| `J1`, `J2`, `D1`, `SW1` | 4 | four interfaces counted once. no fixture substitution |

[core support](../core-01/support.csv) gives 19 reference placements. `C19/C20` means two nominal 10 µF, not a third part in parallel with 22 µF. `C10` is the logic input, `C11/C12` the output pair. do not inherit an old subtotal or the old feedback value. conditional reset, boot and signal conditioning are not included in 29.

## decisions by function

these are competing approaches, **not** extra rows to add. dollar values below are parts consumed per board on a five-board run before losses. prices exclude unknown support. use the [manufacturer register](evidence/documents.csv) for the cited pages and [live snapshot](evidence/catalog.jsonl) for catalog comparisons.

| function | preferred comparison in inventory | smaller or integrated alternative and disposition |
|---|---|---|
| policy, reset and indication | internal button pull, one `RNled`, `R1`, `C3` and external rail supervisor group. six additions | one 1 kΩ array, $0.021, replaces three $0.0015 bodies. prove brightness and drive. no safety use of a spare element. power-on reset alone has no independent evidence for partial rails. omit the filter only after reset timing proof |
| source detection | `Ucc`, bypass, 887 kΩ detect and pull, four at $1.7081 before two CC protectors | replaces discrete configuration resistors and comparator decoding in nominal operation. two resistors alone cannot revoke a grant. `STUSB4500LQTR` integrates dead-battery support and current outputs, but needs three capacitors plus sense/discharge and output support (pp4–6,11,16). `C506650` had zero stock. debug patterns can indicate current too. one decoder cannot prove its own output is not stuck |
| inlet and first power | `Uin` plus eight support positions, one unpriced. `Umux` selects the higher supply | reverse blocking, breaker and slew in one package. a diode alone cannot do those jobs. using only `SYS` loses first power. moving the breaker to serve as the charge stop can remove the only supply that authorizes it. divider ratios alone cannot give both required limits after an overvoltage trip |
| charge off | `U5`, one bias, `Q1` and three resistors, $0.4809 | `TPS2553DBVR-1` is active high and latches some overloads (pp3–7). the $0.5501 IC needs current programming and enable bias. it cannot supply independent source identification or a second charge stop. `CE_N` alone leaves no survivor with a welded command |
| vacancy | two separate contacts and two loads, $1.0906 | a shared switch, bus voltage or CC detection cannot reject both a dead plug and a welded proof. no travel credit from a lower package count |
| level and telemetry | six positions for two selection switches, legs, defaults and buck bias. four for measurement dividers, isolation, bypass and reset bias | `RNsel` replaces two discrete defaults. `RN1` replaces four divider bodies. `U13` has multiple channels, but available spare channels do not solve off-rail, return or contact faults. using its remaining channels for feedback couples a measurement fault to output selection. do not credit that saving. `TPS3701` alone detects absolute endpoints, not accepted intent. guard quantities remain unknown |
| board and pouch | 22 positions including independent pouch connector, comparator, bias and ladder reservations. port and charger group: ten positions at $0.6590 | strap-set `TMP302A` takes an IC, bypass and pull per hot-only site. replacing both dual windows could remove four positions **if** evidence ruled out local cold hazards. no such proof. sharing an alarm line can hide an open sensor. thermal gradients prevent one remote sensor from receiving credit for all sites |
| physical stop plus downstream current | `U17` with input bulk and bias plus `U15` with bypass, pull, shunt and threshold: eight positions, two unpriced | `TPS25974LRPWR` combines a switch and breaker, but needs support and has a 2.7 V minimum. it fails at a 2.4 V output. upstream it sees converter input rather than socket current and can retry a fast trip after about 30 µs (p29). `TPS259474L` has a similar retry issue (p34). retain separate downstream observation. neither a switch label nor a pack current trip replaces it |
| maintained time limit | `U16`, bypass and two biases plus the separate series-stop group: seven positions at $1.6146. **not selected for timing release** | `STEC01PUR` integrates a return switch and timer. the device alone was $1.9856. it needs at least bypass and programming resistor plus fault handling. return isolation, a shared metal return, delayed opening and missing retained denial defeat direct substitution. do not count hypothetical savings. compare the actual limits in [validation](validation.md) |
| persistent denial | `Umem` plus four support positions at $1.4899. count data storage once | volatile flip-flops and a final flash write fail loss-of-power retention. internal flash could remove five positions only with independent clean-write authorization, endurance, loss and stuck-controller evidence. neither internal flash nor this external memory proves a hardware permit. do not cascade logic packages until a candidate guard and timing budget exist |

keep the USB and load stop paths physically separate. share ordinary policy and diagnostics. do not assume a common healthy signal, supply, indicator package, held button or reset output can serve as independent proof twice. no second controller or programmable logic is in the preferred scope.

## count and price pressure

- [counts.csv](counts.csv) prices the subtotal after each group. the nine alone cost $6.2183, already over the $5 non-passive target. the nine plus just `Ucc` and `Uin` cost $9.3236. this exceeds the $8 non-passive review mark before any related support. a passive cleanup cannot remove that overrun.
- ledger order, not a build sequence: `Ucc` first exceeds the non-passive price review line. `Umux` takes the count above 50. `SW2` takes priced electronics over $12. `U12` takes non-passives over 20. `R37` takes total over 65. `U7` takes semiconductors over 15. the architecture goes back for review here. the later numbers size the problem, not approval to add parts.
- even the unrealistic test of keeping all 22 additional non-passives with **zero** additional supporting passives gives 51 placements. only 14 supports would fit under 65 vs 61 budgeted. the current approach needs 47 fewer placements to reach 65, before the open functions. this is not a mathematical lower bound on a different architecture.
- keep the original nine fixed in this pass. next compare a single **qualified inlet and charge permission function** against the whole inlet, not just `Ucc`. require independent shutdown and verified startup with no usable pack. if no combined approach can meet those conditions, reopen the integration boundary or the budget explicitly. do not let a new schematic silently choose.

## catalog method and exceptions

`evidence/catalog.jsonl` contains the selected search and detail fields and part-page observations, in Pacific time on 2026-12-18. 63 exact codes include 50 priced inventory lines and 13 comparisons, not 63 purchases. supplier evidence is separate from the inventory. no signed URLs, account data, cart or reservation. exact-code search via `POST https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2` with `keyword`, `currentPage=1`, `pageSize=50`, `searchType=2`. detail via `GET https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=...`. service via the [per-code links](prices.csv). confirm one exact-code hit, model including suffix, product type, library and all quantity bands. use the smaller of the two stock readings. recheck before any purchase.

[orders.csv](orders.csv) summarizes [prices.csv](prices.csv). for each distinct code use the quantity-specific tier at `q = 5 × positions`. let `m` be the larger of minimum and placement minimum, `l` the loss count, `p` purchase minimum. compare consumed `q`, pooled `max(m,q+l)`, after-minimum `max(m,q)+l`, and purchase `max(m,p,q+l)`. these are alternative material screens, not combined charges. do not apply a prepurchase minimum as an ordinary assembly term.

| scenario | five-board non-passives | five-board electronics | electronics per board | stock screen |
|---|---:|---:|---:|---|
| consumed | $93.7140 | $99.7680 | $19.9536 | enough for priced consumption only |
| pooled | $96.3706 | $104.0958 | $20.81916 | enough on snapshot |
| after minimum | $96.3706 | $104.8046 | $20.96092 | enough on snapshot |
| purchase | $102.4540 | $110.1792 | $22.03584 | fails: `C1848416`, 17 required vs 5 shown |

11 basic and 39 extended lines. `$18.7428` non-passives plus `$1.2108` passives per board consumed. no price for `Cslow`, `F1`, `R26–29`, `J3`, `R49–50` or any extra `H` work. no price for board, tooling, loading, X-ray, assembly, labor, external items, freight or taxes. the current schedule needs Standard for `C132554` and `C2680319`. the latter flags X-ray. `C49230424` lists wave soldering and manual processing, not the assumed reflow. keep one sensor in the estimate, not an approval. `C1848416` has exactly five shown, no reserve. no assembly quote or individual footprint/process clearance follows from library status.