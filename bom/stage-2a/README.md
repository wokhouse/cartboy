# board 2a · prototype review

Current: [vape 14](vape-14/DESIGN_SPEC.md) · [36 parts](vape-14/parts.csv) · [pins](vape-14/terminals.csv) · [results](vape-14/results.json) · [prices](vape-14/prices.csv) · [routed board](../../layout/stage-2a/vape-14/README.md). Review only. No order or powered tests.

## Previous comparison · feature 13

Reference: [feature 13](feature-13/DESIGN_SPEC.md) · [80 parts](feature-13/parts.csv) · [pins](feature-13/terminals.csv) · [results](feature-13/results.json) · [prices](feature-13/prices.csv) · [routed board](../../layout/stage-2a/feature-13/README.md). Review only. No order or powered tests.

## Previous comparison · core 12

Reference: [core 12](core-12/DESIGN_SPEC.md) · [62 parts](core-12/parts.csv) · [changes from 11b](core-12/delta.csv) · [pins](core-12/terminals.csv) · [results](core-12/results.json) · [prices](core-12/prices.csv) · [routed board](../../layout/stage-2a/core-12/README.md). Run `bash layout/stage-2a/core-12/verify.sh` from the project root. Review only. No order or powered tests.

## Previous comparison · not the core 12 pin map

Reference: [layout 11c](../../layout/stage-2a/lean-11/README.md) and [schematic 11b](lean-11/DESIGN_SPEC.md). [Inventory](lean-11/parts.csv) · [numbered terminals](lean-11/terminals.csv) · [results](lean-11/results.json) · [catalog checks](lean-11/prices.csv). Use `bash layout/stage-2a/lean-11/verify.sh`. Review only. No order or power approval.

## Historical handoffs · do not use for 11c

**[10 · 58-part electrical review](lean-10/DESIGN_SPEC.md)** · [editable schematic](../../schematic/stage-2a/lean-10/Minimum.kicad_sch) · [PDF](../../schematic/stage-2a/lean-10/Minimum.pdf) · [changes](lean-10/delta.csv) · [counts and costs](lean-10/budget.csv). `C8` is absent in this trial. The two cable signals stay separate inside `RN11`. `C2` takes the place of two output capacitors. This is not a layout. Keep 08E as the routed reference. No build or power approval.

[09 · MCU-first comparison](lean-09/DESIGN_SPEC.md) · [61-site candidate](lean-09/parts.csv) · [firmware policy, no drivers](lean-09/policy.c) · [restart comparison](lean-09/gaps.csv) · [costs](lean-09/budget.csv). Electrical study only. No new PCB or release. Do not load this policy on the 08E hardware.

[08E · routed checkpoint](../../layout/stage-2a/lean-08/README.md) · [floor plan](../../layout/stage-2a/lean-08/floorplan.png) · [schematic](../../layout/stage-2a/lean-08/Minimum.pdf) · [site index](../../layout/stage-2a/lean-08/locator.csv). For layout work use the 65-site Economic variant with `TPS22917DBVR` at `U14`. Review only. No build or power approval.

**[lean 08 · pre-layout model](lean-08/DESIGN_SPEC.md)** · [65 proposed placements](lean-08/parts.csv) · [comparison](lean-08/delta.csv) · [decision register](lean-08/risks.csv). Target 50. Review above 65. The [user-flow replay](lean-08/ux.csv) covers idle selection, draw, interruption, charging and fresh unlock. This is a pre-schematic study. For a future inventory run `python3 -B bom/stage-2a/lean-08/budget.py --screen PATH` from the root.

