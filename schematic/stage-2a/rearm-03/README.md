# rearm-03 stops a sustained loss but misses brief interruptions

**hold. do not order, build or power this design.** keep the battery and heater disconnected. this revision has no layout. the [03c board](../../../layout/stage-2a/route-03/README.md) does not implement these changes.

[schematic](Minimum.pdf) · [editable project](Minimum.kicad_pro) · [numbered pins](terminals.csv) · [review and limits](review.md) · [workbook](non-passive-bom.xlsx) · [five release failures](outcomes.json)

## what the model demonstrates

- [port stop](review.md#one-output-can-defeat-both-clamps): each live port signal stops the load with `Q2` open. none stops it if `U8.8` instead fails low during a draw with enable high. without a cable, the same fault can retrigger the timer on pressure release.
- [output](load.csv): a sustained loss of regulator power cancels the switch. a fresh draw still works. a 1 ms collapse or an open contact beyond the sensing point can resume the same draw.
- [charging](charge.csv): the controller can start from simulated usb power with the charger feed off and a depleted battery. the separate switch can stop charge with the normal enable shorted. an open temperature lead can still look valid during startup. a new clock edge can retry a failed grant.
- [host](host.csv): the locked validation profile accepts all three presets after unlock. it refuses preheat. it does not grant charging while the temperature decision remains open. a separate test exercises charge admission and interruption. only the fixture model knows the load voltage.

## why the parts list cannot freeze

[87 proposed placements](parts.csv) include 66 passives and 21 non-passives. 17 are semiconductor packages excluding the indicator. the nine bare contacts are separate. the [previous schematic](../rearm-02/README.md) has 68 placements. the 19 additions include 15 support parts.

- `U12` supplies the second clamp path, lead comparison and temperature window. it cannot detect an open contact beyond the voltage pickup.
- `U13` supplies logic before charge authorization. `U14` interrupts the charger input independently of `CE`. neither package has a footprint assignment. `U14` needs standard assembly in the archived catalog.
- `U15` records the charge grant and the timer start. these two functions share a package. a successful logic test does not establish a timing guarantee.

[archived prices](pricing.csv) cover 35 part codes. 25 extended codes account for 40 placements. the [five-board calculation](register.py) gives $12.01060 per board for consumed parts, including $10.9482 for non-passives. pooling minimums and losses gives $13.56628, up $1.71538 from 02. adding losses after minimums gives $13.77466 instead. eight lines have a patch minimum above the fitted quantity. check its application before any quote. the largest non-passive unit costs are the timer, charger and regulator. no live stock check, reservation or factory quote. board, setup, assembly, inspection, freight, tax and [external items](../../../bom/stage-2a/minimum-04/external.csv) are extra.

## disposition against the [eight criteria](../../../bom/stage-2a/acceptance-01/README.md)

1. scope stays open. the [12 functions](coverage.csv) identify missing protection rather than counting it as free.
2. [nine reference sites](sites.csv) map functions, not identities. the [cost by function](budget.csv) and placement counts cross review thresholds. do not copy this part count into a target.
3. the electrical check reconciles order codes and pins, not land patterns, component values under bias or production qualification.
4. the pack, startup, controller reset option, source envelope and allowable energy still need evidence. the trial [harness](../../../bom/stage-2a/minimum-04/harness.csv) does not establish pack polarity.
5. all five protection requirements fail review. see [independent findings](review.md) and [timing screens](timing.json).
6. the [11 planned observations](fixture.csv) name schematic pins. probe access and isolation remain open. the [measurement log](blank-log.csv) is empty.
7. the sensor test pin, pressure transfer, reflow process and current availability prevent a sourcing decision.
8. accounting covers the proposed sites only. there is no complete product price.

## replay from the project root

```sh
bash schematic/stage-2a/rearm-03/verify.sh
```

use KiCad 10, python, libngspice and cached `uv` packages `openpyxl` and `xlsxwriter`. the wrapper checks hashes and exports a disposable schematic. it runs 44 tests and checks 379 terminals in 88 groups. the second electrical check enables the skipped classes. the workbook check also rejects exchanged summary labels. the wrapper succeeds only when the evidence matches and `integration.py --require-release` refuses release with exit 2.

[project status and earlier replays](../../../MILESTONE.md) · [maker sources](sources.csv) · [prior power controls](../rearm-02/power.csv)
