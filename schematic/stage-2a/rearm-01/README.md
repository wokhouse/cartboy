# rearm-01 · cancel the output window on enable loss

**hold · electrical review only.** the revised [schematic](Minimum.pdf) blocks a retry when both branches see the enable drop and the stop logic works. the [independent review and replay](review.md) found two separate faults that can restore both commands while pressure stays high. the [03c board](../../../layout/stage-2a/route-03/README.md) does **not** have this circuit. keep the cell and heater disconnected. no build, assembly or powered tests.

[editable KiCad project](Minimum.kicad_pro) · [parts](parts.csv) · [workbook](non-passive-bom.xlsx) · [numbered connections](terminals.csv) · [source index](sources.csv) · [outcomes](outcomes.json)

## what changed

03c only looked for the rising enable edge at U8.11. the stored grant remained set while enable was low. the timer therefore kept U7 closed. the failure was a return of upstream power inside one window, not a new timer pulse. reducing the timer or changing software would not remove that path.

this revision adds `U11` (four NOR gates in one package) and `C22` (100 nF bypass). five old terminals change: `U8.2` samples `en_n` instead of the rail, `U8.8` now exposes `spent_n`, `U8.9` becomes an intentional open, `U8.11` clocks from `ask`, and `U9.3` takes `run_ok`. `U3.17 → U1.1` and `U9.5 → U7.3` remain separate. the control and pressure sources did not change.

| pin | logic | role |
|---|---|---|
| U11.1 | `NOT (EN OR 0)` | on a GATE rise U8.3 samples this at U8.2. a request already high cannot arm a new press. |
| U11.4 | `NOT (en_n OR blocked)` | rising `ask` clocks U8.11 only after U8.13 has been released by the pressure grant. |
| U11.10 | `NOT (spent_n OR ask)` | after U8.8 goes low, losing `ask` sets `blocked`. feedback to U11.6 prevents another `ask`. |
| U11.13 | `NOT (spent_n OR blocked)` | drives the active-low timer clear. blocked removes the current window; a bare EN retry cannot release clear. |

`ask` must rise to clock the second flip-flop **before** `spent_n` can fall. at rest the two NOR outputs can both be low because both inhibits are asserted. operation depends on the order of release. `U10.13` sinks `accept` at rest. either active configuration pin or bus sense clears the first flip-flop via `U10.1/.2/.14`; `U8.5 → R17` then removes the second grant. normal expiry does not clear spent. the model requires a fresh pressure edge with enable low, then a separate enable edge. no firmware credit, cover switch or hardware preheat.

## matched trial

pairs are **buck enable / switch command**, not measured current. the timer was deliberately left available during drop and retry. numbers are settled ngspice results for the same behavioral 1.4 Ω fixture, not measurements. [all 26 endpoints per circuit](events.csv) · [normal schedule](normal.csv)

| event | 03c pair | new pair | 03c load | new upstream | new load |
|---|---|---|---:|---:|---:|
| initial accepted draw | 11 | 11 | 2.0734 V | 2.1327 V | 2.0734 V |
| EN low, pressure held | 01 | 00 | 0 V | 0 V | 0 V |
| EN high again, same pressure | 11 | 10 | 2.0734 V | 2.1327 V | 0 V |
| idle, new pressure, new enable | 11 | 11 | 2.0734 V | 2.1327 V | 2.0734 V |
| timeout with command still high | 10 | 10 | 0 V | 2.1327 V | 0 V |

[edges.py](edges.py) reads fresh KiCad XML for each circuit. the controls are the exported clocks, data, clears and NOR inputs. [dc.py](dc.py) shares the held [minimum-04](../../../bom/stage-2a/minimum-04/DESIGN_SPEC.md) analog blocks. the event model stores the flip-flops and breaks the NOR loop at U11.6 for DC convergence. the solve must reproduce the stored state on U11.10, and U11.13 controls the real modeled clear input. it budgets a trial 2 µA for U11. the 145 control samples agree with the original modes, settings, enables, charge commands, LEDs and load voltages at the recorded precision. this does not validate pressure, switching or timing.

## why the decision remains hold

