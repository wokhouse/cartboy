# CARTBOY · 2c · Pocket integration

## 2c.40 · copper cleanup and UPDI ground · review only

[KiCad](layout/stage-2c/pocket-40/Pocket.kicad_pro) · [Copper comparison](layout/stage-2c/check-40/copper.png) · [Both faces](layout/stage-2c/check-40/proof.png) · [Part locator](layout/stage-2c/check-40/locator.svg) · [Measurements and holds](layout/stage-2c/check-40/README.md)

Use 40R for the current layout, 39R for the control and .36 for the unchanged circuit and inherited gates. The plotted same-net track screen is clear. C113 moved to the front opposite U106. The G opening near TP108 is a paste-free contact, not a numbered pad. Check under-panel clearance, fixture access, the revised stencil and factory exceptions before committing. Run `bash layout/stage-2c/check-40/verify.sh` from the project root. No upload, order, build or power release.

## 2c.14 · concentric mounting corners and assembly review · order on hold

[KiCad](layout/stage-2c/pocket-14/Pocket.kicad_pro) · [both faces](layout/stage-2c/check-14/review.png) · [five-page assembly guide](layout/stage-2c/check-14/assembly.pdf) · [case dimensions and gauge](layout/stage-2c/check-14/enclosure.pdf) · [populated STEP](layout/stage-2c/pocket-14/Pocket-2c14-review.step) · [review and open decisions](layout/stage-2c/check-14/README.md).

34.50 × 56.50 mm, R2.75 at all four Ø3.40 holes. Same 29 × 51 mm pattern and component positions. [2c.13](layout/stage-2c/check-13/README.md) corrects the two USB resistor order codes and L102 model axis, and adds control, service and orientation markings. Use the new parts list only. Review the SW1 anchors, core regulator, U3 lands and remaining supplier, flex and power holds before freeze. Run `bash layout/stage-2c/check-14/verify.sh`. No order or power release.

## 2c.12 · M3 mounts and centerline pressure port · enclosure review

[KiCad project](layout/stage-2c/pocket-12/Pocket.kicad_pro) · [both faces](layout/stage-2c/check-12/review.png) · [dimensioned drawings + 1:1 gauge](layout/stage-2c/check-12/enclosure.pdf) · [populated STEP](layout/stage-2c/pocket-12/Pocket-2c12-review.step) · [mount overlay](layout/stage-2c/pocket-12/Pocket-2c12-mounts.step) · [coordinates](layout/stage-2c/check-12/interfaces.csv) · [checks and open questions](layout/stage-2c/check-12/README.md).

Same board outline and controls. Four Ø3.40 clearances on a 29 × 51 mm pattern. Drive M3 × 6 low heads from the front before fitting the display. Use 1.80 mm insulating spacers ahead of the rear insert posts; a flush post interferes at H1. The U104 board bore is (17.25, 53.40), not the rear lid opening. The real ribbon, pressure path, printed fit, assembly and electrical checks remain open. Hold order and power. Replay `bash layout/stage-2c/check-12/verify.sh`.

## 2c.11 · straight ribbon return · order on hold

[KiCad project](layout/stage-2c/pocket-11/Pocket.kicad_pro) · [aligned views](layout/stage-2c/check-11/axis.png) · [flat-panel gauge](layout/stage-2c/check-11/gauge.pdf) · [routing and fit checks](layout/stage-2c/check-11/README.md).

The frame, slot and J2 row now share x 17.25 mm. Use the relaxed tail, not the asymmetric shoulder, to check registration. The actual exit offset and shoulder are not dimensioned. Check the opening and the approach past J4 and J3 before fabrication. Do not pull the ribbon sideways. The HC and electrical holds remain. Replay `bash layout/stage-2c/check-11/verify.sh`.

## 2c.10 · display socket trial · order on hold

[KiCad project](layout/stage-2c/pocket-10/Pocket.kicad_pro) · [rear placement review](layout/stage-2c/check-10/join.png) · [flat-sample gauge](layout/stage-2c/check-10/gauge.pdf) · [fit and routing evidence](layout/stage-2c/check-10/README.md) · [updated questions, unsent](layout/stage-2c/check-10/questions.md).

