# either of two faults can let rearm-01 restart while pressure stays high

**hold.** the independent review found no restart in 276 settled transitions without injected faults. the [local replay](test_review.py) matched that result and reproduced two ways to bypass the stop. keep the cell and heater disconnected.

## what happens when enable returns

read the regulator command (`U1.1`) first and the switch command (`U7.3`) second. `1` means on. these commands do not measure current. each case starts with an accepted draw. `GATE` stays high. `EN` falls and then rises before the original timer would expire.

| case | draw | drop | retry | total timer starts |
|---|---|---|---|---:|
| 03c board, no injected fault | `11` | `01` | `11` | 1 |
| rearm-01, no injected fault | `11` | `00` | `10` | 1 |
| rearm-01, `U11.10` stuck low | `11` | `01` | `11` | 1 |
| rearm-01, false release while `EN` is low | `11` | `00` | `11` | 2 |
| rearm-01, bus veto while `EN` is low | `11` | `00` | `10` | 1 |

- **same window:** holding `U11.10` low prevents the circuit from storing the stop. the timer keeps the switch command high. after expiry, toggling enable alone cannot start another window.
- **new window:** a false low pulse at `U10.13` clears the used grant at `U8.13` but leaves `U8.5` armed. when the pulse ends, the next enable edge starts another window. the local replay also reproduces this after expiry. the pulse alone does not restart the output.
- **control:** a bus veto clears both grants. removing the veto does not restore them. a return to idle, a new pressure edge and then a new enable edge restore `11`.

each fault row tests one fault in isolation. the model lets `EN` cycle without relying on software to reject a retry. it does not predict fault frequency.

## why the searches have different counts

the reviewer derived the logic from the exported connections and [maker tables](sources.csv) without running project code. the local replay uses [the pin model](edges.py). both assume a successful initial reset and a stable 3.3 V supply. each input change settles before the next.

| circuit | state and phase pairs | transitions | restart with pressure held |
|---|---:|---:|---|
| 03c | 56 | 282 | yes |
| rearm-01 | 55 | 276 | no |
| rearm-01, `U11.10` stuck low | 55 | 277 | yes |

the search changes pressure, enable, `CC1`, `CC2` or bus presence independently. it permits overlap between the three port signals. all three comparator outputs share `U8.1`. the search tracks whether a draw stopped during the same press. expiry is possible only with a live timer. the false release is a separate test.

the [original search](closure.json) compares the commands to a separate rule for each history. it permits only one active port signal and stops each path at its first mismatch. its 43 states and 169 transitions for rearm-01 answer a different question. do not add the two counts.

## limits and evidence

if only `U1.1` sees the drop, the [load model](outcomes.json) returns to 2.0734 V on retry. even a shared drop can escape if it is too brief for `U11.1 → U11.4 → U11.10` to store the stop. the [pulse study](pulses.csv) does not establish the shortest detectable drop. the 3 ns minimum at `U9.3` applies to the timer input, not `EN`. the nominal `R20 × C21` product of 4.7 s is not a maximum cutoff time.

the [earlier review](../../../bom/stage-2a/minimum-04/DESIGN_SPEC.md) used 100 kΩ for `R18`. this circuit uses 10 kΩ. with `C20` initially at 3.3 V, `clear` rebounds to 2.447 V after a 1 ms ideal clamp. that exceeds the assumed 1.98 V threshold. no minimum delay or partial reset protection follows from the capacitor.

the next circuit must reject both retries and still permit a fresh draw. it must also detect output loss and retain the stop through partial resets. all [five requirements](outcomes.json) remain on hold. the [03c copper review](../../../study/stage-2a/validation/review.md) does not cover this schematic.

## review inputs

all 12 files matched the review manifest at entry, exit and reconciliation. the schematic, PDF and both inventory files match the reviewed bytes. fresh exports match all 278 old and 294 new numbered connections. only `U8.2`, `U8.8`, `U8.9`, `U8.11` and `U9.3` changed among existing pins. `U11` and `C22` are new.

| reviewed input | SHA-256 |
|---|---|
| manifest | `72005dfa245202ad916145372c6ba035b564b0d4d803bc2850dca4c7ed75c101` |
| `03c.xml` | `a79899d7cf5deaf8ffb684c38b6d22e38771f35d18c0bbe171c03746e958ee26` |
| `nets.xml` | `879df9bb30b0acfa8c556b46d16fcaa8595cf9eeb1d0f5d98de377f934ec2026` |
| [Minimum.kicad_sch](Minimum.kicad_sch) | `b9ef8bf50d10c6363b9b636edb6a5f0fbc2656ac7111660cb667c540bca275a7` |