- **sequence:** the [state search](closure.json) visited 43 states and 169 single-event transitions without a mismatch from successful initialization. it compares to an independent rule on the history of press, enable, port and expiry events. the control stops at each first divergence. the search assumes settled supplies and edges, one port indication at a time, and complete clear. it is not a timing proof.
- **restart faults:** the [review tests](test_review.py) reproduce the independent check of 276 transitions with overlapping port indications allowed. no retry restores both commands in that fault-free search. with pressure held, a stuck-low `U11.10` permits a retry inside the original window. a separate false release at `U10.13` lets the next enable edge start a second window, even after expiry. [commands and timer counts](review.md).
- **short pulse:** [21 illustrative transients](pulses.csv) keep U8 spent and close the actual four-gate feedback loop in ngspice. the behavioral gates use a half-rail soft threshold, 0.2 ns input transitions and assumed 3, 8 or 20 ns output time constants. the 1 ns low did not clear U9.3 in any trial. the 1 µs low did in all three. the chosen values are sensitivities, not part delays, guaranteed thresholds or evidence of load interruption. U9 requires a 3 ns minimum CLR pulse at 3.3 ± 0.3 V. that does not bound the pulse at EN. neither U11 nor U8 specifies all timing corners at 3.3 V in the cited tables. the timer RC and switch turn-off remain unqualified.
- **where loss is observed:** forcing only `U1.1` low and restoring it with `U11.2` still high returns the load to 2.0734 V. this is an isolated receiver stimulus, not an assertion about how an open pin floats. a shared logic net does not sense actual loss of regulated output. a separate false GATE with pressure at zero also starts the unlocked model. bridging the cutoff defeats it.
- **supply dips:** forcing the cross-coupled pair to the other stable state after a stop, or giving only the timer a false clear/release after expiry, can restore `11`. these deliberately adverse states do not predict behavior at a particular voltage. there is no qualified supply supervisor, measured reset sequence or retained severe-trip protection. a modeled full loss is not a brownout test.
- **other requirements:** [acceptance.py](acceptance.py) replays all five holds. an electrically silent cable still looks empty. the direct thermistor recovery screen still misses both limits. a wrong selector raises modeled power from 3.071 to 4.386 W. a forced-low charger enable still lets about 441 mA enter the simulated cell. no new feed break, current monitor, independent temperature sensor, energy bound or battery harness verification. the [earlier fixture matrix](../../../study/stage-2a/validation/fixture.csv) is for 03c; observe U8.8, U11.1/.4/.10/.13 and U9.3 here instead of the now open U8.9.

**next decision:** keep the latched cancellation, but do not carry this schematic into layout on the strength of the DC test. establish which supply and output losses the independent path must detect, then challenge the clear path across partial resets and divergent pin histories. establish minimum detectable low time and interruption energy against an independently justified load limit. the charger also needs an independent feed stop with a separate cold-start supply. no energized validation has been authorized.

## parts and evidence

67 placements, 12 semiconductor packages excluding the LED, 16 non-passives, nine bare contacts, 33 order codes. two sites over the 65-placement review line buy the stop memory and its local bypass. non-passives cost $9.3835 consumed at five, above the $8 review line; the timer, charger and regulator are the largest contributors. [all electronics](pricing.csv) cost $10.3668 consumed or $11.7821 per board after modeled minimums and loss, up $0.22582 pooled. assembly, PCB, fees, freight and external items excluded. no quote. existing codes reuse the dated 03c evidence. the [new catalog record](C42406136.json) matched search, detail and part page; 988 units at both inventory reads, not reserved. seven budgeted for five assemblies. the U4 process and TM pin remain open.

TI lists the exact `SN74HCS02DYYR` [under HC02](https://www.ti.com/product/SN74HC02/part-details/SN74HCS02DYYR). use that order addendum for the DYY0014A drawing, **not** the HC switching limits. the [HCS02](https://www.ti.com/lit/ds/symlink/sn74hcs02.pdf) pin page explicitly names DYY but its package addendum omits this order code. resolve the cross-listing before relying on Schmitt timing. [page numbers and hashes](sources.csv). the project retains the `Trial65` library name for identical review lands, not a count of installed components. it contains no stencil release.

## replay

```sh
bash schematic/stage-2a/rearm-01/verify.sh
bash study/stage-2a/verify.sh  # unchanged 03c control, including copper
```

requires KiCad 10 CLI, libngspice, Python and offline uv caches for openpyxl and xlsxwriter. both checks must report a hold. `python3 -B schematic/stage-2a/rearm-01/acceptance.py --require-release` deliberately exits 2. missing or changed evidence is an error, not approval. no board file belongs in this revision.
