# r05 / what can reapply current after a stop?

[decision](DESIGN_SPEC.md) · [models](desk.py) · [component roles](ports.csv) · [manufacturer locators and document hashes](evidence/sources.csv) · [r03 sources](../r03/evidence/sources.csv)

this is an electrical feasibility study. the arrows show function order. they do not define a schematic. the voltages, times and currents below are inert model inputs or results, not operating instructions. none establishes allowable exposure.

```text
controlled 5 V → inlet protection → protected supply ┬→ supply selector → logic converter → checks
                                                    └→ feed A → feed B → charger → SYS ↗
                                                                            ↕
protected pack → board fuse → signed current sense → pack branch ────────────┘
                                                        └→ regulated bank → two cuts → choke → socket → return shunt
                                                                       local diode across choke
independent limited contact test → two probe switches → two limit resistors → socket
```

## power before consent

retain the [r03 inlet](../r03/engineering.md) and reject the [r04 battery return](../r04/engineering.md). only the load uses the separate high-current branch. do not place the load on `SYS`.

| event | initial logic path | action |
|---|---|---|
| no usable supply | none | require passive off |
| 2.95 V pack alone | refuse | no assumed battery switch release |
| 3.30, 3.60 or 4.10 V pack | eligible `SYS` | start locked if protected pack and battery switch conduct |
| known 4.75–5.05 V source | protected bypass | both charge switches open during checks |
| missing or isolated pack | bypass only | no blind charging or heater start |
| source loss or brownout | selector or power loss | revoke, inspect record, never start on return |

[boot sweep](cold.csv). `TPS2116` chooses the higher input with both controls low. it is not two discharge diodes. see SLVSFG1A pp11–13 for fast handover limitations. `BQ25185` p7 gives 3 V **typical** falling cutoff and up to 210 mV hysteresis without input power. the battery-only admission estimate reserves another 50 mV before this test. it is not a guaranteed rising threshold. require the actual switch state. a tripped battery switch can still require port recovery.

- assume up to 100 mA from the logic output during start, including bank charging. require 75% conversion at 4.5 V. add 20 mA overhead and twice the nominal inlet ramp into 60 µF. the total is 170.92 mA before the raw attach spike. this uses the controlled 500 mA initial budget only. it does not qualify an arbitrary port.
- allowing 45 mΩ before the bypass and another 100 mV drop gives 4.642 V at logic input. `TPS63031` p5 gives 2.0 V maximum startup requirement. forced switching gives 3.267 V low. subtract 33 mV for line and load, then `3.07 × 1.015 × 1.025` for reset release. the remaining 40.05 mV must also cover unmodeled droop. a further 90 mV fails. check startup current, logic draw, reset delay and actual effective capacitance. neither fixed power path proves a transient.
- active scenario: 498 mA charger input plus 45 mA extra inrush and logic demand gives 662.85 mA. allow 120 mΩ per feed and 50 mV wiring. the comparison leaves 100.15 mV above `4.1205 + 0.33 V`. the 120 mΩ test condition is not a bound at every current. retain 130 kΩ and 680 Ω. the upper charge program estimate is 490.20 mA versus 450 mA low input limit. allow limiting or refusal. never change to 4.2 V to avoid a refusal.
- `TUSB320LAI` pp3,6,12. pin 7 low indicates an elevated class. pin 8 distinguishes the two. p6 allows 855–920 kΩ at the detector despite the 900 kΩ text. the model checks **both** bits against one raw 0.78–1.10 or 1.44–1.92 V observation. the other must be 0–0.12 V. the analog veto independently requires a contact above 0.729–0.756 V. it does not check both bits or reject two strong contacts alone. require a true withdrawal, fresh class and new deliberate grant after loss. do not interpret recovered voltage as a grant.
- the additional protected-supply window trips at 4.445–4.545 and 5.312–5.437 V under the reference and error assumptions below. the upstream breaker still has its own thresholds. neither window clamps transients. `TPS25947` p10 allows a 1 V deasserted indication in some unpowered tests. qualify each receiving threshold, reverse leakage and source loss at the actual pull current. retain the r03 overvoltage history test. no source, fuse or surge approval.

`UfA.5` and `UfB.5` drive separate `B2` inputs. `Q1` requests low on `U4.4` only after switched bias checks. `CE_N=1` in the tables means released, not a measured voltage. the divider does not reproduce TI's 1.8 V pull condition. challenge either switch welded and CE grounded separately. bound charge from `Cmid` and `C6`, earlier than any firmware update. the r03 screen allows 103.455 µJ in these capacitors. observe signed cell current, not the logic rail. `U4` has its own timer. this inventory does not implement the r03 independent five-hour comparison or guarantee that a feed cycle cannot restart charging.

## permission and restart

`11` means both relevant commands high in A/B order. `10` and `01` each leave one command high. neither means both poles opened. [release controls](failures.csv) · [veto cases](vetoes.csv) · [operating sequences](operations.csv)

