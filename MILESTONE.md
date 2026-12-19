# gameyboy-cart · stage 2a · schematic 05b / last board 03c

**hold. the hardware milestone is not complete.** a false idle signal can restart the simulated load after timeout, before the voltage detector responds. no layout transfer, ordering, assembly or power. keep the battery and heater disconnected. this page supersedes the pinned root `README.md`.

[05b schematic](schematic/stage-2a/rearm-05/Minimum.pdf) · [editable project](schematic/stage-2a/rearm-05/Minimum.kicad_pro) · [review](schematic/stage-2a/rearm-05/review.md) · [parts](schematic/stage-2a/rearm-05/parts.csv) · [workbook](schematic/stage-2a/rearm-05/non-passive-bom.xlsx) · [release failures](schematic/stage-2a/rearm-05/outcomes.json)

## what changed

`U3.17` clocks two grants. pressure samples the raw request instead of its inversion. `U11` remembers the first timer window until joint rest. the [first 05 trial](schematic/stage-2a/rearm-05/review.md#independent-review-and-decision) still accepted a retry without fresh pressure. 05b replaces it in the `rearm-05` directory. the [04 control](schematic/stage-2a/rearm-04/README.md) remains intact.

| low preset, inert model | [04](schematic/stage-2a/rearm-04/load.csv) | [05b](schematic/stage-2a/rearm-05/load.csv) |
|---|---:|---:|
| request before pressure, return from false idle | 2.0734 V | 23 µV |
| accepted draw, false idle, pressure cycle, repair | 2.0734 V | 23 µV |
| frozen running latch, return from 3 ms pressure gap | 2.0734 V | 8 µV |
| return from 1 ms regulator power loss | 2.0734 V | 2.0734 V |
| return from a break beyond the voltage pickup | 2.0734 V | 2.0734 V |
| fresh draw after rest | 2.0734 V | 2.0734 V |

the second row hides a fault. **onset** of false idle can start a second timer window while the first is active. acting just after expiry, the same fault raises the simulated load from 12 µV to 2.0734 V. suppressing the first start and releasing it late is a separate failure. the [review](schematic/stage-2a/rearm-05/review.md#three-failures-that-a-single-onoff-reading-misses) distinguishes those from a return within one window.

## where the plan stands

| phase | delivered | remaining decision |
|---|---|---|
| 1 · load | [reference](references/cartridge/cartridge.md) and 1.4 Ω inert model | no real cartridge operating limits |
| 2 · regulation | [low, middle, high](schematic/stage-2a/rearm-05/host.csv) at 2.0734, 2.4779, 2.8823 V in simulation | a wrong selector code still changes power without independent refusal |
| 3 · draw | pressure, raw request, timeout, withdrawal and fresh draw [tests](schematic/stage-2a/rearm-05/test_stop.py) | false pressure still looks real |
| 4 · charging | [82 raw states](schematic/stage-2a/rearm-05/charge.csv) and [182 separate policy observations](schematic/stage-2a/rearm-05/guard.csv) | raw grant can restart charge. no verified persistent storage, bias transfer or startup current bound |
| 5 · protection | [328 fault inputs](schematic/stage-2a/rearm-05/vectors.csv), [filter comparison](schematic/stage-2a/rearm-05/timing.json), [charge bounds](schematic/stage-2a/rearm-05/preflight.json) | all five requirements open. no cover switch. a silent plug remains undetectable |
| 6 · controls | [locked validation host](schematic/stage-2a/rearm-05/integration.py) and [keyboard simulator](study/stage-2a/features/README.md) | charging denied. game link and preheat remain virtual. no firmware |
| 7 · schematic | [391 terminals](schematic/stage-2a/rearm-05/terminals.csv), 91 groups, zero electrical rule findings | `U13/U14` lands, sensor test pin, reset options and harness polarity not frozen |
| 8 · mechanics | [dry interfaces](study/stage-2a/mechanics/interfaces.svg) and [03c access](study/stage-2a/mechanics/route.md) | no fit, seal, contact or pressure qualification for 05b |
| 9 · freeze | [87 placements and 36 priced codes](schematic/stage-2a/rearm-05/pricing.csv), [12 roles](schematic/stage-2a/rearm-05/coverage.csv), [nine site comparisons](schematic/stage-2a/rearm-05/sites.csv) | refused. archived five-board model gives $13.76482 each, not a quote. 22 placements over review threshold |
| 10 · routing | [last board: 03c](layout/stage-2a/route-03/README.md) | no new layout. that board predates these grant circuits |
| 11 · prototype preparation | [13 observation cases](schematic/stage-2a/rearm-05/fixture.csv), [empty log](schematic/stage-2a/rearm-05/blank-log.csv) | no verified fixture or manufacturing package |
| 12 · validation | [disconnected replay](schematic/stage-2a/rearm-05/verify.sh) and two independent load reviews | no powered validation or release. physical tests need separate approval |

## next decisions

1. replace the retriggerable deadline as the sole independent time limit. a failed history signal must not extend the deadline. reject a first pulse that arrives after the allowed start interval. neither limit has a qualified duration yet.
2. distinguish a live lead from real contact and downstream current. measure the first pulse, stop time, stored energy and any return on both sides of the switch. the faster filter comparison can reject an ordinary delayed start. it cannot see a break past the pickup.
3. change the sensor handoff or use an independent measurement. the [resistor screen](schematic/stage-2a/rearm-05/preflight.json) found no single value for both startup and sustained overlap. verify both charge stops, actual battery current and persistent inhibition. the [offline retry guard](schematic/stage-2a/rearm-05/guard.py) is not protection on this board.
4. obtain the exact pressure sensor pin and process evidence, pack cavity assignments and a dry interface check. preserve the no-cover decision. a passive silent plug needs a separate physical observation or the older vacancy test remains open.

## replay from the project root

```sh
bash schematic/stage-2a/rearm-05/verify.sh
bash schematic/stage-2a/rearm-04/verify.sh
bash schematic/stage-2a/rearm-03/verify.sh
bash schematic/stage-2a/rearm-02/verify.sh
bash schematic/stage-2a/rearm-01/verify.sh
bash study/stage-2a/verify.sh
```

the six runs passed 69, 56, 44, 24, 21 and 110 tests respectively. all 324 tests passing means the results reproduce, including failures. all six wrappers require a release refusal. `python3 -B schematic/stage-2a/rearm-05/integration.py --require-release` must exit 2. see [tooling and cost scope](schematic/stage-2a/rearm-05/README.md).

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
