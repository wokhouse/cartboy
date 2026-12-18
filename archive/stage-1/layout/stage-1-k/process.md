# stage 1k · the two 0.40 mm pitch packages need a factory decision

**hold bare fabrication and assembly.** the [factory table](https://jlcpcb.com/capabilities/pcb-capabilities) gives a minimum surface-mount pad of 0.25 × 0.25 mm. the [front copper](review/film/cart-F_Cu.gtl) has 30 fitted pads with a 0.20 mm width. the [package drawings](process-sources.json) use this width. the catalog's pitch options do not resolve the conflict.

this screen assumes four layers, 1.6 mm nominal thickness, 1 oz outer copper, green mask and a flat immersion-gold finish. these assumptions do not specify an order. the profile centerline measures 130 × 84 mm. the plot job includes the 0.05 mm outline pen in its size. no approved stack, plating, finished holes or thermal margins exist yet.

## copper and mask

`U2` has 20 narrow pads. `U3` has 10. [the plot check](review/process.json) found a minimum different-net gap of 0.20 mm across 667 fitted rectangular lands. the holes for the shell are separate. the narrow pads miss the general width rule by 0.05 mm. [TI §4.3](https://www.ti.com/lit/an/slua271c/slua271c.pdf) recommends 0.20 mm at this pitch.

on a 0.40 mm pitch the required 0.15 mm gap permits at most 0.25 mm of width. that leaves only one candidate width under the general rule. a 0.025 mm mask expansion on each side would leave 0.10 mm of mask. this equals the green minimum with no surplus. the design retains the package examples. require explicit acceptance of the narrow lands or a new qualified pattern. do not widen the pads automatically.

[actual mask webs](review/process.json) measure at least 0.135 mm on the front and 0.59778 mm on the rear. a web is the strip between openings. the [plot comparison](review/delta.txt) limits physical changes to the local `C5` area and the revision label. no holes moved. the two new holes connect ground. both inner planes already contained copper at those coordinates.

## USB protection clearance

![component side, same scale](review/clearance.png)

[measurements](review/c5.txt) use the shortest distance between each component's nominal body and pads as a group. the closest points are a corner of `U2` and the edge of `C5.1`. a comparison of pads alone misses that limit. [factory measurement diagram](https://rs.jlcpcb.com/static/image/help/pcb-assembly/smd-component-spacing-measurement-method.png)

| measure, mm | 1j | 1k |
|---|---:|---:|
| body or pad | 0.894 | 1.322 |
| body only | 1.415 | 1.828 |
| pad only | 1.193 | 1.591 |
| `U2.10` to `C5.1` along the compiled trace | 2.814 | 2.915 |

`C5` moved 0.25 mm right and 0.35 mm up in the front view. the [three changed traces](review/delta.txt) carry supply or ground. the [local limits](contract.txt) are engineering checks, not supplier guarantees. measure the compiled trace from pad center to pad center. the router can stop inside a pad. the compiler can add a final segment.

- the [nearest separate copper](review/c5.txt) lies 0.590 mm from `C5.1` and 0.288 mm from `C5.2`. the latter runs to `PORT_OK` through four vias. the nearest bore wall lies 0.400 mm from the first mask opening and 0.475 mm from the second.
- the two new ground vias have 0.694 and 0.475 mm from bore wall to front mask opening. the [copper check](review/copper.json) accounts for drills. it does not establish high-frequency performance, transient immunity or the quality of the ground return.
- as a stress check, expand both components by 0.10 mm per side in each axis. this leaves 1.049 mm between `U2` and `C5`. this check does not model the actual placement process or guarantee the other pairs.

## package and stencil checks

[measurements](review/process.json) use sharp rectangles with the example centers and dimensions in board axes. the drawings show typical corner radii. the artwork does not claim identical curves. [source records](process-sources.json) include the full ordering codes, document hashes, page positions and rule excerpts.

| site | example pages | peripheral pads, mm | central openings, mm | area coverage |
|---|---|---|---|---:|
| `U2` | [RUK0020B](https://www.ti.com/lit/ds/symlink/tpd6s300.pdf#page=33) 33–34 | 0.20 × 0.60, rows 2.80 apart | 4 × 0.75 square | 77.85% |
| `U3` | [DLH0010A](https://www.ti.com/lit/ds/symlink/bq25185.pdf#page=30) 30–31 | 0.20 × 0.50 | 1 × 1.38 × 0.85 | 86.89% |
| `U4` | [DSK0010A](https://www.ti.com/lit/ds/symlink/tps63031.pdf#page=25) 25–26 | 0.25 × 0.60, rows 2.30 apart | 2 × 1.13 × 0.89 | 83.81% |
| `U10 U11 U27 U28 U38` | [BQA0014A](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf#page=26) 26–27 | 0.25 × 0.60 | 1 × 1.38 × 0.95 | 87.40% |

`U4` uses a trial center offset of ±0.54 mm for its two cuts. the drawing supplies their sizes, not a tolerance for this offset. the `U3` example labels coverage as 88%. its dimensioned rectangles give 86.89%. [TI §4.4](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=11) describes 50–70% as typical. the package examples exceed this range. use the exact factory stencil and first-article inspection to resolve solder volume, voids and joint height.

for straight stencil walls, divide each opening's area by its perimeter times the foil thickness. [TI figure 4-2](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=11) gives the area and aspect ratios. TI calls for nickel forming below 0.66. [all 671 openings](review/process.json) clear this area threshold at 0.100 mm. the minimum ratio is 0.7143 at `U3`. at 0.125 mm, 42 openings fall below 0.66, including all 30 narrow fingers and 12 on `U9/U22`. the minimum aspect ratio still reaches 1.6. [cut groups](review/spacing.txt)

`U2` illustrates 0.100 mm foil. the other examples illustrate 0.125 mm. thinner foil reduces volume for a fixed cut. the [factory stencil guide](https://jlcpcb.com/help/article/opening-process-standard-of-stencil) also describes different cuts. the actual assembly stencil and print registration remain open. none of these calculations measures transferred paste.

## assembly spacing

[the guide](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components) gives recommendations in mm and mil. the [comparison](spacing.py) uses the larger value after conversion. for example, 40 mil equals 1.016 mm. that is slightly more than the 1 mm in the same cell. the factory does not specify this conservative interpretation.

- [like-for-like check](review/spacing.csv): all 681 pairs clear 1.016 mm. this covers the six `WQFN` packages against one another and 111 small chip parts. five pairs have only 0.014 mm of nominal margin: `U10/C22`, `U11/C23`, `U27/C41`, `U28/C42` and `U38/C52`.
- [wider check](review/family-spacing.csv): all 10,153 pairs among 143 sites meet the nominal comparison values. this includes the previous 681 pairs. assume `WQFN` follows `QFN`, `QSOP/MSOP` follow `SOP` and the listed `SOT` variants share one category. check those assignments with the assembler.
- no table assignment for `D1 J1 L1 LED1 RN1 RN2 SW1 U22 U3 U4 U9`. do not count those as passes. the check excludes unpopulated positions. it does not cover maximum dimensions, placement tolerances, tooling or inspection access.

## factory checks still open

- [alignment marks](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) have 4.00 mm nominal clearance to the edge including the opening. the minimum is 3.35 mm. standard assembly still requires rails. economic assembly needs [tooling holes](https://jlcpcb.com/help/article/how-to-add-tooling-holes-for-pcb-assembly-order). neither tooling plan has approval. check [reflow](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) against each reel.
- the [via screen](review/process.json) found 131 front bore-to-opening gaps below 0.35 mm. do not assume [ink plugging](https://jlcpcb.com/help/article/pcb-via-covering). the artwork requests no via openings. covering a via does not guarantee a seal. check same-net channels, track clearances, finished copper and minimum wall thickness separately.
- [J1](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf) has four plated shell slots. the 0.19 mm nominal ring clears the multilayer absolute minimum of 0.15 mm but misses the 0.20 mm recommendation. the locator-to-land gap is exactly 0.20 mm by dimensions. polygon approximation adds 0.000137 mm of apparent clearance. do not count it. no paste covers the slots. require a factory solder and inspection method, locator tolerance and retention test.

[measurements](review/spacing.txt) · [1j comparison](review/delta.txt) · [reproduction steps](README.md) · [safety limits](electrical.md)