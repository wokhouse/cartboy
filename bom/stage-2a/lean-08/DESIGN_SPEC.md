# 2a · lean 08 · 65 proposed placements

**Use this as the next design baseline, not as an edit to the routed board.** The standalone behavior works in the desktop model. There is still a charge fault to resolve before capture. Keep the 50-part target and require a design review above 65. The last schematic is [07](../../../schematic/stage-2a/rearm-07/README.md). The last route is [03c](../../../layout/stage-2a/route-03/README.md). Neither contains these changes.

[One inventory](parts.csv) · [budget](budget.csv) · [changes by reference](delta.csv) · [user actions](ux.csv) · [risk decisions](risks.csv) · [replay details](evidence.md)

## What using it should feel like

Start locked. Unlock at rest, select low, middle or high and draw. Changing the setting mid-draw does nothing. If the battery cannot support high, say so and leave the accepted setting alone. The button never turns on the load. Release ends a draw. A sensed powered port locks the unit, whether charging or full. Unplugging does not unlock it.

The [host replay](ux.csv) starts all three levels and refuses high at a simulated 3.75 V. It stops an active draw on attachment, charges only after rest and requires a fresh unlock. A wrong selector trips service on the next sample. The host first cancels the socket permission, then removes the regulator request. This order prevents a restart in the [failed feedback test](evidence.md#review-findings) without another part. The service record survives a simulated reboot, not a demonstrated power loss.

At a settled 3.6 V supply and 1.4 Ω inert load the [three outputs](load.csv) are 2.031, 2.427 and 2.824 V. The electrical comparison also covers 1.3 and 1.5 Ω. These are not cartridge settings. A low corner reaches 1.983 V, below the 2.0 V reference. The charge model accepts 20–31 °C on a nominal whole-degree sweep. Expect refusals outside that narrow band. Do not promise the full pack range.

No cover switch. The baseline detects either live configuration contact or bus power. A completely silent plug is indistinguishable from no plug. Keep that older constraint visible as a separate product decision. Physical preheat and game hardware were absent in 07 too. Keep the [virtual controls](../../../study/stage-2a/features/README.md) separate, with no hardware path for manual firing. None of these exclusions count as savings.

## Where the 44 positions went

| function | 03c | 07 | lean 08 |
|---|---:|---:|---:|
| regulated levels | 13 | 13 | 13 |
| controls and feedback | 10 | 10 | 9 |
| pressure | 2 | 2 | 2 |
| charge and connectors | 14 | 33 | 16 |
| logic supply | 5 | 7 | 7 |
| cutoff and shared sensing | 21 | 44 | 18 |
| **total** | **65** | **109** | **65** |

Against 07: retire 48 positions, add four resistor networks, change one part and rewire 15 others. The 45 local matches do not establish end-to-end compatibility. Against 03c: 17 retirements and 17 additions. Do not reuse its ground return. The new socket return is `rsock`, not ground. [Delta](delta.csv) includes both baselines. [Retirements](retired.csv) lists removed positions across the union, not another parts list.

- **One controller.** `U3` handles routine sequencing, preset checks, release, indications, charge admission and recovery. Remove the second start pulse, extra grant clocks and separate startup-current allowance. Keep the raw output and return observations. A brief contact loss between samples can go unseen.
- **One maintained physical stop.** `U8` stores the pressure and request edges. `U11` implements cancellation. `U10/U12` can clear the grant on port activity, excess current or expiry. `U7` disconnects the socket even with the regulator still enabled. Without it, a stalled controller could leave the load on.
- **Two different ways to stop hot charging.** One comparator inhibits the charger. Another package with a separate threshold disconnects its input. The 07 failure disabled both with one open output. [08](charge.csv) stops that case with the request held. The two paths still share the pack thermistor and logic rail.

```
USB-C ──┬── U14 feed cut ── U5 charger ── protected pouch via J2
        └── U13 selects USB or U5 SYS ── U6 logic rail ── U3
pouch ── U1 regulated output ── C2/C3 bank ── U7 ── socket ── R32 return
                         U4 pressure + U3 request ── U8/U11 ── U7 permit
                   U10/U12 port, current, expiry ── clear permit
                 J2 sensor ── U10 → feed / U12 → CE / U3 → observation
```

## Count rule for the next change

The minimum functions and their support use 41 positions: 13 levels, 9 controls, 2 pressure, 12 basic charge and 5 logic. At 50 that leaves nine. Keep `U13 C25` so the controller can start with the feed off. Keep `U14 R13 RN6 RN9` for separate charge interruption and references. Keep `U7 C16` for a physical socket break and `R32` to observe current. Those nine positions alone cannot implement the controls behind them.

These 15 positions account for the gap to 50:

| function | positions | count |
|---|---|---:|
| Store and cancel permission | `U8 C17 U11 C22` | 4 |
| Detect faults | `U10 C19 U12 C24` | 4 |
| Set the shared trip threshold | `R14` | 1 |
| Time and reset the window | `R38 C32 Q2` | 3 |
| Provide bias, timing, voltage feedback and isolation | `RN7 RN8 RN10` | 3 |

This is one allocation, **not a proof that 65 is minimal**. Reconsider a whole function before trading away sensing or local bypasses. Do not count external pack protection as a board component or as proof of socket protection.

For each addition, name the failure, the harm and why the present parts miss it. Specify a test that could change the decision. Price the net difference with all supporting positions. At 65, replace something or reopen the architecture. A timing uncertainty calls for a measurement, not an automatic extra timer. Aim for 50 by integration, not by moving parts to a test fixture.

The [five-board model](pricing.csv) uses historical prices, not quotes. It gives $11.41182 each vs $14.01994 for 07 and $11.55628 for 03c. The $8 electronics target remains unmet. The 15 semiconductor packages and 19 non-passives exceed targets of 10 and 15. Counts overlap.

Non-passives cost $9.93276, above the $8 review line. The biggest contributors include both power converters, the charger and two comparator packages. Retain them for regulated behavior, controlled charging and physical stops until a substitute demonstrates those functions.

## What changes the decision

1. **Cold charging is the first circuit question.** The model refuses to start charging at 5 °C. After a normal start, either a grounded `CE_N` or an open cold detector defeats the hardware stop. Software stops charging at the 19 °C sample, but the model does not bound the delay. Changing `R13` alone cannot supply the missing cold stop. Test independent cold control of the existing feed switch against the [healthy, fault and recovery cases](evidence.md#review-findings) before adding hardware.
2. **Output faults need bounds, not a bigger truth table.** Establish time to interruption and current through the switch, shunt and contact during a short, through decay and before retry. Check the actual timing capacitor after bias and rapid reuse. The ordered stop requires a responsive controller. Check the independent deadline with the request stuck on.
3. **Keep interface work separate.** Check sensor test pin, pressure transfer, harness polarity, actual protection and input surge before physical use. A cost or documentation exception is not equivalent to a reproduced electrical failure. The [register](risks.csv) assigns the next evidence for all 12 roles. No new sensor count follows from a list of thermal locations.

This is a pre-schematic comparison. No new board, firmware, ordering or powered work. [Reproduce the evidence](evidence.md#replay).
