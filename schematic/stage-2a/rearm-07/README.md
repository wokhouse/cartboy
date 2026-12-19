# rearm-07 · charge permission and two physical stops

**Freeze refused.** A single open at `U12.13` can leave charging active through a hot demand. A request reset can restore charge without service. No layout transfer, manufacturing files, assembly or power. Keep the battery and heater disconnected. The [03c board](../../../layout/stage-2a/route-03/README.md) is not for this schematic.

[Review and fault traces](review.md) · [drawing](Minimum.pdf) · [editable project](Minimum.kicad_pro) · [numbered terminals](terminals.csv) · [parts](parts.csv) · [workbook](non-passive-bom.xlsx) · [milestone](../../../MILESTONE.md)

## What changed

A failed-on feed and an independent short to the charger enable now have separate stop actions in the settled model. A new grant edge alone cannot reuse a spent charge request. A second path sinks the priming bias when feed is commanded. [Four current challenges](contract.md) failed on [06](../rearm-06/README.md) and pass on 07. The [new failures](outcomes.json) keep release closed.

## Acceptance review

1. **Scope.** One controller for normal policy. The [offline host](host.csv) runs three settings and refuses charging and preheat. Game hardware remains absent. [12 functions](coverage.csv) still on hold. No cover switch or proof of a vacant silent port.
2. **Simplicity.** [Nine comparison sites](sites.csv). The 22 semiconductor packages, 26 non-passives and 109 placements exceed the nested review thresholds of 15, 20 and 65. [33 charge and 44 stop positions](budget.csv), with each shared part counted once. `U18/C34` store permission and clock history; `Q3/R43` interrupt the enable pull-down; `Q4` suppresses priming. Five more positions than 06, no new order codes. Do not transfer a subtotal to a different board.
3. **Completeness.** 83 passives, 26 non-passives and nine separate bare contacts. [469 terminals](terminals.csv) in 108 groups including opens. [The checker](check.py) requires exactly two changed and 24 added terminals against 06. Zero electrical rule findings including skipped checks re-enabled. U9, U13, U14 and R32 lack assigned lands. Other lands remain provisional.
4. **Operating limits.** [Temperature, load and time screens](timing.json) plus [30 capacitor snapshots](entry.csv). No guaranteed duration, heating envelope, continuity, thermal or current margin. Switches and charger are behavioral models, not device qualification.
5. **Protection.** [240 charge observations](charge.csv) at two simulated cell voltages, [182 hypothetical policy observations](guard.csv) and [56 load histories](load.csv). [704 fault inputs](vectors.csv) across both aperture phases. Repeat both polarity resolutions when the feedback pair is ambiguous. [Five decisions](outcomes.json) remain open.
6. **Access.** [13 observation cases](fixture.csv) and [no physical readings](blank-log.csv). Access, assembly, pressure, dry seal, [pack cavity assignment](../../../bom/stage-2a/minimum-04/harness.csv), test pin and recovery remain unqualified. The return P2 must not be bridged to ground across R32.
7. **Sourcing.** [37 archived order codes](pricing.csv). No live reservation, process approval or quote. U4 process unresolved. U14 Standard only. Six codes have fewer fitted pieces across five units than the listed patch minimum. Clarify billing and job eligibility before ordering. [Maker document index](sources.csv).
8. **Accounting.** At five boards [non-passives](non-passive-bom.csv) consume $10.9832 per board. All electronics consume $12.33970. Pooling minimums and losses gives $14.01994, up $0.47630 from 06. Loss after minimums gives $14.15792. U5, U1 and U6 are the largest single unit costs. No PCB, assembly, setup, tax, shipping, inspection or [external parts](../../../bom/stage-2a/minimum-04/external.csv) included.

## Reproduce

From the root, run `bash schematic/stage-2a/rearm-07/verify.sh`. Use KiCad 10, libngspice, Python without optimization and offline `uv` packages `xlsxwriter` and `openpyxl`. The wrapper checks archived inputs, runs the schematic and cost checks, requires the 05b and 06 control failures, and checks the unchanged load results against 06. A successful wrapper means the evidence reproduces, including failed cases. `python3 -B schematic/stage-2a/rearm-07/integration.py --require-release` must exit 2 with the specific hold message.
