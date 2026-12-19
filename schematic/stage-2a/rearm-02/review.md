# a single open can keep the load on during attachment

the independent reviewer reconstructed the stop circuit from the KiCad export and [maker tables](sources.csv) without running project code. the local tests reproduce the findings. **hold.** the command pairs below list regulator `U1.1` first and load switch `U7.3` second. `1` means an on command. `/n` counts timer starts, not elapsed seconds.

## pressure and enable

| settled events | commands / starts |
|---|---|
| idle, pressure, enable, release, disable | `00/0 → 00/0 → 11/1 → 10/1 → 00/1` |
| enable first, pressure, disable, retry held | `10/0 → 10/0 → 00/0 → 10/0` |
| draw, port signal, detach held, disable, retry | `11/1 → 10/1 → 10/1 → 00/1 → 10/1` |
| `U11.10` low: draw, enable loss before detection, captured loss, retry | `11/1 → 01/1 → 00/1 → 10/1` |
| draw, disable, false `U10.13` low, recovery, retry | `11/1 → 00/1 → 00/1 → 00/1 → 10/1` |
| disable and release, fresh pressure, enable | `00/1 → 00/1 → 11/2` |

`U8.3` clocks the inverse of enable into `U8.5`. `U8.11` clocks that grant into the second latch. `U8.8` is its inverted output. `U8.9` is open. [matched fault endpoints](faults.csv) use the same two histories on the previous and new exports. on 01, a stuck feedback output resumes the original window. a false drain pulse instead permits a second start. on 02, neither retry starts a timer.

[the search](closure.json) compares both commands and the change in timer starts to a rule based on external history. it toggles one input at a time. the three port inputs may overlap. each state remembers earlier stops. it stops a path at the first discrepancy. there are no mismatches in 367 nominal transitions, 367 with `U11.10` low or 377 without the loss comparator. these are separate searches, not reliability estimates. the pulse at `U10.13` is a separate [directed test](test_restart.py).

## remaining failures

1. **port:** with `Q2` open, pressure and enable held, any of the three port indications pulls `U8.1` low. `U8.5` clears but `RN5.4–5` holds `U8.13` high. `U8.8` stays low. draw, attach and detach give `11/1 → 11/1 → 11/1`. the independent review found this path. the [local model](power.csv) also leaves 2.0734 V on the load. a conducting failure of `U7` bypasses cancellation separately.
2. **timer:** a captured low then high on `U11.13` gives `11/1 → 10/1 → 11/2` without new demand. expiry followed by the same pulse also restarts the timer. forcing `U8.8` low with enable high and pressure absent gives `10/0 → 11/1`. these are separate pin faults.
3. **false release:** a direct disturbance at `U8.13` during a draw can still clear the second latch without clearing the first. a later enable cycle restarts it. the same disturbance after a captured enable drop cannot do so. this differs from the relocated comparator output `U10.13`.
4. **missed loss:** when the comparator misses the drop and feedback stays low, `11/1 → 01/1 → 11/1` resumes the existing timer. neither path has a proven minimum detectable pulse. a sole comparator miss still lets healthy feedback stop the command.

[regressions](test_limits.py) deliberately require these counterexamples. a passing test means the failure is still visible.

## supply and current

[46 simulated operating points](power.csv) distinguish independent charge cases from load histories. the charger uses a fixed 10 kΩ simulated thermistor. positive `cell_A` means discharge. the figures do not bound a startup pulse.

| simulated pack | disabled, healthy | enable grounded | hypothetical input open, enable grounded | logic with input open |
|---|---:|---:|---:|---:|
| 2.75 V | +0.140 mA | −88.095 mA | +0.145 mA | 0 V |
| 3.60 V | +0.183 mA | −440.992 mA | +8.817 mA | 3.3 V |

the [substitution model](power_paths.py) places an idealized input break before `U5.10` and `C10`. it uses 1 TΩ open, 20 mΩ closed and a 1 MΩ test bleed. the inlet stays at 5 V. a closed break with a healthy disable stops charge. an open break with failed disable stops charge but strands the depleted boot. an ideal upstream supply for `U6` restores logic, not `U5.6` temperature bias. the modeled temperature pin reads 0 V instead of 0.38 V. restoring the feed with enable grounded allows charge. these substitutions are not fitted parts.

with valid logic, forcing just `U1.1` low then restoring it returns the load to 2.0734 V. if the `R22` pickup sees the same drop, the output stays off. forcing only `U1.6` low and restoring it gives `2.0734 → 0 → 2.0734 V` even with enable sensing. the timer starts once. the model forces these levels. it does not predict floating pins or pack behavior.

## analog limits

`U10.10` sees one third of the logic rail. `U10.11` sees the mean of enable and `spent_n`. with the latter at zero, nominal comparison occurs at 2.20 V. the regulator specifies low at or below 0.4 V and high at or above 1.0 V. do not equate these thresholds.

[128 trial corners](closure.json) assume independent 1% resistor endpoints, 3.3 V ±5% and a combined ±10 mV comparison allowance. trial lows reach 0.4 V. trial highs stay within 0.4 V of supply. the smallest loss and quiet margins are 621 and 285 mV. at the adverse corner, the high enable must exceed 2.385 V with `spent_n` low. the 86 mV undriven estimate assumes both `RN1` pulls intact and no other leakage. these assumptions do not establish driver guarantees.

[24 pulse cases](pulses.csv) hold `spent_n` low and assume 3, 10 or 30 pF at the midpoint. the response model uses a single 866 ns time constant and a 40 Ω sink. it does not model the latch closing the loop. at 3 pF a 500 ns drop crosses the comparison threshold but does not pull `clear` low. at 10 pF the same stimulus does. halving the maximum simulation step from 1 ns to 0.5 ns keeps all classifications at the 0.4 V screen. this is not a guaranteed capture threshold.

`LM339LV` lists 600 ns typical under its test conditions. `R19` limits current from `C20`. after an ideal 1 ms clamp with `C20` initially charged, `clear` rebounds to 2.447 V. full recovery from a discharged capacitor has a 12.55 ms time constant, not a fixed delay. `R20 × C21` is 4.7 s, not a maximum timeout. timing, partial reset, first short pulse, residual energy and fault retention remain open. `U11` has a DYY pin table, but its exact order code appears in a different family addendum. do not transfer the other family's timing limits.

## evidence boundary

the independent review checked 76 terminals on `U1`, `U7–U11`, `Q2` and `RN5`, including three open pins. all 14 snapshot members matched before and after review and at reconciliation. the schematic, PDF, pin map, part register and source index match the reviewed bytes. a new export matches all 303 reviewed pin assignments. the snapshot hashes identify the review inputs. fresh XML can differ in metadata.

| input | SHA-256 |
|---|---|
| snapshot manifest | `c583c1203590e30209f44de9bbfe16c91e931ae2c02f6176d5213f8e99663fd6` |
| `nets.xml` | `39e05bacfc99c3c879e993c42deaeb6c4be51287e595d24a6b6cc6e58de93c7d` |
| [Minimum.kicad_sch](Minimum.kicad_sch) | `1da041bd36a0242fc7366a0085a816a7731198326d531239dfea7d97e9e20509` |
