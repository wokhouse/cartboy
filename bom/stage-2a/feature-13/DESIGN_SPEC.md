# 2a · feature 13 | electrical review

[Board](../../../layout/stage-2a/feature-13/README.md) · [Parts and roles](parts.csv) · [Numbered pins](terminals.csv) · [Policy](../../../firmware/stage-2a/feature-13/controller.c) · [Results](results.json) · [Sources](sources.csv)

The standalone candidate has three levels, automatic draw, one cancellable preheat mode and charging. It does not have a proven independent stop or persistent service lock. Do not order or apply power. Keep the cell and heater disconnected.

## Why 80 parts

The 36 normal-operation positions from [core 12](../core-12/parts.csv) keep their part numbers. They cannot form this circuit alone. For example, they lack a source for `drive_in` and a second event input. Use [the inventory](parts.csv) for each position and both ends of each bias. These counts describe one implementation, not a lower bound.

| Function | Extra sites | Reason |
|---|---:|---|
| Isolate measurements | 5 | `U17`, `U18`, `RN13`, `C35`, `C36` keep live inputs off the controller before its supply rises. |
| Qualify a request | 2 | `U9` and `C18` admit one of pressure and preheat. Pressure interrupts preheat without a software sample. |
| Start before charge | 2 | `U13`, `C25` let the regulator use the inlet with the charge feed open. |
| Charge control | 11 | `U14–16` and their support interrupt the feed and enable separately. They check temperature outside the charger. |
| Stop and observe | 24 | `U7`, `U8`, `U10–12`, `Q2` and their support isolate power, store permission, limit duration and sense current. |

The thermal and stop groups share comparators. `U15` checks the reference and output as well as the charge path. It replaces the separate `Q3` clamp of core 12. Compared with [11b](../lean-11/parts.csv), the design omits nine positions and adds `U9`, `C18`, `RN15`. The controller drives both feedback arms. One output capacitor and resistor arrays reduce the count. Check stability, effective capacitance, leakage and faults in shared packages before accepting those choices.

The 19 semiconductor packages sit within 23 non-passives and 80 total parts. All exceed the [review thresholds](../acceptance-01/README.md). The [catalog snapshot](catalog.jsonl) covers 40 codes from December 19–20, 2026 PT. [Pricing](prices.csv) uses the greater of quantity plus loss and the listed minimums per code. At five boards this gives $65.2286, or $13.04572 each. Consumption alone gives $11.6062 each. Neither includes boards, assembly, fees, external hardware or freight. These are not quotes.

## What the checks establish

- The [host tests](../../../firmware/stage-2a/feature-13/test_controller.py) use 5 ms samples. A long press at rest toggles the lock. An idle tap changes level. Two taps request a fixed low preheat. A press cancels. Draw requires rest and a pressure edge. No continuous manual mode exists. The first stop frame asserts inhibit before the request falls.
- [DC analysis](levels.py) assumes regulation, a 1.3 Ω inert resistor and 20 mΩ wiring. It gives 2.206, 2.523 and 2.840 V across that resistor for codes `11`, `10`, `00`. These are not operating settings. `01` duplicates the middle selection. Low headroom must cause refusal, not an unreported drop.
- [Logic](logic.py) reports switch and converter commands in `U7.3 / U1.1` order. `U9.4` clocks `U8.3` before `U3.17` clocks `U8.11`. Both modes reach `00 → 00 → 11`. Timer expiry clears the first grant. The same held event and another request clock give `00`. A fresh event and new clock give `11`.
- An open `R14` raises the clamp input through `R24`. The [static screen](limits.py) gives 0.240 V minimum inhibit margin under its assumptions. This does not prove a physical stop. [Input checks](inputs.py) cover steady supplies only. An active CC pin or bus vetoes use. Neither can detect every silent plug. No cover switch exists.
- `U16.5` controls the feed through `U14`. `U16.9` drives `Q1` to pull `U5.4` low. The [charge replay](thermal.py) clocks feed before enable. Positive current enters the model cell. At room temperature it reaches +365.66 mA. With `CE_N` grounded it falls to −0.55 mA at the cold test point. With a welded feed it falls to −0.19 mA. Neither case resumes positive current on temperature recovery with both clocks high. Fresh clocks restore it. This uses settled points and a behavioral charger, not measured cell current.

## What blocks use

1. The independent pin review identified `U11.13` stuck high. That single fault masks the clear at `U8.13` even after `armed` falls. Both modes give `11 → 11 → 11 → 10 → 11` at run, expiry, recovery, request low and request high. Healthy logic gives `11 → 00 → 00 → 00 → 00`. A request clock alone can then start both commands without an event or running deadline in the fault case. The `accept_high` and `no_event` tests reproduce these failures, not a fix.

   Both commands depend on `U8`. Freeze the active latch outputs and hold the request high. A release or timer demand can leave `11`. An event gap without disarm also permits another request edge. The ordered software frames do not protect against a stalled writer. Require a stop outside this common failure and check held recovery before power.
2. The isolated 26.4 µF bank model reaches 36.15 A with 30 nH and 59.4 mΩ. This is not a physical fault limit. The upstream switch cannot interrupt stored output energy. Check interruption time, pulse ratings, heating, decay, contact resistance and restart with an authorized isolated fixture first.
3. Check source loss, partial supplies, input surge, charger startup, loaded regulation, the actual pouch curve and local hot spots. Both temperature windows share one sensor. Check the keyed harness, socket, air path and [factory decisions](../../../layout/stage-2a/feature-13/factory-questions.md). Physical detection of an unpowered plug remains open.
4. The C policy builds on the host and as a RISC-V object. It has no target startup, port driver, sampling clock or durable storage. The caller supplies the service marker after restart. Check physical persistence, reset options, pin defaults and local clearance. No game commands enter this controller. A purchased assembly would not run this policy on its own.
