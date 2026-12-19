# gameyboy-cart · stage 2a · route 03c

**decision: hold. do not order, build or power this revision.** the disconnected study reached the release decision, not a validated prototype. no physical testing occurred. this page supersedes the milestone text in `README.md`. that file remains pinned by three historical design checks.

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

## decision that changes the next revision

**remove the ability to restart within the original timer window.** after an accepted draw, the model drops from 2.0734 V to zero when enable falls, then returns to 2.0734 V if enable rises again before timer expiry. pressure never released. require a latched stop and fresh idle authorization, not just a lower command. separately, a simulated short on the charger enable still allows about 441 mA of charge when disabled. the [five hold cases](study/stage-2a/validation/README.md) need circuit or interface changes, not more routing alone.

the independent reviewer found a shared copper fault that could blind both bus-voltage observers. the revised route splits the branches. the new downstream switch interrupts a frozen enable in the settled model when either configuration pin or bus voltage is present. a silent plug is still indistinguishable from an empty port. there is no cover switch. the JST AUH header is a board-side selection; no matching protected pack has been verified.

## inspect or replay locally

```sh
bash study/stage-2a/verify.sh
python3 -B study/stage-2a/features/screen.py --virtual
```

the first command checks hashes, the circuit and host tests, archived pricing, the workbook, mechanical projections, exported schematic pins, design rules and drilled copper before and after plane refill. it runs 110 unit tests across four suites. **success means the evidence reproduced, including known failures.** `python3 -B study/stage-2a/validation/outcomes.py --require-release` must return 2 for this held revision. the second command is a local keyboard simulator, not a connection to hardware.

tested on KiCad 10.0.6 with `/usr/bin/python3` and `pcbnew`, libngspice and offline `uv` caches for `shapely==2.2.0`, `openpyxl` and `xlsxwriter`. see [all placements](bom/stage-2a/minimum-04/parts.csv), [workbook](bom/stage-2a/minimum-04/non-passive-bom.xlsx) and [pooled cost model](study/stage-2a/assessment/README.md). archived five-board pricing is $11.55628 per board including modeled loss and minimums. board, assembly, setup and the external hardware are not priced.
