# stage 1j · the two 0.40 mm pitch packages need a factory decision

**hold bare fabrication and assembly.** the [factory table](https://jlcpcb.com/capabilities/pcb-capabilities) gives a minimum surface-mount pad of 0.25 × 0.25 mm. the [front copper](review/film/cart-F_Cu.gtl) has 30 fitted pads with a 0.20 mm width. the [package drawings](process-sources.json) use this width. the catalog's pitch options do not resolve the conflict.

this screen assumes four layers, 1.6 mm nominal thickness, 1 oz outer copper, green mask and a flat immersion-gold finish. these assumptions do not specify an order. the profile centerline measures 130 × 84 mm. the plot job includes the 0.05 mm outline pen in its size. no approved stack, plating, finished holes or thermal margins exist yet.

## copper and mask

`U2` has 20 narrow pads. `U3` has 10. [the plot check](review/process.json) found a minimum different-net gap of 0.20 mm across 667 fitted rectangular lands. the holes for the shell are separate. the narrow pads miss the general width rule by 0.05 mm. [TI §4.3](https://www.ti.com/lit/an/slua271c/slua271c.pdf) recommends 0.20 mm at this pitch.

on a 0.40 mm pitch the required 0.15 mm gap permits at most 0.25 mm of width. that leaves only one candidate width under the general rule. a 0.025 mm mask expansion on each side would leave 0.10 mm of mask. this equals the green minimum with no surplus. the design retains the package examples. require explicit acceptance of the narrow lands or a new qualified pattern. do not widen the pads automatically.

[actual mask webs](review/process.json) measure at least 0.135 mm on the front and 0.59778 mm on the rear. a web is the strip between openings. the web filter changed from 0.075 to 0.10 mm. a [control export](review/delta.txt) with that change alone reproduced small contour differences at the empty `U5` and `U8` sites. both masks had zero remaining difference outside the intended regions under the same filter. the rear copper, both inner layers, profile and drills matched 1i.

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

## factory checks still open

- the [spacing study](review/spacing.csv) covers six quad flat no-lead packages against each other and 111 chip parts. it uses the union of each nominal body and its lands. one of 681 pairs falls below the [1 mm recommendation](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components). `U2` to `C5` measures 0.894 mm on this screen, 1.415 mm between bodies and 1.193 mm between lands. [shifting `C5` upward](review/c5.txt) by 0.20 mm leaves only 0.116 mm to ground. a 0.15 mm shift leaves 0.152 mm against the project's 0.15 mm rule. keep the placement until the local return and supply routes can move together. the screen does not cover all package combinations.
- [alignment marks](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) have 4.00 mm nominal clearance to the edge including the opening. the minimum is 3.35 mm. standard assembly still requires rails. economic assembly needs [tooling holes](https://jlcpcb.com/help/article/how-to-add-tooling-holes-for-pcb-assembly-order). neither tooling plan has approval. check [reflow](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) against each reel.
- the [via screen](review/process.json) found 131 front bore-to-opening gaps below 0.35 mm. do not assume [ink plugging](https://jlcpcb.com/help/article/pcb-via-covering). the artwork requests no via openings. covering a via does not guarantee a seal. check same-net channels, track clearances, finished copper and minimum wall thickness separately.
- [J1](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf) has four plated shell slots. the 0.19 mm nominal ring clears the multilayer absolute minimum of 0.15 mm but misses the 0.20 mm recommendation. the locator-to-land gap is exactly 0.20 mm by dimensions. polygon approximation adds 0.000137 mm of apparent clearance. do not count it. no paste covers the slots. require a factory solder and inspection method, locator tolerance and retention test.

[measurements](review/spacing.txt) · [1i control](review/baseline.txt) · [reproduction steps](README.md) · [safety limits](electrical.md)
