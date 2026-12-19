# gameyboy-cart · stage 2a · rearm-01 schematic / route 03c board

**hold. no build, order or power.** the [new schematic](schematic/stage-2a/rearm-01/Minimum.pdf) blocks the original retry in simulation. the [independent review and replay](schematic/stage-2a/rearm-01/review.md) found two separate faults that can still allow a restart. the [existing board](layout/stage-2a/route-03/Minimum.kicad_pcb) predates the change. there is no new layout. this page supersedes the root `README.md`, which is pinned by older checks.

[rearm-01 decision and open faults](schematic/stage-2a/rearm-01/README.md) · [editable KiCad sheet](schematic/stage-2a/rearm-01/Minimum.kicad_pro) · [67-site inventory](schematic/stage-2a/rearm-01/parts.csv) · [workbook](schematic/stage-2a/rearm-01/non-passive-bom.xlsx) · [matched events](schematic/stage-2a/rearm-01/events.csv)

## early restart · circuit changed, release still refused

| settled inert-load model | existing 03c | rearm-01 |
|---|---:|---:|
| accepted draw | 2.0734 V | 2.0734 V |
| enable drops, pressure held | 0 V | 0 V |
| enable returns before expiry, still held | 2.0734 V | 0 V |
| release, new pressure, fresh enable | 2.0734 V | 2.0734 V |

`U11` and `C22` add two sites and $0.22582 per board in the five-board pooled model. the new sheet has 294 numbered terminals and 75 electrical groups. no existing copper or manufacturing files were modified. the prior routing checks apply only to 03c.

**the limit is what the circuit can see.** if only the regulator input sees the drop, the same model restarts. the [pulse study](schematic/stage-2a/rearm-01/pulses.csv) is not a guaranteed detection limit. [all five requirements](schematic/stage-2a/rearm-01/outcomes.json) stay on hold. next: qualify supply and output loss detection, including partial resets. independent charge interruption, temperature limits and a healthy depleted-pack start must work together before another layout.

```sh
bash schematic/stage-2a/rearm-01/verify.sh
```

the 21 tests include the original failure as a control. [four review tests](schematic/stage-2a/rearm-01/test_review.py) cover the order of port signals, invalid fault selections and two ways to restart. if `U11.10` sticks low, the original window can resume. a false pressure release at `U10.13` can let the next enable edge start a second window. the tests pass when they reproduce these faults and the release check refuses approval.

the commands and figures below refer to **03c**.

## last routed board · 03c

[open the KiCad project](layout/stage-2a/route-03/Minimum.kicad_pro) · [schematic PDF](layout/stage-2a/route-03/Minimum.pdf) · [part index](layout/stage-2a/route-03/parts.png) · [electrical design](bom/stage-2a/minimum-04/DESIGN_SPEC.md) · [review and decision](study/stage-2a/validation/review.md)

[![labeled front view of the standalone review board](layout/stage-2a/route-03/map.png)](layout/stage-2a/route-03/map.png)

## where the plan stands

| phase | delivered | not established |
|---|---|---|
| 1–4 · minimum circuit | [three presets, automatic draw, simulated battery and charger](bom/stage-2a/minimum-04/results.json) | actual cartridge performance or battery qualification |
| 5 · protection | [downstream switch, port veto and 29 fault endpoints](bom/stage-2a/minimum-04/faults.csv) | independent charge interruption, bounded stop time, short protection and persistent shutdown |
| 6 · controls | [keyboard screen, lock, status, checked peer messages and virtual preheat](study/stage-2a/features/README.md) | production firmware or hardware preheat. no game processor on this board |
| 7 · schematic | [native capture and pin assignments](layout/stage-2a/route-03/pins.md) | sensor test-pin disposition, reset option and physical harness polarity |
| 8 · mechanics | [dimensioned interface study](study/stage-2a/mechanics/interfaces.svg) and [access check](study/stage-2a/mechanics/route.md) | installed tolerances, pressure response, seal, socket force and final fit |
| 9 · freeze | [32 order lines assessed](study/stage-2a/assessment/README.md) | freeze refused. unresolved sensor assembly process, harness, stock and manufacturing costs |
| 10 · routing | [46 × 40 mm, four layers, 65 placements and nine bare contacts](layout/stage-2a/route-03/README.md) | operating current, heat rise, fab process and tolerance qualification |
| 11 · prototype preparation | [independent desk review](study/stage-2a/validation/review.md), [fixture matrix](study/stage-2a/validation/fixture.csv) and [blank measurement log](study/stage-2a/validation/blank-log.csv) | manufacturing files withheld. paste and assembly placement are deliberately absent |
| 12 · validation | [disconnected regression results](study/stage-2a/validation/observations.json) | no powered simulator, cell, cartridge or physical fixture testing. separate approval required |

## original 03c finding · superseded for the schematic above

**remove the ability to restart within the original timer window.** after an accepted draw, the model drops from 2.0734 V to zero when enable falls, then returns to 2.0734 V if enable rises again before timer expiry. pressure never released. require a latched stop and fresh idle authorization, not just a lower command. separately, a simulated short on the charger enable still allows about 441 mA of charge when disabled. the [five hold cases](study/stage-2a/validation/README.md) need circuit or interface changes, not more routing alone.

the independent reviewer found a shared copper fault that could blind both bus-voltage observers. the revised route splits the branches. the new downstream switch interrupts a frozen enable in the settled model when either configuration pin or bus voltage is present. a silent plug is still indistinguishable from an empty port. there is no cover switch. the JST AUH header is a board-side selection; no matching protected pack has been verified.

## inspect or replay locally

```sh
bash study/stage-2a/verify.sh
python3 -B study/stage-2a/features/screen.py --virtual
```

the first command checks hashes, the circuit and host tests, archived pricing, the workbook, mechanical projections, exported schematic pins, design rules and drilled copper before and after plane refill. it runs 110 unit tests across four suites. **success means the evidence reproduced, including known failures.** `python3 -B study/stage-2a/validation/outcomes.py --require-release` must return 2 for this held revision. the second command is a local keyboard simulator, not a connection to hardware.

tested on KiCad 10.0.6 with `/usr/bin/python3` and `pcbnew`, libngspice and offline `uv` caches for `shapely==2.2.0`, `openpyxl` and `xlsxwriter`. see [all placements](bom/stage-2a/minimum-04/parts.csv), [workbook](bom/stage-2a/minimum-04/non-passive-bom.xlsx) and [pooled cost model](study/stage-2a/assessment/README.md). archived five-board pricing is $11.55628 per board including modeled loss and minimums. board, assembly, setup and the external hardware are not priced.