1. start locked and prove idle. record denial before exposure. keep both requests low. a preparation level and two falling strobe edges give one credit per side. the probe gates stay clear. let the initial probe timer windows end. overlap the preparation level with the new valid request pair before withdrawing preparation.
2. for a load attempt, require the two timer windows before either final command. check pressure for draw and a separate deliberate request for preheat. use `00` only for preheat. check bank status. test contact through two timed gates. stop the probe before the main clocks. an observed loss retracts both requests. a loss in the blind interval still needs a physical timing test.
3. each positive strobe samples its own credit. its falling edge spends it. loss of either raw level asynchronously clears both main stores. `Ustay` and `Uor` also clear an unused credit after cancellation. removing that path reproduces `11` on delayed clocks after a failed contact test. `Utoken` data is not-busy. outside preparation, both raw inputs low also hold its clear active.
4. normal end requires release and measured off. hard expiry returns locked after clearance. severe events retain the service lock. reject held service and remote clear. the positive control supplies a new local action at verified rest. the [history replay](operations.csv) assumes a valid off witness and new authorization for the final cycle. it does not prove that witness.

| injected after a valid start | release A | held through recovery | extra edge | new valid cycle |
|---|---:|---:|---:|---:|
| r04 shared clock | 01 | 01 | 11 | 11 |
| split only, false A | 00 | 00 | 10 | 11 |
| split only, both false | 00 | 00 | 11 | 11 |
| split and spend, both false | 00 | 00 | 00 | 11 |

[192 comparisons](timing.csv) retain side and duration. the new model no longer uses the old RC thresholds. the six combinations use 1, 50 or 500 µs withdrawals. require at most 0.20 µs pulse shrink. `SN74LVC74A` pp7–8 lists 3.3 ns minimum clear, 2 ns recovery and up to 5.4 ns clear propagation. the input slope limit is 10 ns/V. check actual clock separation, pulse widths, power sequencing and token timing. a common missed clear still fails. correlated new preparation and strobes from a failed controller also fail.

`Ut` and `Utp` each contain one main timer and one probe timer. the control takes both main outputs from one package instead. `CD74HC221` pp1–3 gives positive outputs 13 and 5. reset release can trigger a pulse. no pulse alone authorizes the main gates. the model uses 70 and 71 ms main windows and 329 and 330 µs probe windows. these are deliberately different test inputs. `0.7 RC` applies at 4.5 V, not a guaranteed interval at 3.3 V. both main windows start on requests before the load. they never depend on one shared observation to start. actual gate taps return through `Ustat`. a stuck final receiver needs a surviving pole. no timing credit for firmware alone.

[package challenge](packages.csv) forces one package's relevant outputs high after a real start. open-drain high means release. compare 11 packages, three demands and both load modes. the final trial splits the timer votes across `Uc` and `Uqual`, and the startup bypass across `Ubus` and `Ublank`. `Uor` and `Ustay` handle separate final votes. each probe driver also occupies a different package. a current-only vote can no longer force the voltage window to agree. `Umatch` and `Uvalid` still produce the failures in the [decision](DESIGN_SPEC.md). the test does not cover arbitrary output patterns, sensor shorts, serial corruption or propagation races.

## continuous measurements

- `Uhot` and `Ucold` compare four continuously biased sensor voltages. `Rhot Rspan Rcold` form a 7.87, 6.81, 34.8 kΩ ladder from ground. the ladder tracks the logic rail. compare each 33 kΩ pull and its thermistor against the same two boundaries. `SW4` must close to supply the healthy pull. `TH4` remains separate on TS. neither a common line nor one compression switch proves attachment.
- use the [r03 thermistor assumptions](../r03/engineering.md), ±0.3% ladder error and ±6 mV combined error at 3 V minimum. the cold boundary spans 14.99–18.15 °C. the hot boundary spans 35.88–40.02 °C. at most 4.98 °C remains for lag, gradients and heating after the stop. these are restrictive screening windows, not real temperature limits. establish the actual pack curve and ambient mapping.
- [pins](pins.csv) and [port budget](ports.csv) cover serial recovery, two simultaneous scan banks and private service. read the two analog inputs as a calibrated pair. `Uout` stores a separate copy of intent, not independent human consent. it also updates address and indication. reject any shift error or changed intent during a grant. `Ustat` captures the previous physical state at the frame edge. keep memory select inactive during status reads. check every dead rail and alias before assigning back-power credit.
- the controller must check the [r03 denial word](../r03/engineering.md) before preparation. `BUSY` blocks memory selection while either request is high. the replay inherits 4,416 marker corruption cases, not an independently trusted writer. test interrupted select, lost supply and a severe event during the final clean write. a stalled controller must leave denial intact. no emergency rewrite assumption.

## wrong setting and first current

