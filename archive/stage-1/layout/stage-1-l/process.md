# stage 1l · 0.25 mm leaves no width or spacing reserve

**hold fabrication and assembly.** this is a separately routed alternative. keep 1k as the component maker reference. neither option has factory approval. do not combine their layers.

![side-by-side plot overlay](review/pad-trial.png)

## which limits apply

- the [rigid fabrication table](https://jlcpcb.com/capabilities/pcb-capabilities) gives a minimum surface pad of 0.25 × 0.25 mm. the minimum gap between pads on different nets is 0.15 mm. the separate small-pad allowance for ball arrays does not cover either package.
- the [assembly table](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) lists 0.40 mm minimum pitch for economic and 0.35 mm for standard. pitch is the distance between centers. neither assembly row waives a copper limit.
- [TI §4.3](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=11) recommends 0.20 mm fingers and 0.20 mm gaps at this pitch. the two land examples agree. the [terminal drawings](process-sources.json) give package limits, not a pad design range. 1l departs from both examples. the physical lead width range of 0.15–0.25 mm does not authorize a new copper width.
- [source records](process-sources.json) include order codes, drawing numbers, source hashes and factory excerpts. the two package documents and the fabrication and assembly tables matched the 1k records on 18 dec 2026 pt. no reel, order quantity, assembly tier or stack has approval.

## what the exported layers show

[per-pad measurements](review/pad-trial.csv) · [pair measurements](review/land-pairs.csv) · [boundary cases](review/tolerance.csv) · [check log](review/metrology.txt)

| dimension at the two sites, mm | 1k | 1l |
|---|---:|---:|
| peripheral copper width | 0.200 | 0.250 |
| gap along a row | 0.200 | 0.150 |
| mask expansion per side | 0.025 | 0.020 |
| mask opening width | 0.250 | 0.290 |
| strip of mask left between neighbors | 0.150 | 0.110 |
| stencil opening width | 0.200 | 0.200 |
| opening edge to separate copper, minimum | 0.145 | 0.130 |
| bore wall to mask opening, minimum | 0.300 | 0.280 |

with fixed centers, the minimum width is 0.25 mm. the maximum equal width is 0.40 − 0.15 = 0.25 mm. below it, 0.249 mm fails width. above it, 0.251 mm fails the gap. this tests nominal artwork. it does not predict the factory's registration, yield or final etch.

the [pair check](metrology.py) includes corners and center lands. it compares all 210 pairs at `U2` and 55 at `U3` on each board. 24 trial pairs sit at exactly 0.15 mm. two share ground. the other 22 include isolated contacts. `U2.14` and `U2.15` have no connection. they are not a shared net.

these results assume four layers, 1.6 mm nominal thickness, 1 oz outer copper, green mask and immersion gold. the green mask minimum is 0.10 mm. a 0.025 mm expansion on each side would use the full strip allowance. 1l retains 0.010 mm. a common mask shift preserves web width but can obscure copper. for straight edges, full exposure allows 0.020 mm shift per axis before opening-size errors. check actual registration and rounded corners separately.

both drawings prefer copper-defined lands. `U3` labels the example as exposed metal. using a mask-defined opening of 0.20 mm with 0.05 mm overlap per side requires at least 0.30 mm copper. that leaves at most 0.10 mm between pads. it does not meet the different-net rule. `U2` does not label its land view as exposure. the same calculation applies only if you want that same exposed width. see [U2 sheet 33](https://www.ti.com/lit/ds/symlink/tpd6s300.pdf#page=33) and [U3 sheet 30](https://www.ti.com/lit/ds/symlink/bq25185.pdf#page=30).

## routing and stencil

the [unmodified trace control](review/escapes.txt) gives 22 distinct pad-to-route conflicts at 0.145 mm after widening. this is a different count from the pad pairs. those tracks miss the project's 0.150 mm rule by 0.005 mm. [18 centerline changes](review/terminal-routes.csv) stay local to `U2`. the `DP` path changed. check data integrity on the actual board. the path lengths exclude barrel depth and can count common copper twice.

the nearest separate front copper at the revised openings is 0.130 mm away. a second check looks for a gap to nearby trace segments around the same contacts. it excludes direct entry and paths where intervening metal fills the entire section. the closest trial result is 0.135165 mm against 0.09 mm. on 1k a 0.045 mm result reaches the same `U2.2` entry elbow. only part of that section lacks copper. this does not establish a separate neighboring trace. the [script](metrology.py) retains that case. this is not a whole-board same-net channel audit.

the [film comparison](review/delta.txt) permits changes only in the [specified regions](contract.txt). the remote `U5` mask contour differs by 3.07 × 10⁻⁸ mm², below the preset 10⁻⁷ mm² threshold. no `U5` pad, hole or paste changed. the two inner copper plots, rear copper and mask, outline and both drill sets match. the [paste](review/film/cart-f_paste.gtp) uses polygons for 30 trial openings. their geometric difference from the original cuts is zero.

the paste projection covers 80% of each wider rectangular finger. it extends to both ends of the copper. at perfect alignment the transverse allowance is 0.025 mm to copper and 0.045 mm to the mask opening. the length allowance is zero to copper and 0.020 mm to mask. a positive print shift along the pad can put paste beyond the copper. that does not demonstrate a bridge. check the [factory stencil](https://jlcpcb.com/help/article/smt-stencil-data-prepared-for-smt-orders) before assembly. the factory generates its own apertures.

## package and stencil checks

[measurements](review/process.json) use sharp rectangles with the example centers and dimensions in board axes. the drawings show typical corner radii. the artwork does not claim identical curves. [source records](process-sources.json) include the full ordering codes, document hashes, page positions and rule excerpts.

| site | example pages | TI example pads, mm | central openings, mm | area coverage |
|---|---|---|---|---:|
| `U2` | [RUK0020B](https://www.ti.com/lit/ds/symlink/tpd6s300.pdf#page=33) 33–34 | 0.20 × 0.60, rows 2.80 apart | 4 × 0.75 square | 77.85% |
| `U3` | [DLH0010A](https://www.ti.com/lit/ds/symlink/bq25185.pdf#page=30) 30–31 | 0.20 × 0.50 | 1 × 1.38 × 0.85 | 86.89% |
| `U4` | [DSK0010A](https://www.ti.com/lit/ds/symlink/tps63031.pdf#page=25) 25–26 | 0.25 × 0.60, rows 2.30 apart | 2 × 1.13 × 0.89 | 83.81% |
| `U10 U11 U27 U28 U38` | [BQA0014A](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf#page=26) 26–27 | 0.25 × 0.60 | 1 × 1.38 × 0.95 | 87.40% |

`U4` uses a trial center offset of ±0.54 mm for its two cuts. the drawing supplies their sizes, not a tolerance for this offset. the `U3` example labels coverage as 88%. its dimensioned rectangles give 86.89%. [TI §4.3](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=11) describes 50–70% as typical. the package examples exceed this range. use the exact factory stencil and first-article inspection to resolve solder volume, voids and joint height.

for straight stencil walls, divide each opening's area by its perimeter times the foil thickness. [TI figure 4-2](https://www.ti.com/lit/an/slua271c/slua271c.pdf#page=11) gives the area and aspect ratios. TI calls for nickel forming below 0.66. [all 671 openings](review/process.json) clear this area threshold at 0.100 mm. the minimum ratio is 0.7143 at `U3`. at 0.125 mm, 42 openings fall below 0.66, including all 30 narrow fingers and 12 on `U9/U22`. the minimum aspect ratio still reaches 1.6. [cut groups](review/spacing.txt)

`U2` illustrates 0.100 mm foil. the other examples illustrate 0.125 mm. thinner foil reduces volume for a fixed cut. the [factory stencil guide](https://jlcpcb.com/help/article/opening-process-standard-of-stencil) also describes different cuts. the actual assembly stencil and print registration remain open. none of these calculations measures transferred paste.

## assembly spacing

[the guide](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components) gives recommendations in mm and mil. the [comparison](spacing.py) uses the larger value after conversion. for example, 40 mil equals 1.016 mm. that is slightly more than the 1 mm in the same cell. the factory does not specify this conservative interpretation.

- [like-for-like check](review/spacing.csv): all 681 pairs clear 1.016 mm. this covers the six `WQFN` packages against one another and 111 small chip parts. five pairs have only 0.014 mm of nominal margin: `U10/C22`, `U11/C23`, `U27/C41`, `U28/C42` and `U38/C52`.
- [wider check](review/family-spacing.csv): all 10,153 pairs among 143 sites meet the nominal comparison values. this includes the previous 681 pairs. assume `WQFN` follows `QFN`, `QSOP/MSOP` follow `SOP` and the listed `SOT` variants share one category. check those assignments with the assembler.
- no table assignment for `D1 J1 L1 LED1 RN1 RN2 SW1 U22 U3 U4 U9`. do not count those as passes. the check excludes unpopulated positions. it does not cover maximum dimensions, placement tolerances, tooling or inspection access.

## factory checks still open

- [alignment marks](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) have 4.00 mm nominal clearance to the edge including the opening. the minimum is 3.35 mm. standard assembly still requires rails. economic assembly needs [tooling holes](https://jlcpcb.com/help/article/how-to-add-tooling-holes-for-pcb-assembly-order). neither tooling plan has approval. check [reflow](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) against each reel.
- the [via screen](review/process.json) counted 133 front bore-to-opening gaps below 0.35 mm. do not assume [ink plugging](https://jlcpcb.com/help/article/pcb-via-covering). this count uses bore to mask, not bore to copper. it was 131 on 1k. the factory describes distance to the pad. `U2.6` has 0.300 mm to copper. `U3.5` and `U3.10` have 0.350 and 0.360 mm to copper. the artwork requests no via openings. covering a via does not guarantee a seal. check same-net channels, track clearances, finished copper and minimum wall thickness separately.
- [J1](https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf) has four plated shell slots. the 0.19 mm nominal ring clears the multilayer absolute minimum of 0.15 mm but misses the 0.20 mm recommendation. the locator-to-land gap is exactly 0.20 mm by dimensions. polygon approximation adds 0.000137 mm of apparent clearance. do not count it. no paste covers the slots. require a factory solder and inspection method, locator tolerance and retention test.

[measurements](review/spacing.txt) · [1k comparison](review/delta.txt) · [reproduction steps](README.md) · [safety limits](electrical.md)