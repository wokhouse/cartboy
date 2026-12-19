# gameyboy-cart · stage 2a · rearm-03 schematic / route 03c board

**hold. no layout transfer, purchase, assembly or power.** the [new schematic](schematic/stage-2a/rearm-03/Minimum.pdf) can miss a live port stop if `U8.8` fails low during a draw with enable high. a brief interruption can still restart the load. a disconnected temperature sensor can look valid during startup. keep the cell and heater disconnected. this page supersedes the pinned root `README.md`.

[decision and replay](schematic/stage-2a/rearm-03/README.md) · [independent reviews](schematic/stage-2a/rearm-03/review.md) · [editable project](schematic/stage-2a/rearm-03/Minimum.kicad_pro) · [parts](schematic/stage-2a/rearm-03/parts.csv) · [workbook](schematic/stage-2a/rearm-03/non-passive-bom.xlsx) · [release failures](schematic/stage-2a/rearm-03/outcomes.json)

## what changed at the load

the [shared output check](schematic/stage-2a/rearm-03/review.md#one-output-can-defeat-both-clamps) separates two faults. the backup stops the load with `Q2` open. with `U8.8` stuck low instead, each live port signal leaves 2.0734 V across the simulated load while enable stays high. in a separate trial, pressure release retriggers the timer without a second output edge. withdrawing enable still stops the load. the cutoff needs a path that does not depend on `U8.8`.

| simulated event with pressure and enable held | rearm-02 | rearm-03 |
|---|---:|---:|
| live port, `Q2` open | 2.0734 V | 23 µV |
| regulator power restored after sustained loss | 2.0734 V | 23 µV |
| power restored after a 1 ms loss | not compared | 2.0734 V |
| contact restored beyond the pickup | not compared | 2.0734 V |
| release, fresh pressure and enable | 2.0734 V | 2.0734 V |

[02 control](schematic/stage-2a/rearm-02/power.csv) · [03 comparison](schematic/stage-2a/rearm-03/load.csv). these are voltages across an inert load at the low preset. a new timer mask works only if the first start reaches memory. it does not establish a maximum duration.

the [charge study](schematic/stage-2a/rearm-03/charge.csv) starts logic with a depleted simulated pack before applying input power to the charger. opening the feed stops steady charge even with the enable shorted. closing it under the same fault allows current before the normal charge command. the [startup study](schematic/stage-2a/rearm-03/timing.json) shows why a single temperature check cannot authorize this transition.

## where the plan stands

| phase | evidence | remaining decision |
|---|---|---|
| 1–4 · minimum functions | [reference and regulated presets](bom/stage-2a/minimum-01/DESIGN_SPEC.md), [automatic draw](schematic/stage-2a/rearm-03/host.csv), [separate charge model](schematic/stage-2a/rearm-03/charge.csv) | no operating limits for a real cartridge or battery |
| 5 · protection | [port, output and charge interruption](schematic/stage-2a/rearm-03/review.md) | all five release requirements remain open |
| 6 · controls | [locked validation profile](schematic/stage-2a/rearm-03/integration.py) and [keyboard simulator](study/stage-2a/features/README.md) | host blocks charge pending qualification. preheat and game link remain virtual. no firmware |
| 7 · schematic | [379 terminals](schematic/stage-2a/rearm-03/terminals.csv) in 88 groups, no electrical rule findings | `U13/U14` footprints withheld. sensor test pin, reset options, harness polarity and service access remain open |
| 8 · mechanics | [dry interface drawing](study/stage-2a/mechanics/interfaces.svg) and [03c access study](study/stage-2a/mechanics/route.md) | the old board cannot establish fit for 03. no installed pressure, contact or seal proof |
| 9 · freeze | [87 trial placements, 35 codes](schematic/stage-2a/rearm-03/pricing.csv), [12 functions](schematic/stage-2a/rearm-03/coverage.csv), [nine comparison sites](schematic/stage-2a/rearm-03/sites.csv) | refused. prices use archived tiers. no live availability or assembly approval |
| 10 · routing | [last board: route 03c](layout/stage-2a/route-03/README.md) | no new route. the board predates all three rearm studies |
| 11 · prototype preparation | [11 observation cases](schematic/stage-2a/rearm-03/fixture.csv) and [empty measurement log](schematic/stage-2a/rearm-03/blank-log.csv) | no manufacturing package. no verified physical fixture |
| 12 · validation | [disconnected regression](schematic/stage-2a/rearm-03/verify.sh) and independent electrical review | no powered validation or release. physical work needs separate approval |

## what would change the decision

1. require a temperature check that cannot mistake a broken wire or changing bias for a healthy pack. reject another charge clock after a failed attempt. bound actual cell current from first power through denial.
2. require proof of contact and actual current beyond the voltage pickup. establish a permissible interruption time and energy before choosing a filter or timer. keep the unpowered-plug case separate from the live port test. no cover switch.
3. resolve the sensor test pin and assembly process, actual pack wiring and dry pressure transfer. do not advance the footprint or layout on simulation alone.

## replay from the project root

```sh
bash schematic/stage-2a/rearm-03/verify.sh
bash schematic/stage-2a/rearm-02/verify.sh
bash schematic/stage-2a/rearm-01/verify.sh
bash study/stage-2a/verify.sh
```

the four checks run 44, 24, 21 and 110 tests respectively. they pass only if the evidence reproduces, including the expected refusals. the 03 release command is `python3 -B schematic/stage-2a/rearm-03/integration.py --require-release`. it must return 2. [02](schematic/stage-2a/rearm-02/README.md) and [01](schematic/stage-2a/rearm-01/README.md) remain separate controls.

the commands and figures below refer to **03c**.

## last routed board · 03c

[open the KiCad project](layout/stage-2a/route-03/Minimum.kicad_pro) · [schematic PDF](layout/stage-2a/route-03/Minimum.pdf) · [part index](layout/stage-2a/route-03/parts.png) · [electrical design](bom/stage-2a/minimum-04/DESIGN_SPEC.md) · [review and decision](study/stage-2a/validation/review.md)

[![labeled front view of the standalone review board](layout/stage-2a/route-03/map.png)](layout/stage-2a/route-03/map.png)

## original 03c finding · superseded for the schematic above

**remove the ability to restart within the original timer window.** when enable falls, the model drops from 2.0734 V to zero. it returns to 2.0734 V if enable rises again before timer expiry. pressure never released. require a latched stop and fresh idle authorization, not just a lower command. separately, a simulated short on the charger enable still allows about 441 mA of charge when disabled. the [five hold cases](study/stage-2a/validation/README.md) need circuit or interface changes, not more routing alone.

the independent reviewer found a shared copper fault that could blind both bus-voltage observers. the revised route splits the branches. the new downstream switch interrupts a frozen enable in the settled model when either configuration pin or bus voltage is present. a silent plug is still indistinguishable from an empty port. there is no cover switch. the board uses a JST AUH header. the pack harness remains unverified.

## inspect or replay locally

```sh
bash study/stage-2a/verify.sh
python3 -B study/stage-2a/features/screen.py --virtual
```

the first command checks hashes, circuit and host tests, archived pricing, the workbook and mechanical projections. it also checks exported pins, design rules and drilled copper before and after plane refill. it runs 110 unit tests across four suites. **success means the evidence reproduced, including known failures.** `python3 -B study/stage-2a/validation/outcomes.py --require-release` must return 2 for this held revision. the second command is a local keyboard simulator, not a connection to hardware.

tested on KiCad 10.0.6 with `/usr/bin/python3` and `pcbnew`, libngspice and offline `uv` caches for `shapely==2.2.0`, `openpyxl` and `xlsxwriter`. see [all placements](bom/stage-2a/minimum-04/parts.csv), [workbook](bom/stage-2a/minimum-04/non-passive-bom.xlsx) and [pooled cost model](study/stage-2a/assessment/README.md). archived five-board pricing is $11.55628 per board including modeled loss and minimums. board, assembly, setup and the external hardware are not priced.