**rearm-07 · earlier schematic, on hold.** [Drawing](../../schematic/stage-2a/rearm-07/Minimum.pdf) · [review](../../schematic/stage-2a/rearm-07/review.md) · [parts](../../schematic/stage-2a/rearm-07/parts.csv) · [workbook](../../schematic/stage-2a/rearm-07/non-passive-bom.xlsx) · [archived pricing](../../schematic/stage-2a/rearm-07/pricing.csv). A welded feed now stops charging in the thermal replay. The single hot-veto output still serves both stops. 109 placements, 26 non-passives, 22 semiconductor packages. Five-board pooled model: $14.01994 each. [Freeze refused](../../schematic/stage-2a/rearm-07/README.md). No matching layout or permission to order or power.

**rearm-06 · previous schematic, on hold.** [Drawing](../../schematic/stage-2a/rearm-06/Minimum.pdf) · [review](../../schematic/stage-2a/rearm-06/review.md) · [parts](../../schematic/stage-2a/rearm-06/parts.csv) · [workbook](../../schematic/stage-2a/rearm-06/non-passive-bom.xlsx) · [pricing](../../schematic/stage-2a/rearm-06/pricing.csv). New timer, pressure ramp and return sensing. 104 placements, $13.54364 pooled per board at five. A contact interruption in the starting interval can still go unseen. P2 is not ground. No matching layout or build approval.

**rearm-05b · earlier schematic, on hold.** [drawing](../../schematic/stage-2a/rearm-05/Minimum.pdf) · [review](../../schematic/stage-2a/rearm-05/review.md) · [parts](../../schematic/stage-2a/rearm-05/parts.csv) · [workbook](../../schematic/stage-2a/rearm-05/non-passive-bom.xlsx) · [archived pricing](../../schematic/stage-2a/rearm-05/pricing.csv). this circuit removes `R31/C28` with no new codes. 87 placements, 22 non-passives, 18 semiconductor packages. pooling minimums and loss for five boards gives $13.76482 per board before assembly and external hardware. a false rest can extend the timer or start another window. [freeze refused](../../schematic/stage-2a/rearm-05/README.md). no matching layout or authority to order or power.

**rearm-04 · previous schematic, on hold.** [drawing](../../schematic/stage-2a/rearm-04/Minimum.pdf) · [review](../../schematic/stage-2a/rearm-04/review.md) · [89 proposed placements](../../schematic/stage-2a/rearm-04/parts.csv) · [workbook](../../schematic/stage-2a/rearm-04/non-passive-bom.xlsx) · [36 priced codes](../../schematic/stage-2a/rearm-04/pricing.csv). the archived five-board model gives $13.79042 per board with losses and minimums. `U16` and `C29` add $0.22414 per board. the circuit stops the simulated load when `U8.8` fails low but still permits a restart. the [decision](../../schematic/stage-2a/rearm-04/README.md) rejects freeze. no matching board, order or power approval. do not populate 03c from this list.

**rearm-03 · earlier schematic, on hold.** [drawing](../../schematic/stage-2a/rearm-03/Minimum.pdf) · [review](../../schematic/stage-2a/rearm-03/review.md) · [87 proposed placements](../../schematic/stage-2a/rearm-03/parts.csv) · [workbook](../../schematic/stage-2a/rearm-03/non-passive-bom.xlsx) · [35 priced codes](../../schematic/stage-2a/rearm-03/pricing.csv). the archived five-board model gives $13.56628 per board with losses and minimums. the [decision](../../schematic/stage-2a/rearm-03/README.md) rejects freeze. no matching board, order or power approval. do not populate 03c from this inventory.

**rearm-02 · earlier schematic, on hold.** [02 sheet](../../schematic/stage-2a/rearm-02/Minimum.pdf) · [decision and replay](../../schematic/stage-2a/rearm-02/README.md) · [68 placements](../../schematic/stage-2a/rearm-02/parts.csv) · [workbook](../../schematic/stage-2a/rearm-02/non-passive-bom.xlsx) · [pooled cost](../../schematic/stage-2a/rearm-02/pricing.csv). this revision blocks the [two prior restart cases](../../schematic/stage-2a/rearm-01/review.md) in simulation. the [new review](../../schematic/stage-2a/rearm-02/review.md) still rejects release. do not mix this list with the 03c board.