[levels](levels.csv) reuse the r03 feedback equation and tolerances. add both gate returns and bleeds to converter demand. allow 70–96 mΩ from bank to return and 140 mΩ upstream plus 50 mV reserve. `00` is not off. `10` must never start. only 4.10 V permits all levels across the three dummy loads. 3.60 V permits low and middle. 3.30 V permits only low. check loaded pack voltage or refuse.

`Ulevel` compares half the positive terminal with four taps on `Rl1` through `Rl6`. `Umatch` checks the two inner inequalities against the intent bits. the outer two limit the range. the result also requires return current after the initial delay. `[1000,1100,1110]` denotes the four rising comparisons, not pin polarities. the upper comparator inverts its result. the logic rejects an invalid nonmonotonic code. it cannot see the `10` selector alias if the independently accepted command was middle. check the physical selector separately.

require 0.6% total reference error, 0.3% per ladder and divider leg, and 6 mV combined comparator and leakage error. `REF3025` p8 gives 0.2% initial accuracy at 5 V and no load. that is not the total. the smallest terminal classification margin is 9.54 mV. software must separately use actual differential voltage, ±4% admission and ≤0.8% error. only 2.71 mV remains at the limiting corner. require additional evidence for droop, contact and waveform variation.

## limit the first discharge without hiding a short

`Lguard` is not the buck inductor. the bank and either surviving power pole precede it. `Dfree` spans only this inductor. the return shunt now sees socket current, not gate current. this topology requires an isolated return. grounding the shell elsewhere can bypass sensing. both channels use the same shunt and reference. neither two readers nor 250 mV on an old amplifier proves interruption.

1. the [Bourns row](https://www.bourns.com/docs/product-datasheets/SRP1038A.pdf) gives 4.7 µH ±20%, 15.5 mΩ maximum and 17 A at 20% inductance loss at 25 °C. require **3.008–5.64 µH differential inductance** throughout the fault. these limits extrapolate the tolerance and drop separately. the data sheet does not guarantee that extrapolation. check hot bias, size and saturation.
2. use the two `TLV3202` peak comparisons at the 30 mΩ return. apply ±2% to shunt and 26.1 kΩ top, ±0.3% to 1 kΩ bottom, ±10 mV total input allowance. trip spans 2.605–3.568 A. 20 mV extra overdrive requires at most 4.249 A. steady load peaks at 2.475 A. `TLV3202` pp5–6 tests other rails and a 15 pF load. no propagation guarantee for this assembly.
3. bound the rise as `Ipeak ≤ Ioverdrive + Vmax × delay/Lmin`. require 4.2 V maximum across the inductor and at most 2.5 µs to current extinction after overdrive. the resulting 7.7391 A screen excludes tail capacitance. 8 A allows at most 2.687 µs. the earlier logic-rail divider reaches 8.355 A and fails. the 8 A screen is an engineering choice, not proof of safety.
4. if at least 2 V remains across the inductor until overdrive, the conditional total time is 14.49 µs or less. this does not apply to a collapsing bank. `Q × R / V` with 14.1 nC, 75 Ω plus 2% and 0.65 V gives 1.66 µs. `CSD25404Q3` p3 uses other voltage and current conditions. measure actual gate charge, bias and switching stress. 240 mW against 250 mW nominal leaves little thermal margin.
5. [bank.csv](bank.csv) uses a voltage ceiling and a feed capped at 0, 6.4 or 10 A. while the feed holds voltage, integrate the series resistance and inductance. then solve `L di/dt = V − Ri` and `C dV/dt = Ifeed − i`. stop the calculation at first peak or assumed interruption, whichever comes first. `delivered_uJ` means loss in **all** modeled series resistance. `caught_uJ` means energy still in the ideal inductor at interruption. neither value measures socket energy.
6. all 144 driven cases reach modeled interruption before first peak. 12 unpowered cases peak first, including six without full overdrive. do not assume a shunt trip. check the voltage path independently through the earliest possible converter restart. `TPS62827A` p10 gives approximate times only. test diode failure, reverse paths and loop overshoot. at 4.2 V a separate 0.1 µF socket allowance stores 0.882 µJ. this does not bound its instantaneous current.

`blank()` tests a temporary bypass of level and minimum-current checks only. peak current control remains active. each released sink charges 4.7 nF through 5.62 kΩ toward the logic rail. compare with a 33.2 kΩ bottom and 10 kΩ top divider. assume 0–0.50 V initial charge, 6% capacitance error, 10 mV aggregate threshold error and stable supply. the modeled delay is 31.62–41.60 µs. allow 6 µs each for the start sequence and the stop path. the 4.7 µH rise leaves 1.79 µs. the 50 µs fault screen leaves 2.40 µs. the 6.8 µH alternative misses startup by 8.86 µs. check discharge current, actual rise, stagger, load step and worst-case delay. a common failed bypass still defeats prompt detection.

power tests remain out of scope. future evaluation requires a separately authorized current-limited cell emulator and inert loads. observe both commands, signed currents, bank, switch midpoint, both socket terminals and residual inductor current. reject any unexplained pulse, unbounded energy or missing independent limit.
