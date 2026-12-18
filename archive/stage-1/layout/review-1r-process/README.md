# 1r · two fabrication conflicts carried forward from 1i and 1k

**hold fabrication and assembly.** this is a read-only check of existing files, not a new board revision. no physical tests. keep the pack and heater disconnected.

## measured on the front copper

| feature | 1r, mm | published minimum, mm | margin, mm |
|---|---:|---:|---:|
| gap between two tracks on `V33` | 0.03355339 | 0.250 | −0.21644661 |
| width of 20 `U2` and 10 `U3` peripheral lands | 0.200 | 0.250 | −0.050 |

[jlcpcb fabrication capabilities](https://jlcpcb.com/capabilities/pcb-capabilities), checked 18 dec 2026: “Same-net track spacing” lists “0.25mm”. the row for different-net pad clearance lists “0.15mm” and “Minimum SMD pad: 0.25mm × 0.25mm”. these are general published limits, not an order-specific waiver.

[the check](check.py) verifies the frozen manifests. it follows both routes to the plotted strokes and measures the actual gap through the union of nearby copper at five cross sections. [results](results.txt) agree across 1i, 1k and 1r. this gap is inside a single supply network, not a short between different signals. the test covers this channel, not every same-net gap.

- 1r: [front film](../stage-1-r/review/film/cart-F_Cu.gtl), lines 11303 and 12461. [route indices](../stage-1-r/routes.json) 34 and 92 start at `U12.5` and end at `C24.1` and `C21.1`. sample center: x 92.775, y 45.975 mm from top left. compare 1i lines 10026 and 9984. use coordinates, not line numbers, after a new export.
- 1r retains the 1k pad widths and lengths. the 1i `U2` lands were longer. at 0.400 mm pitch a 0.250 mm width leaves a 0.150 mm gap with no nominal margin. do not widen the pads on this evidence alone. see [package review](../stage-1-k/process.md) and [1r stencil screen](../stage-1-r/review/process.json).
- a local routing correction must remove the narrow channel or meet the spacing rule. check the other nets, the return and the full film again. keep this script unchanged as a failing-board control: success means it found both defects.

## do not transfer the earlier verdict wholesale

1r [reports](../stage-1-r/review/process.json) a minimum legend stroke of 0.150 mm and a minimum nominal font height of 1.05 mm. the fiducial centers moved. [the current spacing table](../stage-1-r/review/spacing.csv) gives 1.10 mm between `U2` and `C4` lands. those measurements do not qualify the shell joints, panel rails or stencil.

on 1i, `U32.1`, `U33.1`, `U20.13` and `U23.13` share `ARM`. [on 1r](../stage-1-r/review/terminals.csv) they receive `RUN_B`, `RUN_A`, `ARM_A` and `ARM_B`. do not reuse the 1i receiver masks as physical arm faults. the [1r receiver test](../stage-1-r/review/receiver-gate.txt) still gives `11` in eight of 1,134 negative cases. this means both commands asserted in the model. it does not measure heater current. [ground faults](../stage-1-r/review/ground-holds.txt) remain separate.

## reproduce from this folder

```sh
uv run --offline --no-project --with gerbonara==1.6.3 --with shapely==2.2.0 python -B check.py
```