**route 03c · on hold** · [current milestone](../../MILESTONE.md) · [board map](../../layout/stage-2a/route-03/map.png) · [editable project](../../layout/stage-2a/route-03/Minimum.kicad_pro) · [schematic](../../layout/stage-2a/route-03/Minimum.pdf)

[minimum-04](minimum-04/DESIGN_SPEC.md) adds the independent series switch and the JST AUH interface. [parts](minimum-04/parts.csv) · [workbook](minimum-04/non-passive-bom.xlsx) · [assembly and cost review](../../study/stage-2a/assessment/README.md) · [release blockers](../../study/stage-2a/validation/README.md). do not buy, build or power. keep the cell and heater disconnected.

## previous board studies

**route 02 · review only** · [board map](../../layout/stage-2a/route-02/map.png) · [editable project](../../layout/stage-2a/route-02/Minimum.kicad_pro) · [schematic](../../layout/stage-2a/route-02/Minimum.pdf) · [checks and limits](../../layout/stage-2a/route-02/README.md)

[minimum-03](minimum-03/DESIGN_SPEC.md) uses the existing controller to detect usb power or a signal on either configuration pin. the simulation stops a draw before it permits charging. the 44-part board has no cover switch. it cannot identify every unpowered cable or stop a stalled controller independently. keep the battery and heater disconnected.

[parts](minimum-03/parts.csv) · [workbook](minimum-03/non-passive-bom.xlsx) · [connections](minimum-03/terminals.csv) · [simulation trace](minimum-03/trace.csv)

**route 01** · [open the KiCad project](../../layout/stage-2a/route-01/Minimum.kicad_pro) · [component and copper views](../../layout/stage-2a/route-01/view.png) · [routing results and safety failures](../../layout/stage-2a/route-01/README.md)

the four-layer route connects the same 45 parts. the load and charging paths still lack independent shutdown. review only. do not order, build or power it.

**placement baseline 01** · [open the KiCad project](../../layout/stage-2a/baseline-01/Minimum.kicad_pro) · [3d view and part map](../../layout/stage-2a/baseline-01/preview.png) · [schematic](../../layout/stage-2a/baseline-01/Minimum.pdf) · [checks and limits](../../layout/stage-2a/baseline-01/README.md)

all 45 parts from `minimum-02` fit on one face of a 36 × 40 mm trial board. the board has no traces. do not order, build or power it.

**functional checkpoint · minimum-02** · [design](minimum-02/DESIGN_SPEC.md) · [overview](minimum-02/overview.svg) · [parts](minimum-02/parts.csv) · [workbook](minimum-02/non-passive-bom.xlsx) · [simulation](minimum-02/results.json)

the simulation covers phases 1–4. replay it from the project root with `bash bom/stage-2a/minimum-02/verify.sh`. the separate placement study does not change the model or close the safety review.

## earlier pre-schematic handoff

[earlier review](prepcb-03/README.md) · [design specification](prepcb-01/DESIGN_SPEC.md) · [inventory](prepcb-01/bom.csv) · [workbook](prepcb-01/bom.xlsx) · [acceptance](acceptance-01/README.md)

## Original selection draft · superseded

[Selection register](selection.csv) for the [architecture 02](../architecture-02/README.md) standalone prototype. Not a populated BOM: rows represent functions, not quantities. No board total or build approval. No 1s logic copied. No game processor, display or USB data on 2a.

this draft selects only the controller. candidate and hold rows come from [controller comparison](../controller-choice-01/README.md) B/common/output parts.csv. the archived codes do not establish stock or placement. external items are not board placements. resolve independent cutoff and fault retention, cable presence and puff-switch assembly before layout. freeze quantities, support components, codes and pricing only after a new circuit review. do not connect a cell or heater.