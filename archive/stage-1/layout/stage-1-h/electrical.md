# stage 1h · what blocks a second start

**isolated fixture, not an approval to power the load.** `STOP_A` and `STOP_B` are active-high commands despite their names. `11` requests operation on both channels, `10` and `01` retain one command and `00` removes both. these are logic states. `U8` and `U6` are absent. no test measured current removal.

## the failure and the change

in [1g](control/board-1g.json), a brief low after a release could reach both release memories but neither run gate. the stale readiness state could then start both commands on the next draw, with no new `REARM` edge. [reproduction](review/pulse.csv)

[1h pin assignments](board.json) · [terminals](review/terminals.csv) · [probe positions](review/probes.csv)

1. `U27.3/.11` both clock from `IDLE`, and `U28.3/.11` from `IDLE_B`. both halves now store a release. the first half clears on `ARM` low at pin 1. the second clears only when **actual readiness** at pin 13 falls. an idle edge while armed still spends permission even if the draw was denied.
2. pin 6 still supplies `FRESH_A/B` to `U29.10/U30.10`. pin 8 now supplies `GUARD_A/B` to `U31.2/.5`. `U31.1/.4` also require local `RUN_A/B`. `U31.3/.6` drive `U13.9/U14.9`. pins 9, 10, 12 and 13 on `U31` are grounded. unused outputs 8 and 11 are open. `C45` bypasses the supply.
3. each command still needs a draw level and a stored draw edge. the direct run check on `U29.5/U30.5` remains separate from `U31`. [reach.py](reach.py) checks the complete numbered-board difference against 1g, including the ten changed existing pins, four resistor changes and two added parts.

logic references: [SN74HCS74](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf) pp. 3, 5–6, 10; [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) pp. 3, 5–6, 9; [SN74LVC2G14](https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf) pp. 3, 5, 7. [source records](sources.json) identify the checked versions.

## why the board gained two placements

the [no-extra-part trial](control/board-1h-rejected.json) connected the new guards directly to `U13.9/U14.9`. it blocked the single pulse but displaced a second check of the run signal. with `U29.6` stuck high, a missed readiness clear at `U10.13` and a low `ARM`, the trial retained `10`. the mirror fault retained `01`.

| active draw, stop demanded | 1g | rejected | 1h |
|---|---|---|---|
| `U29.6` high, `U10.13` misses clear | `00 00 00 00` | `10 10 00 00` | `00 00 00 00` |
| `U30.6` high, `U11.13` misses clear | `00 00 00 00` | `01 01 00 00` | `00 00 00 00` |

the four samples show the stop, recovery while held, release and another draw without rearm. [compound.py](compound.py) tests one high gate output or none, seven demands and four readiness-clear combinations. it found 40 cases worse than 1g in the rejected trial. the [final sweep](review/compound.csv) found none worse on comparable cases. of 1,092 total cases, 188 still retained one command. `-` means no corresponding gate on the earlier board. the rejected netlist is a regression control only.

## what a pulse can still do

in [capture.csv](review/capture.csv) a mask bit of 1 means that receiver saw low. order: `U20.13 U23.13 U27.1 U28.1`. the next two bits indicate whether a readiness clear can reach `U10.13` and `U11.13`. the model starts disarmed with power valid. it grants, draws and releases before the disturbance. the test does not specify a pulse width.

- **no fresh rearm:** 1g returned `11` in 7 of 64 cases. 1h returned `00` in all 64. these include the `0011` failure. [additional histories](review/pulse-followup.csv) include an intervening stop or a busy rearm.
- **fresh idle rearm:** 1h returned `11` for `0111`, `1011` and `1111` when both readiness clears propagated. the other cases included `10` and `01`. a return to `11` after a complete disarm and a fresh grant is intentional. a partial pulse must not be mistaken for an intentional disarm.
- **two disturbances:** the [two-pulse sweep](review/separated.csv) found no repeat without rearm. with a new rearm, `0011` followed by `1100` returned `11`. 104 of the 225 pairs containing no complete low sample returned `11` after rearm. the two memories can clear at different times. these counts are input combinations, not occurrence rates.
- **common package failure:** [shared.py](shared.py) holds the two outputs of `U31` at each binary combination, plus healthy operation. in the [80 combinations](review/shared.csv), both outputs forced high plus `0011` permitted `11` without rearm. the original paths still stop a normal disarm, but one shared package implements both additional guards.
- **lost release edges:** suppressing one clock branch still blocked immediate reuse. suppressing both clocks on one side can leave its command high on a new draw. losing both sides permits `11`. the two halves share a conditioner and package per side. [branch controls](review/release-faults.csv) · [busy rearm controls](review/disarm-faults.csv)

## bias and timing

[calculation](bias.py) · [results](review/bias.csv) · [controller sheet](https://file.wch.cn/download/file?id=443), pp. 26–27

| pull-down | net | assumed current | 1g model | 1h model |
|---|---|---:|---:|---:|
| `R9` | `RAW` | 10 µA | 1.010 V | 0.101 V |
| `R30` | `ARM` | 6 µA | 0.606 V | 0.0606 V |
| `R31` | `REARM` | 4 µA | 0.404 V | 0.0404 V |
| `R44` | `CABLE_FREE` | 2 µA | 0.202 V | 0.0202 V |

the calculation uses resistance at +1% and sums assumed positive input leakage. the new 10 kΩ part loads a 3.3 V high by 333.333 µA at −1%, before other loads. this is a sensitivity screen. the logic leakage test points are not guaranteed limits at the proposed voltage. the controller must not enable pull-ups. the fixture excludes the sensor and physical cable switch. verify their drive, bias during reset, and power-off behavior separately.

[settled graph](review/reach.csv) covers all 17,408 transitions from the 34 reachable states under the nine binary external inputs. none restarted a command without common disarm. it assumes simultaneous clock sampling and dominant clear. unequal capture belongs to the separate tests above. neither test predicts minimum pulse width, propagation delay, supply collapse, chatter or partial power. do not turn a flip-flop minimum pulse specification into a system-level timing guarantee.

## next bench checks

retain all [omissions](review/omit.csv). observe `TP11` and `TP12` separately, not just `U1.20/.21` which indicate combined draw and timer status. `TP17` is rearm and `TP18` is arm. check receiver timing at the packages, not just the source pad. require off at startup and after a stop as well as no restart on recovery while held. before considering a powered assembly, require evidence of a continuous disarmed interval, a maintained short-circuit stop and independent verification of actual output interruption.
