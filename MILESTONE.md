# gameyboy-cart · stage 2a · rearm-04 schematic / route 03c board

**hold. no layout transfer, purchase, assembly or power.** the [schematic](schematic/stage-2a/rearm-04/Minimum.pdf) now stops the simulated load with `U8.8` stuck low. a different fault can still start the load without a new request. keep the battery and heater disconnected. this page supersedes the pinned root `README.md`.

[decision and replay](schematic/stage-2a/rearm-04/README.md) · [independent load review and findings](schematic/stage-2a/rearm-04/review.md) · [editable project](schematic/stage-2a/rearm-04/Minimum.kicad_pro) · [parts](schematic/stage-2a/rearm-04/parts.csv) · [workbook](schematic/stage-2a/rearm-04/non-passive-bom.xlsx) · [release failures](schematic/stage-2a/rearm-04/outcomes.json)

## the circuit can stop but still restart

`U3.17` now requests a draw instead of driving the regulator directly. `U11.13` controls the regulator. pressure and live port detection reach timer reset through `U16`, even if `U8.8` fails low. the two commands share sensors and logic power. the split does not establish independent protection against all faults.

| low preset, simulated inert load | rearm-03 | rearm-04 |
|---|---:|---:|
| live port, `U8.8` low during draw | 2.0734 V | 0 V |
| pressure release, `U8.8` low | 2.0734 V | 0 V |
| timer triggers through that release | 2 | 1 |
| CC2 with a bridge across the switch | 2.0733 V | 1 µV |
| return from 1 ms loss of regulator power | 2.0734 V | 2.0734 V |
| fresh draw after repair and rest | 2.0734 V | 2.0734 V |

[03 control](schematic/stage-2a/rearm-03/load.csv) · [04 trials](schematic/stage-2a/rearm-04/load.csv). zero means zero at the recorded precision. the regulator still supplies 2.1327 V before the switch in the `U8.8` fault case.

- `U11.1` falsely reports idle. when the signal recovers under pressure, the circuit creates a clock edge. the [simulation](schematic/stage-2a/rearm-04/review.md#the-timer-can-restart-after-the-stop) shows both an unintended first start and a restart.
- an independent reviewer found a restart when `U8` holds all four active outputs. pressure returns before the circuit detects the voltage drop. the model restarts after 3 ms but not after 7 ms. neither time is a safety limit.
- the [charge trials](schematic/stage-2a/rearm-04/charge.csv) still show a retry after a thermal trip. a disconnected sensor can look valid at startup. the host keeps the charge feed off.

## where the plan stands

| phase | evidence | remaining decision |
|---|---|---|
| 1–4 · minimum functions | [reference and regulated presets](bom/stage-2a/minimum-01/DESIGN_SPEC.md), [automatic draw](schematic/stage-2a/rearm-04/host.csv), [separate charge model](schematic/stage-2a/rearm-04/charge.csv) | no operating limits for a real cartridge or battery |
| 5 · protection | [port, output and charge interruption](schematic/stage-2a/rearm-04/review.md) | all five release requirements remain open |
| 6 · controls | [locked validation profile](schematic/stage-2a/rearm-04/integration.py) and [keyboard simulator](study/stage-2a/features/README.md) | host blocks charge pending qualification. preheat and game link remain virtual. no firmware |
| 7 · schematic | [395 terminals](schematic/stage-2a/rearm-04/terminals.csv) in 92 groups, no electrical rule findings | `U13/U14` footprints withheld. sensor test pin, reset options, harness polarity and service access remain open |
| 8 · mechanics | [dry interface drawing](study/stage-2a/mechanics/interfaces.svg) and [03c access study](study/stage-2a/mechanics/route.md) | the old board cannot establish fit for 04. no installed pressure, contact or seal proof |
| 9 · freeze | [89 trial placements, 36 codes](schematic/stage-2a/rearm-04/pricing.csv), [12 functions](schematic/stage-2a/rearm-04/coverage.csv), [nine comparison sites](schematic/stage-2a/rearm-04/sites.csv) | refused. prices use archived tiers. no live availability or assembly approval |
| 10 · routing | [last board: route 03c](layout/stage-2a/route-03/README.md) | no new route. the board predates all four rearm studies |
| 11 · prototype preparation | [13 observation cases](schematic/stage-2a/rearm-04/fixture.csv) and [empty measurement log](schematic/stage-2a/rearm-04/blank-log.csv) | no manufacturing package. no verified physical fixture |
| 12 · validation | [disconnected regression](schematic/stage-2a/rearm-04/verify.sh) and independent load review | no powered validation or release. physical work needs separate approval |

## what would change the decision

1. require a fresh raw request after idle and pressure. separate that observation from the gate that generates the clock. reject both [recovery cases](schematic/stage-2a/rearm-04/review.md#why-a-longer-delay-or-a-wire-change-is-insufficient) and retain normal operation.
2. prove actual contact and current beyond the voltage pickup. bound energy, stop time and any retry. a silent plug remains a separate unresolved case. no cover switch.
3. exclude a broken thermistor lead during startup. prevent another charge attempt after a fault. bound battery current through the first pulse and cutoff.
4. resolve the pressure sensor test pin, factory process and actual pack wiring. dry interface checks and powered work require separate approval.

## replay from the project root

```sh
bash schematic/stage-2a/rearm-04/verify.sh
bash schematic/stage-2a/rearm-03/verify.sh
bash schematic/stage-2a/rearm-02/verify.sh
bash schematic/stage-2a/rearm-01/verify.sh
bash study/stage-2a/verify.sh
```

the five runs passed 56, 44, 24, 21 and 110 tests respectively. all five wrappers require a release refusal. `python3 -B schematic/stage-2a/rearm-04/integration.py --require-release` must return 2. this is a test of reproducibility, not a safety pass.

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
