# stage 2a / r05: the control circuit uses the full parts budget before the safety checks

**hold before the power schematic.** keep the original nine as references, not the complete parts list. reject the 195-position trial. it is a model for fault tests, not the next board. keep the pouch and heater disconnected.

this trial uses one controller and no programmable logic. it replaces the rejected guard with actual comparators, timers and memory. it tests both the input and the output. the simpler control policy does not make these parts disappear.

## decision for jade

**reopen the controller and both power stages together for a low-count design.** keep one policy owner and independent physical interruption. keep the three presets, real draw sensor, cable veto, charging and fault recovery. do not start another pass that replaces only one regulator, timer or logic package.

this changes the [fixed controller decision](../../architecture-02/README.md). it needs your approval. the alternative is to separate the cost and count goals for a validation board from the product goals. a larger allowance would not resolve the remaining faults. neither choice authorizes a schematic, a supplier inquiry or a build.

## what the desk tests changed

- **startup.** the original logic converter now has a path from the protected inlet before either charge switch. the 3.60 V pack case no longer goes through two discharge diodes. the static reset margin is 40.05 mV after a separate 33 mV allowance. the model refuses a 2.95 V pack alone. an eligible source can power the checks with that same pack and both switches open.
- **unwanted restart.** a single request release now clears both feed commands. separate clocks alone still fail when both pulse again. each clock now consumes its own authorization. canceling an unused authorization also prevents a delayed start after contact loss. [r04](../r04/DESIGN_SPEC.md) restored both commands in 192 rows with a false clock. [r05](timing.csv) restored neither in those rows. the old delay network is gone. only six different release inputs remain. this comparison assumes both clears receive the pulse.
- **wrong level.** compare the physical positive terminal with a separate copy of accepted intent. also check return current and the voltage across the load. [18 of 27](levels.csv) valid-code cases meet the assumed margins. the other nine require refusal. reject all nine invalid-code cases, even though the hardware selector aliases the middle setting.
- **short.** an added inductor limits how fast the bank can supply current. a diode gives the inductor a local discharge path. the [216 ideal cases](bank.csv) peak at 7.5942 A. the conditional bound is 7.7391 A with a 2.5 µs cutoff allowance after full comparator overdrive. a 3 µs allowance fails the 8 A screen. these are not safe current ratings or measured cutoff times.
- **shared failures.** separate the two timer functions across existing packages. split the timer votes, startup masks and probe gates. the [same 66 cases](packages.csv) now leave both main commands on in 6 cases instead of 18. this change adds no placement. a test case is not a failure probability.

## what still fails

1. `Umatch` can miss the wrong level or missing current if its outputs cannot pull low. `Uvalid` can miss missing current. these three cases apply to both modes. all six leave `11` immediately after the demand. the independent timeout still limits the attempt. that is not proof of an acceptable pulse.
2. the controller can reproduce the entire authorization sequence. it can also write memory outside the busy interval. a stalled controller and a controller that issues a new sequence are different failures. the memory gate protects the busy interval only.
3. the peak calculation excludes a short across the new inductor, a bypass of the return shunt and discharge from capacitance at the socket. six unpowered bank cases never reach the modeled overdrive. the voltage check must also interrupt current. component pulse limits, current through a real fault and the earliest restart remain unverified.
4. the [12-function register](coverage.csv) identifies the other checks. these include the keyed harness, actual temperature tracking, plug travel, reset, sensor pin 1 and factory process. there is no independent circuit approval.

## count and cost

| comparison | positions | semiconductors | non-passives | per board at five |
|---|---:|---:|---:|---:|
| original nine with reference support | 29 | 5 | 9 | $6.7606 |
| plus reset, inlet, pack and charge | 65 | 16 | 22 | $14.4667 |
| plus controls and selection | 79 | 17 | 26 | $16.6014 |
| [r03](../r03/DESIGN_SPEC.md) rejected | 143 | 35 | 44 | $46.7965 |
| [r04](../r04/DESIGN_SPEC.md) rejected | 138 | 37 | 46 | $45.0628 |
| r05 rejected | 195 | 56 | 65 | $35.0281 |
| [target](../acceptance-01/README.md) | 50 | 10 | 15 | $8 |
| review above | 65 | 15 | 20 | $12 |

r05 has 130 passives. its non-passives alone cost $30.1306, against $5 target and $8 review. compared with r04, it adds 110 references, removes 53 and changes five retained codes. the net change is **+57 positions and −$10.0347 per board**. the lower cost does not justify the count. no design change earns a qualified reduction.

### why not just replace the guard?

use the other 29-position starting set in [r04](../r04/allowance.csv), not the 29 positions of the original core. the former already includes the mechanical, thermal and inlet interfaces. it leaves 36 placements, five non-passives and $3.1238 of non-passive cost before review.

- add the original regulated output, selector, charger and logic supply. the subtotal is 53 positions, 19 non-passives and $9.3599 for non-passives. that already exceeds the non-passive cost threshold.
- add only twelve named packages from the [comparison](review5.py). the count reaches 65 without any support for them. twelve named support parts raise the count to 77. even this cut omits required functions.
- give every sensor interface, comparator for level agreement, timer, additional logic and bypass in groups 06 and 08–10 zero cost and size. groups 01–05 and 07 still need 108 positions. this is a bound on this partition, not a universal minimum.
- the [priced integrated converter](alternatives.md) replaces twelve positions with seven. that leaves 190 before the control interface changes. the catalog also has application-specific chips. the checked versions cannot replace the required controls and independent stops.

## local handoff

[engineering evidence](engineering.md) · [one conditional inventory](inventory.csv) · [controller](pins.csv) · [component responsibilities](ports.csv) · [tests and ownership](coverage.csv) · [code and function changes](changes.csv) · [cost scenarios](totals.csv) · [pooled prices](prices.csv) · [source index](evidence/sources.csv) · [results](results.json)

all 84 trial codes have both saved stock counts sufficient for the four pricing cases. the trial uses the original observations from december 18, 2026, 15:31–19:02 PT. [supplement](evidence/added.jsonl) also includes rejected alternatives. standard assembly is necessary. `C49230424` still conflicts with the reflow assumption. consumption is $175.1405 for five. minimum and loss scenarios give $185.3235–188.7903. these are not quotes. exclude the board, loading, inspection, assembly, shipping, pack, socket, seals and external harness. unresolved changes have unknown cost.

one owner made the circuit decisions. the earlier independent count review covered r03 and r04, not r05. the root readme is a frozen input to r02. [r01](../../../schematic/stage-2a/r01/README.md) remains the only drawing in this sequence. this study makes no change to it.

from `bom/stage-2a/r05`, replay without network access:

```sh
sha256sum --quiet --strict -c SHA256SUMS &&
sha256sum --quiet --strict -c inputs.sha256 &&
(cd ../r02 && sha256sum --quiet --strict -c SHA256SUMS && sha256sum --quiet --strict -c inputs.sha256) &&
(cd ../r03 && sha256sum --quiet --strict -c SHA256SUMS && sha256sum --quiet --strict -c inputs.sha256) &&
(cd ../r04 && sha256sum --quiet --strict -c SHA256SUMS && sha256sum --quiet --strict -c inputs.sha256) &&
python3 -B -m unittest -q && python3 -B review5.py
```
