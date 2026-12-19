# gameyboy-cart · 2a · r03 engineering decision

**reject this implementation for capture. hold.** keep the electrical corrections below. do not adopt the programmable guard or order this inventory. no circuit was built, powered or drawn. keep the pouch and heater disconnected. all load values below are for models of inert resistors, not cartridge settings or safe exposure limits.

r02 stopped with functions unallocated. r03 costs one complete *candidate allocation*, subjects it to counterexamples and rejects it on size, cost and uncovered failure modes. it is not a verified count for manufacture. [r02](../r02/DESIGN_SPEC.md), the [r01 drawing](../../../schematic/stage-2a/r01/README.md) and their checks remain intact. the root README is itself a pinned r02 input. the r01 independent review did **not** review r03.

## what to keep

| problem | decision | result and limit |
|---|---|---|
| no power with feed locked and a depleted pack | power the checks before both feed switches. do not require the charger or its temperature bias to start the controller | independent startup path; 4.640 V screened at the logic input vs 2 V startup. assumes the stated source, ramp and load envelope |
| feed can charge with enable shorted or invalid | keep **two** normally open feed cuts in series, one per authority, in addition to charge enable. prequalify the actual pack sensor without charger bias | a welded cut cannot supply sustained current through an open second cut. stored charge and bypass still have to be measured |
| bare charger TS misses +10/+45 °C | read the pack continuously on a separate divider. use another physical sensor on the pouch shoe for TS. check port, charger and load separately | explicit worst-case code windows, including recovery. no inference from a nominal beta to actual ambient or thermal lag |
| wrong level despite power-good | capture a separate accepted code, probe before closure, measure loaded differential voltage and current, refuse low headroom | **18 of 27** valid-code dummy points eligible, **9** refused; **9** more invalid-code cases refused. no fallback. [results](levels.csv) |
| a short discharges the output capacitors before a slow switch opens | remove the 6 A switch candidate. put two independently released pulse-rated poles **after** the bank and the sensing shunt in the delivered path | all 324 initial RC cases exceed 6 A. they also overdrive the linear sense range. do not claim a 1 µs stop. [fault record](shorts.csv) |
| timeout can reset its own trigger | start the non-extendable counter on the attempt, observe both final controls, store the reason before release, require measured off and new idle credit | the modeled timers survive a lost observer or stalled request in either mode. no timing implementation or test credit |
| severe trip followed by loss of all power | write and verify denial **before** any opportunity to transfer energy. never depend on a final write to revoke permission | 4,416 interrupted-record cases. normal clean boot stays locked, incomplete operation goes to local service. dirty ordinary interruptions are intentionally conservative |

[engineering calculations and control contract](engineering.md) · [all 12 roles and discriminating tests](coverage.csv) · [control pins](pins.csv) · [conditional guard pin budget](guard.csv) · [edge sequences](paths.csv) · [model results](results.json)

## architecture review, not a request for a bigger budget

The nine retained parts are U1, U3, U4, U6, U11, SW1, D1, J1 and J2. Their original eligibility restrictions still apply. One CH32X035G8R6 owns policy. No game electronics, second MCU, GreenPAK, duplicate user state machine, USB data or peer power. **Exception studied, not granted:** [r02](../r02/DESIGN_SPEC.md) excluded programmable logic. The costed `Ug` is a flash-configured hardware interlock, not code running on a second CPU. It still *is* programmable logic. Its job would be timing, checking observations and controlling the record. This tests whether reopening that exclusion actually buys enough integration. It does not. No HDL, logic fit, bitstream or programming process is assumed.

| cumulative subset | chips | non-passives | placements | parts/board at five |
|---|---:|---:|---:|---:|
| target / review above | 10 / 15 | 15 / 20 | 50 / 65 | $8 / $12 |
| nine plus support, second output capacitor included | 5 | 9 | 29 | $6.7606 |
| reset and policy | 6 | 10 | 35 | $7.5380 |
| protected input | 12 | 17 | 55 | $11.5231 |
| charge and pack | 16 | 22 | 65 | $14.4667 |
| controls and mechanical proof | 17 | 26 | 79 | $16.6014 |
| analog observation | 22 | 31 | 99 | $21.3635 |
| socket | 29 | 38 | 122 | $26.8103 |
| interlock | 35 | 44 | **143** | **$46.7965** |