J2 now uses the Hong Cheng `HC-FPC-0.5-30P-FH20` footprint for the panel's nominal 0.30 mm fingers. The wider shoulder is still undimensioned. Check the untrimmed panel before committing the slot. No other components moved. Use the 2c.10 contact, insertion and stencil checks, not the older FH12 assumptions. Retain the other 2c.08 holds. No assembly or power. Replay `bash layout/stage-2c/check-10/verify.sh`.

## 2c.09 · rounded outer corners

[KiCad project](layout/stage-2c/pocket-09/Pocket.kicad_pro) · [front, back and corner comparison](layout/stage-2c/pocket-09/corners.png) · [profile checks](layout/stage-2c/check-09/README.md). All four corners now have a 1.20 mm radius. Same overall dimensions, ribbon slot, part positions and routing. The 2c.08 order and power holds remain in effect.

## 2c.08 · manufacturing checkpoint · order on hold

Open the [new board](layout/stage-2c/pocket-08/Pocket.kicad_pro) · [front](layout/stage-2c/pocket-08/front.png) · [back](layout/stage-2c/pocket-08/back.png) · [evidence and decision](layout/stage-2c/check-08/README.md) · [unsent questions](layout/stage-2c/check-08/questions.md).

Same 118 fitted parts and 544 terminals. The USB traces now have adjacent ground outside their layer transitions. J2 has corrected paste. Establish the untrimmed ribbon shoulder profile before changing the slot. Factory acceptance, pack fit, charging and suspend remain open. Additional hardware protection is deferred. No order, assembly or powered operation. Replay `bash layout/stage-2c/check-08/verify.sh`.

## 2c.07 · routed review

Open [2c.07](layout/stage-2c/pocket-07/Pocket.kicad_pro) for review. [Front and back](layout/stage-2c/pocket-07/assembled.png) · [outer copper](layout/stage-2c/pocket-07/copper.png) · [inner copper](layout/stage-2c/pocket-07/inner.png) · [compare the passes](layout/stage-2c/route-review/compare.png) · [checks and limits](layout/stage-2c/route-review/README.md)

Both [2c.06](layout/stage-2c/pocket-06/Pocket.kicad_pro) and 2c.07 route all 128 nets with the same parts and placement. The second pass restores the local ground return and removes 782 segments. Both move `J2` south 1.035 mm relative to 2c.05. The original tag stays intact. This is a routing checkpoint, not a build release. Check the real ribbon, USB return and electrical holds before hardware. Keep the battery and heater disconnected.

Run `bash layout/stage-2c/route-review/verify.sh` to reproduce both boards.

## 2c.05 · frozen placement

[Front and back](layout/stage-2c/pocket-05-renders/both.png) · [front](layout/stage-2c/pocket-05-renders/front.png) · [back](layout/stage-2c/pocket-05-renders/back.png) · [KiCad](layout/stage-2c/pocket-05/Pocket.kicad_pro) · [STEP](layout/stage-2c/pocket-05/Pocket-2c05-review.step) · [actual size](layout/stage-2c/pocket-05/scale.pdf)

`pocket-2c.05-frozen` preserves the [placement](layout/stage-2c/pocket-05/README.md) from `d1e6c93` and the three views above. Use it as the baseline for the next revision. Leave this copy intact. Keep the 34.50 × 56.73 mm board, the [matched 4.88 mm bezel](layout/stage-2c/pocket-05/fit.png) and the [controls](layout/stage-2c/pocket-05/access.csv) as the targets.

Use the [2c.05 parts](layout/stage-2c/pocket-05/parts.csv) and [pins](layout/stage-2c/pocket-05/pins.csv). The 118 fitted parts and 17 bare contacts occupy 13 groups. The switch footprints differ from 2c.01. The 544 terminal assignments match. The board has 421 intentional open connections and no routes.

