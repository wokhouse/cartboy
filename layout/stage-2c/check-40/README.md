# CARTBOY 2c.40 | copper and programming access

[KiCad](../pocket-40/Pocket.kicad_pro) · [Both faces](proof.png) · [Part locator](locator.svg) · [Comparison](results/comparison.json) · [Prior review](../review-39-preflight/README.md)

**Local review only. Do not upload, order, assemble or power.** This is a layout change against 39R, not a new circuit or qualification. Every project file except `Pocket.kicad_pcb` matches 39R byte for byte. All [39 inherited gates](../check-36/gates.csv) keep their original first stops. For lettering, use the new plots instead of the old .36 counts.

![Drilled copper in the same windows](copper.png)

## Copper

| Measured on the six exported layers | 39R | 40R |
|---|---:|---:|
| Same-net track pairs below 0.25 mm | 11 | 0 |
| Overlapping collinear runs | 12 | 0 |
| Segments wholly lost inside a drill | 6 | 0 |
| Track-to-ring pairs below 0.25 mm | 9 | 3 |
| Distinct ring pairs below 0.25 mm | 15 | 11 |
| Track segments / through vias | 4,154 / 487 | 4,141 / 486 |

The shared clock now has one trunk, the temperature branches meet once, and the charger status lines use one joint instead of the close pair. The [scope](scope.md) separates the 0.25 mm track rule from the internal 0.09 mm screen for via rings. The latter is not a factory waiver. The smallest remaining [open gap involving a ring](results/gaps.csv) is 0.120 mm. Repeated views of one pair on different layers are listed separately there. The [preflight method](../review-39-preflight/results/inspect39.py) checks the nearest open span in actual metal, excluding drills. It is not a search of every possible notch in poured copper. Minimum different-net track/via separation is 0.11045 mm. Minimum bore spacing is 0.315 mm. The project rules did not change.

The GATE trace meets the second barrel directly. A discarded detour increased the unsupported length of regulator feedback from 1.074 to 1.808 mm. The selected path restores 1.074 mm. Adjacent-ground gaps outside each net's own exits remain 23.134 mm front and 11.664 mm rear in aggregate. The eight USB sections match the control, including 0.05 mm erosion. See [per-net returns](results/returns.csv) and [local paths](results/paths40.json). These are geometric results, not noise or transient measurements.

## The one part that moved

C113 remains the same 10 µF 0805. It is on the front at (7.065, 6.105) mm, opposite U106. Its nominal body is 5.480 mm from the top edge instead of 0.695 mm. Check the new front height under the panel, support and retention through both reflows. There are 82 front and 60 rear placements. Do not use a previous placement export or stencil.

| Pad centres in plan | 39R | 40R | 40R transfer via (mm) |
|---|---:|---:|---|
| C113.1 → U106.5, SYS | 5.645 mm | 0.907 mm | (5.90, 7.25) |
| C113.2 → U106.3, PGND | 5.799 mm | 0.997 mm | (7.47, 8.10) |

Both connections now change layers. The numbers above are [projected distances](results/bypass.csv), not routed lengths. Each path closes on the drilled outer copper inside (5.4, 5.15)–(8.6, 8.6) mm with a 0.05 mm inset and just the indicated barrel. Opening that barrel breaks the restricted test path. This does not prove lower inductance. Check VIN ripple, local ground and the new [thermal balance](results/heating.csv) on a qualified sample. Only the two LED escapes changed via position. The pre-existing C113 return via near the edge remains part of ground.

## UPDI fixture

Front view, mm from top left. The **G** circle is a 1.10 mm mask opening on solid ground, not a new component, plated hole or paste pad. It will not appear in a pad-number export. The [probe list](results/probes.csv) calls it `G-seat`. The plot and graph checks require a continuous ground margin, the two Gerber mask semicircles and no stencil opening. Recheck it after every refill. Confirm tip, barrel, rear support and approach before installing the panel. This is not a programming trial.

| Mark | Centre | Use | Distance to G |
|---|---|---|---:|
| G | (1.86, 37.65) | ground | — |
| IO / TP108 | (2.89, 39.00) | UPDI | 1.698 mm |
| VG / TP109 | (5.34, 39.25) | sense only, do not feed | 3.830 mm |

## Evidence and holds

- KiCad 10.0.6: zero ERC or DRC violations, ignored classes, unconnected items or schematic parity errors. The [readback](results/readback.json) reconciles 142 fitted and 20 bare sites, 631 numbered terminals and 644 numbered contacts on 151 nets. Drilled continuity agrees. The negative controls still detect the missing PG transfer and a simulated SYS–PACK bridge.
- The [single-wall sweep](results/barrels40.json) includes 486 via walls and four plated slots. The named safety-path failures and paired cuts match .36. Only the two relocated LED positions and the deleted STAT2 wall change the full list of single-wall opens. The unchanged host tests reproduce no automatic charge grant after 200 held-low scans on either orientation. The charge screen reproduces 48 nominal, 12 fault and 6,144 sensitivity sequences. These are sampled software tests, not hardware proof.
- Wordmark strokes, air ring, rear artwork, profile, nonplated holes, controls and other component poses are unchanged. Only `40R`, C113, UPDI and G change the legend. All [556 alphanumeric glyphs](results/glyphs.csv) clear 1 mm. Minimum character gap is 0.0329 mm. The three short strokes are minus signs. Check print spread on the factory proof.
- Before payment: retain the [independent inspection requirements](../review-39-preflight/independent.md), U104 pin and process confirmation, connector/loose display fit, [edge tooling](results/edge.csv), [narrow lands](results/pad-review.csv), stencil and via review. [Device entries](results/devices.csv) are the prior dated snapshot, not a fresh stock check. No factory review of this revision has occurred.
- Before any battery: inspect the U105 SYS/BAT separation (0.20 mm mask and paste gap). A real solder bridge would bypass charge control. The board does not show a designed short. Never use U101 PG alone as proof of actual output or shutdown. Keep the existing supply, interlock, sensor, recovery and load holds.

Run `bash layout/stage-2c/check-40/verify.sh` at the project root. The script checks the control, expects six negative tests on 39R, rebuilds from the pinned 39R board, compares the exact refill and outputs, and removes its private working directory. `--release` must return the explicit HOLD and exit 2. No manufacturing job or firmware image is included.