The columns overlap. The 44 non-passives consume $44.1142 per board, vs $5 target / $8 review. The interlock IC alone costs $16.8867. The input alone takes the running non-passive cost above review. Charging exhausts the placement allowance **before** appliance controls, sensing and load interruption. The 29 starting positions plus the 35 new non-passives leave room for just one more passive at 65. The proposed circuit uses 79 more passives. There is no resistor-packing route to 65 here.

**Do not turn this into 31 claimed safety additions.** [delta](delta.csv) reconciles 112 counted r02 positions to 143 here: 39 retired, 70 new, 57 with the same code, 12 changed codes and 4 previously unknown codes now assigned. One reference can change duty. r02 also had 13 unquantified questions, not 13 fitted positions; never subtract them as savings. The 422-site r01 trial is not a comparable baseline.

I screened smaller approaches with [priced substitutions](alternatives.csv), including support. Quad drivers, resistor and capacitor arrays take a like-function comparison from 165 to 143 conditional sites. The 22-site difference is **not** a saving from r02; it costs more and trades away placement freedom. Restore individual bypasses if loops cannot be kept local. Removing a feed, cutting only before the bank, or counting the classifier twice fails an identified single-fault test. Even granting *zero* area and cost to both monitoring and enforcement leaves 102 positions at $22.0482 per board. This is a bound on this partition, not on all conceivable boards. The next cost reduction has to replace power-path blocks and their support, not add a different logic chip. Do not buy the FPGA to solve this.

**Smallest next decision:** for the unchanged standalone requirement, reject a front end unless it can start the checks with the feed open and show two independent current stops, including power loss and one shorted enable. Use the two-feed arrangement here as the functional comparison, not an approved schematic. A replacement must displace the protected-input and charging support too, not just the guard. For the present load path the decisive unresolved evidence is a bounded short waveform and turn-off at the actual overdrive. An allowable pulse, thermal limit and earliest possible retry are required before any future powered validation. The [qualification table](coverage.csv) gives the other tests. No user preference or new permission is assumed.

## inventory and replay

- [one conditional inventory](inventory.csv), [running totals](counts.csv), [per-code tiers and quantities](prices.csv), [cost scenarios](costs.csv). `S` semiconductor excluding LED, `N` other non-passive, `P` passive. All counted sites have one proposed orderable code. This does not close the footprint, wiring, clamp, adjustment, protection-coordination or process gate. Unresolved corrections have unknown cost and quantity.
- 65 distinct inventory codes. Matched exact search/detail identities, complete price bands, stock and service observations from [r02](../r02/evidence/catalog.jsonl) and [new evidence](evidence/added.jsonl), Dec 18 2026, 15:31–17:29 PT. One unused alternative in the new file supports the driver comparison. Five-board consumption $233.9825; minimum/loss scenarios $241.7951–245.2619. No shortage against the lower stock reading in those snapshots; not reserved. Not a quote: no PCB, setup, labor, X-ray, shipping, external pack, socket, enclosure or harness. Standard assembly needed. `U3` remains a reflow design assumption; `C49230424` reports THT/wave. Resolve before ordering. Do not turn its bore into an electrical pin.
- [PDF sources and hashes](evidence/sources.csv) plus [r02 references](../r02/evidence/documents.csv). `fram` here is **MB85RS16**, not r02's I²C memory. [Official package list](evidence/xo.csv). The price snapshot is not a ratings sheet. Additional electrical and physical qualifications are listed in [engineering](engineering.md).
- [21 tests](test_r03.py), [model](study.py), [auditor](review.py), [201 adversarial cases](challenges.csv). Stuck, missing, transfer, early-clean, restore and lost-sense negative controls are expected to fail in mutated models. A pass establishes model consistency only. The gate sweep enumerates 32,768 raw bit vectors, not 32,768 board tests. No independent review of this revision.

From `bom/stage-2a/r03`, read-only, no packages or network required:

```sh
sha256sum --strict --quiet -c SHA256SUMS && sha256sum --strict --quiet -c inputs.sha256 &&
(cd ../r02 && sha256sum --strict --quiet -c SHA256SUMS && sha256sum --strict --quiet -c inputs.sha256) &&
python3 -B -m unittest -q && python3 -B review.py
```