The checkpoint records the trial slot, not permission to cut it. Check [ribbon insertion and contacts](layout/stage-2c/pocket-05/README.md#resolve-the-ribbon-before-routing) and [panel voltage](schematic/stage-2c/pocket-01/review.md#display) first. Slot strength, the pressure seal, [rear fit and service access](layout/stage-2c/pocket-05/README.md#rear-space-and-access) and [electrical limits](schematic/stage-2c/pocket-01/review.md) remain open. No routing, orders, assembly or power. Keep the battery and heater disconnected.

[Face comparison](layout/stage-2c/pocket-05/look.png) · [board comparison](layout/stage-2c/pocket-05/compare.png) · [ribbon](layout/stage-2c/pocket-05/section.png) · [power paths](layout/stage-2c/pocket-05/power.png) · [rear stack](layout/stage-2c/pocket-05/carrier.png)

Replay from the repository root:

```sh
(cd layout/stage-2c/pocket-05-renders && sha256sum --strict -c SHA256SUMS)
bash schematic/stage-2c/pocket-01/verify.sh
MEASURE_STEP=1 bash layout/stage-2c/pocket-05/verify.sh
```

## 2c.04 · uncut comparison

[2c.04 placement review](layout/stage-2c/pocket-04/README.md) · [compare](layout/stage-2c/pocket-04/compare.png) · [cart power](layout/stage-2c/pocket-04/power.png) · [rear section](layout/stage-2c/pocket-04/section.png) · [actual size](layout/stage-2c/pocket-04/scale.pdf) · [KiCad](layout/stage-2c/pocket-04/Pocket.kicad_pro)

Review b before routing. The cart pads sit behind `C102`. The pressure sensor stays at the top. Check the 26.95 mm rear depth to the trial socket and the external leads. Keep the 2c.01 electrical, panel, fold and pack holds. Keep the cell and heater disconnected. Run `MEASURE_STEP=1 bash layout/stage-2c/pocket-04/verify.sh`.

## 2c.03 · compact comparison

[2c.03 compact placement](layout/stage-2c/pocket-03/README.md) · [actual size](layout/stage-2c/pocket-03/scale.pdf) · [controls](layout/stage-2c/pocket-03/fit.png) · [both faces](layout/stage-2c/pocket-03/boards.png) · [KiCad](layout/stage-2c/pocket-03/Pocket.kicad_pro) · [STEP](layout/stage-2c/pocket-03/Pocket-2c03-review.step)

Use 2c.03 for the 34.50 × 56.73 mm trial. Select and start sit on the left. Two rear case pinholes give access to boot and reset. Check the panel fingers, fold, pack and rear clearances before routing. Keep the cell and heater disconnected. Run `MEASURE_STEP=1 bash layout/stage-2c/pocket-03/verify.sh`.

## 2c.02 · unrestricted comparison

[2c.02 placement review](layout/stage-2c/pocket-02/README.md) · [Groups](layout/stage-2c/pocket-02/placement.png) · [Front and rear](layout/stage-2c/pocket-02/fit.png) · [Find a part](layout/stage-2c/pocket-02/locator.svg) · [KiCad](layout/stage-2c/pocket-02/Pocket.kicad_pro) · [Board](layout/stage-2c/pocket-02/Pocket.kicad_pcb) · [Dimensions](layout/stage-2c/pocket-02/dimensions.csv)

Use 2c.02 to move the 13 groups. The 94 × 132 mm work area does not set the case size. Choose the key spacing, panel position and cartridge location before routing. Keep the cell and heater disconnected. No build or power approval. Run `bash layout/stage-2c/pocket-02/verify.sh` from the repository root.

## 2c.01 · electrical review

[2c.01 handoff](schematic/stage-2c/pocket-01/README.md) · [Drawing](schematic/stage-2c/pocket-01/Pocket.pdf) · [KiCad](schematic/stage-2c/pocket-01/Pocket.kicad_pro) · [Power and data](schematic/stage-2c/pocket-01/map.html) · [Parts](schematic/stage-2c/pocket-01/parts.csv) · [Electrical limits](schematic/stage-2c/pocket-01/review.md)

Use 2c.01 for the combined schematic. Start with the panel voltage on sheet 3 and the charge path on sheet 7. The shared display supply needs a decision before layout. The host tests do not exercise a device. Keep the cell and heater disconnected. No order or power approval.

Run `bash schematic/stage-2c/pocket-01/verify.sh` from the repository root. Both standalone projects remain separate.

## 2b · Pocket standalone

[Pocket 2b.02](layout/stage-2b/pocket-02/README.md) · [KiCad project](layout/stage-2b/pocket-02/Pocket.kicad_pro) · [PCB](layout/stage-2b/pocket-02/Pocket.kicad_pcb) · [Screen options](layout/stage-2b/pocket-02/options.png) · [Preview](layout/stage-2b/pocket-02/preview.png) · [Front](layout/stage-2b/pocket-02/face.png) · [Back](layout/stage-2b/pocket-02/back.png) · [Schematic](layout/stage-2b/pocket-02/Pocket.pdf) · [Parts](layout/stage-2b/pocket-02/parts.csv) · [Ribbon](layout/stage-2b/pocket-02/display.csv)

Pocket 2b.02 is a standalone 96 × 136 mm game board. It has a self-powered USB-C data interface, boot and reset keys, a microSD socket and a direct ribbon for a trial 1.54-inch panel. Transfer firmware and peer updates are separate work. Keep the serial pads open. No build or power release. Run `bash layout/stage-2b/pocket-02/verify.sh` from the project root.

[2b.01 carrier version](layout/stage-2b/pocket-01/README.md) · [Original schematic](schematic/stage-2b/pocket-01/README.md)

## 2a · vape 14

[36-part board](layout/stage-2a/vape-14/README.md) · [KiCad project](layout/stage-2a/vape-14/Minimum.kicad_pro) · [pcb](layout/stage-2a/vape-14/Minimum.kicad_pcb) · [schematic](layout/stage-2a/vape-14/Minimum.pdf) · [front](layout/stage-2a/vape-14/face.png) · [parts](bom/stage-2a/vape-14/parts.csv) · [limits](bom/stage-2a/vape-14/DESIGN_SPEC.md) · [host controller](firmware/stage-2a/vape-14/controller.c)

Use vape 14 for the standalone functional pcb. It routes automatic draw, three levels, the preheat control path, button, indicator and USB-C charging on 36 × 44 mm. The host tests do not qualify a physical board. No independent timeout, order or power approval. Keep the cell and heater disconnected. Run `bash layout/stage-2a/vape-14/verify.sh` from the project root.

## Previous comparison · feature 13

[Feature 13](layout/stage-2a/feature-13/README.md) · [Project](layout/stage-2a/feature-13/Minimum.kicad_pro) · [PDF](layout/stage-2a/feature-13/Minimum.pdf) · [Board](layout/stage-2a/feature-13/Minimum.kicad_pcb) · [Front](layout/stage-2a/feature-13/face.png) · [Parts](bom/stage-2a/feature-13/parts.csv) · [Limits](bom/stage-2a/feature-13/DESIGN_SPEC.md) · [Host policy](firmware/stage-2a/feature-13/controller.c)

The standalone review board routes 85 nets with 80 parts. The 36-site subtotal omits startup, measurement isolation, preheat and protection. A shared latch fault can defeat both stop commands. No order or power approval. Keep the cell and heater disconnected. Run `bash layout/stage-2a/feature-13/verify.sh` from the project root.

## Previous comparison · core 12

Use [core 12](layout/stage-2a/core-12/README.md) for the standalone functional review. [KiCad](layout/stage-2a/core-12/Minimum.kicad_pro) · [schematic](layout/stage-2a/core-12/Minimum.pdf) · [board](layout/stage-2a/core-12/Minimum.kicad_pcb) · [front](layout/stage-2a/core-12/face.png) · [placement](layout/stage-2a/core-12/floorplan.png) · [copper](layout/stage-2a/core-12/layers.png) · [parts](bom/stage-2a/core-12/parts.csv) · [electrical limits](bom/stage-2a/core-12/DESIGN_SPEC.md) · [unsent questions](layout/stage-2a/core-12/factory-questions.md).

- The board routes all 67 nets on the 50 × 44 mm outline. It has 62 front parts, including 14 semiconductor packages. No game controller or preheat. Reserve `TP06/07` for the future link.
- A second clock can restart a held draw. An open `R14` defeats the input checks. A short on `CE_N` bypasses the temperature stop. Keep the cell and heater disconnected. No order or power approval.
- Run `bash layout/stage-2a/core-12/verify.sh` from the repository root. The earlier protection study remains a separate comparison. Do not mix the two pin maps.

## Previous comparison · layout 11c / schematic 11b

Use [11c](layout/stage-2a/lean-11/README.md) for this board. [KiCad](layout/stage-2a/lean-11/Minimum.kicad_pro) · [board](layout/stage-2a/lean-11/Minimum.kicad_pcb) · [schematic](layout/stage-2a/lean-11/Minimum.pdf) · [front](layout/stage-2a/lean-11/face.png) · [copper](layout/stage-2a/lean-11/layers.png) · [electrical evidence](bom/stage-2a/lean-11/DESIGN_SPEC.md) · [86 parts](bom/stage-2a/lean-11/parts.csv) · [factory questions](layout/stage-2a/lean-11/factory-questions.md).

- Phase 1: the electrical review snapshot has 449 numbered terminals. Both original cold faults stop charging in the model without a controller sample. Physical validation of interruption time, energy, partial supplies and stability remains open. Do not use firmware for a previous revision.
- Phase 2: all 86 nets route on the 50 × 44 mm board. The drill, copper, placement and price checks pass. Only the USB shell misses the body setback. The site, stencil and factory decisions in the handoff still block release. No order, powered test or supplier contact. Keep the cell and heater disconnected.
- Replay: `bash layout/stage-2a/lean-11/verify.sh`. Use the whole checkout. The flat films are for review only.

## Archive · the entries below and the pinned root README describe earlier revisions

### Lean 10 schematic / 08E routed checkpoint

**[10 · electrical review](bom/stage-2a/lean-10/DESIGN_SPEC.md)** is the current schematic. [KiCad](schematic/stage-2a/lean-10/Minimum.kicad_pro) · [PDF](schematic/stage-2a/lean-10/Minimum.pdf) · [58 parts](bom/stage-2a/lean-10/parts.csv) · [changes](bom/stage-2a/lean-10/delta.csv). It implements the 09 selector, omits `C8` and combines the cable resistors and output capacitors. Keep the reset pull-up and probe, restart interlock, timeout and both power switches. Verify with `bash bom/stage-2a/lean-10/verify.sh`. Hold before routing: resolve unpowered cable inputs, reset immunity, regulator stability, fault energy and independent cold shutdown. No build or power approval.

**[09 · MCU-first comparison](bom/stage-2a/lean-09/DESIGN_SPEC.md)** is a separate electrical study. Review the 61-site `select` option, not the 60-site lost-request regression or the 59-site tracking-supply alternative. The [C policy](bom/stage-2a/lean-09/policy.c) ran on host only. It is not for the 08E pins. Verify with `bash bom/stage-2a/lean-09/verify.sh`. Resolve feedback stability, nuisance refusals and independent cold shutdown before a new route.

Start with [08E](layout/stage-2a/lean-08/README.md) for layout work. Open the [project](layout/stage-2a/lean-08/Minimum.kicad_pro) with its local rules and libraries. [Component side](layout/stage-2a/lean-08/face.png) · [floor plan](layout/stage-2a/lean-08/floorplan.png) · [copper](layout/stage-2a/lean-08/layers.png) · [schematic](layout/stage-2a/lean-08/Minimum.pdf) · [sites](layout/stage-2a/lean-08/locator.csv).

The 50 × 44 mm board has 65 top placements and two inner ground planes. It targets Economic assembly. The circuit uses `TPS22917DBVR` at `U14`, not the original ball package. The [lean 08 model](bom/stage-2a/lean-08/DESIGN_SPEC.md) remains a separate control. Do not transfer its switch or safety results to this route.

Run `bash layout/stage-2a/lean-08/verify.sh`. No build or power approval. The next electrical decision is independent cold shutdown after charging starts. Keep the battery and heater disconnected. This page supersedes the pinned root README.

## lean 08 model · pre-layout reference

[Lean 08](bom/stage-2a/lean-08/DESIGN_SPEC.md) is the pre-layout proposal. The standalone proposal uses 65 placements, down from 109. Target 50. Above 65, revisit the architecture before adding more. [Parts](bom/stage-2a/lean-08/parts.csv) · [budget](bom/stage-2a/lean-08/budget.csv) · [behavior](bom/stage-2a/lean-08/ux.csv) · [risks](bom/stage-2a/lean-08/risks.csv) · [replay](bom/stage-2a/lean-08/evidence.md).

The [standalone model](bom/stage-2a/lean-08/ux.csv) accepts three levels, stops on port activity and requires a new unlock. It refuses an unavailable high setting without changing the accepted level. The controller cancels socket permission before it withdraws the regulator request. This prevents the [restart after a lost feedback pulse](bom/stage-2a/lean-08/evidence.md#review-findings) without another component.

**Unresolved in the model:** can the existing feed switch also stop cold charging without controller action? Both hot stops work in the nominal model. At 5 °C, the controller refuses to start charging. Once charging starts at room temperature, either a grounded enable or an open cold detector can defeat the cold stop. Test a separate cold decision against the same startup and recovery cases before adding a part. Run `bash bom/stage-2a/lean-08/verify.sh`. This command tests only the original proposal.

## 07 schematic record · historical for design decisions

**Freeze refused.** One open output at `U12.13` defeats both external charge stops. In the 3.6 V model, a hot demand still leaves 440.99 mA flowing into the cell. This page supersedes the pinned root `README.md`. Keep the battery and heater disconnected. No layout transfer, ordering, assembly or powered tests.

[07 drawing](schematic/stage-2a/rearm-07/Minimum.pdf) · [editable project](schematic/stage-2a/rearm-07/Minimum.kicad_pro) · [review](schematic/stage-2a/rearm-07/review.md) · [parts](schematic/stage-2a/rearm-07/parts.csv) · [workbook](schematic/stage-2a/rearm-07/non-passive-bom.xlsx) · [five open outcomes](schematic/stage-2a/rearm-07/outcomes.json)

## What changed

[06](schematic/stage-2a/rearm-06/README.md) replaced the retriggerable timer, limited the first start, added a separate pressure deadline and sensed downstream current. The [six old failures](schematic/stage-2a/rearm-06/contract.md) no longer occur under the tested order and successful pulse capture. [07](schematic/stage-2a/rearm-07/README.md) changed only the charge path. The validation host and load samples match 06 byte for byte. All values below come from **simulation**, not bench measurements.

| low preset, 1.4 Ω inert load | [05b](schematic/stage-2a/rearm-05/load.csv) | [07](schematic/stage-2a/rearm-07/load.csv) |
|---|---:|---:|
| false rest during active draw, main starts | 2 | 1 |
| false rest just after expiry, before lead detection | 2.0734 V | 12 µV |
| first grant restored at 1 ms, short pulse already closed in 07 | 2.0734 V | 18.8 µV |
| contact restored after an established draw | 2.0734 V | 23 µV |
| authorized fresh draw | 2.0734 V | 2.0311 V |

These are conditional improvements. [Startup contact return](schematic/stage-2a/rearm-06/review.md#limits-of-the-result) can still restore 2.0311 V. A missing reset pulse can allow a second command in one timer window. Neither timer has a qualified duration. `P2` is now the sensed return, **not ground**.

With the feed switch welded, [07 drops charge on hot demand](schematic/stage-2a/rearm-07/charge.csv) even if the controller holds enable. With enable shorted, a grant clock alone cannot restart after a trip. The [independent review](schematic/stage-2a/rearm-07/review.md#review-boundary) still rejects the shared temperature signal and loss of grant history. A sensor opening on admission can [look healthy for 3.757 ms](schematic/stage-2a/rearm-07/entry.csv) in one model. This does not bound actual current or charger startup time.

## Remaining plan

| phase | evidence delivered | decision or blocker |
|---|---|---|
| 1 · load | [reference](references/cartridge/cartridge.md) and inert electrical models | no qualified cartridge limits |
| 2 · regulation | [low, middle, high](schematic/stage-2a/rearm-07/host.csv) at 2.0311, 2.4273 and 2.8235 V | wrong selector can change power without independent refusal |
| 3 · draw | [raw clocks, late start, stops](schematic/stage-2a/rearm-07/test_stop.py) | false pressure and early contact return remain possible |
| 4 · charging | [240 charge observations](schematic/stage-2a/rearm-07/charge.csv), [30 entry samples](schematic/stage-2a/rearm-07/entry.csv), [182 caller observations](schematic/stage-2a/rearm-07/guard.csv) | shared hot detector, command cycling, initial current and bias timing not resolved |
| 5 · protection | [704 fault inputs](schematic/stage-2a/rearm-07/vectors.csv), [current, pressure and thermal screens](schematic/stage-2a/rearm-07/timing.json) | five safety outcomes open. no cover switch. silent plug still undetectable |
| 6 · controls | [locked validation host](schematic/stage-2a/rearm-07/integration.py) and [keyboard simulator](study/stage-2a/features/README.md) | no charge authorization. game and preheat virtual only. no target firmware |
| 7 · schematic | [469 terminals](schematic/stage-2a/rearm-07/terminals.csv), 108 groups, zero rule findings | U9/U13/U14/R32 lands, sensor test pin, reset options and harness polarity open |
| 8 · mechanics | [dry interface study](study/stage-2a/mechanics/interfaces.svg) and [03c access](study/stage-2a/mechanics/route.md) | no physical fit, seal, return or pressure qualification for 07 |
| 9 · freeze | [109 placements, 37 archived codes](schematic/stage-2a/rearm-07/pricing.csv), [12 roles](schematic/stage-2a/rearm-07/coverage.csv), [nine photo sites](schematic/stage-2a/rearm-07/sites.csv) | refused. 44 above review threshold. pooled $14.01994 per board at five, not a quote |
| 10 · routing | [last board 03c](layout/stage-2a/route-03/README.md) rechecked separately | no new layout. its return and protection paths are incompatible |
| 11 · prototype preparation | [13 observation cases](schematic/stage-2a/rearm-07/fixture.csv), [empty log](schematic/stage-2a/rearm-07/blank-log.csv) | no approved fixture, purchase or production package |
| 12 · validation | [disconnected replay](schematic/stage-2a/rearm-07/verify.sh) and independent [06](schematic/stage-2a/rearm-06/review.md#independent-review) and [07](schematic/stage-2a/rearm-07/review.md#review-boundary) checks | no physical validation or release |

## Next decision

Stop adding gates behind the same detector. Require a second way to observe unsafe temperature that can independently interrupt charge. A proposed design must first admit healthy charging, then stop with `U12.13` open and the raw request held. Check actual signed current through sensor loss, recovery and reset. A volatile clock latch is not a severe-fault record.

Separately require a defensible startup and fault energy limit, measured contact and pulse timing, source protection, and evidence for the exact sensor and pack. Do not interpret a passed simulation as permission to perform those tests. Keep the old port occupancy requirement unresolved until it has independent evidence or an explicit scope decision.

## Reproduce

```sh
for rev in 07 06 05 04 03 02 01; do
  bash "schematic/stage-2a/rearm-$rev/verify.sh" || exit 1
done
bash study/stage-2a/verify.sh
```

The eight wrappers exercise 101, 88, 69, 56, 44, 24, 21 and 110 tests respectively. The 513 test executions include checks for known design failures. The 07 release check is `python3 -B schematic/stage-2a/rearm-07/integration.py --require-release`. It must exit 2 with the specific hold message. See [tools and scope](schematic/stage-2a/rearm-07/README.md).

The commands and figures below refer to **03c**, not 07.

## earlier routed board · 03c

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