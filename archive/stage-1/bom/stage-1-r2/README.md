# U5 • assembly decision / stage 1 r2

**keep the inexpensive switch on hold and ask for a library correction before changing the board.** the [request](jlcpcb-request.txt) is ready, not sent. changing the stencil alone will not turn a through-hole line into a surface-mount placement. if the factory declines, r2 removes that catalog mismatch with a different sensor. it is a **dry-air bench alternative**, not a drop-in or an approved product change.

[parts workbook](core-bom.xlsx) · [full csv](core-bom.csv) · [non-passive view](non-passive-bom.md) · [alternatives](candidates.csv) · [checks](results.txt) · [fallback inquiry](sdp36-request.txt)

![copper and stencil, not fabrication artwork](lands.png)

## what failed on r1

- `C49230424` is an SMD package in the catalog, but its assembly page says “Wave Soldering”. the live search and detail both returned 20. detail says `manualWeld` in both modes and `THT` for the process. switching service tiers alone does not change the entry.[2]
- the YTL sheet describes automated SMT reflow and specifies a segmented stencil. p. 3 draws `TM` grounded; p. 4 labels pin 1 `TM (NC)` and says leave open. the packing table on p. 5 reads `FS01-2718-DA1`. do not assume an alias, bond this pin, or reverse the bottom view on that evidence. confirm exact reel, pin 1, output drive and polarity.[1]
- jlcpcb generates assembly stencils from its verified production data. through-hole components normally get no apertures. special requests are possible, but printing paste by itself cannot establish machine placement, nozzle alignment or pin validity.[3]
- the manufacturer illustration on p. 4 shows a 0.50 mm non-plated air bore, a 1.45/0.95 mm copper ring and **four** paste segments with 0.20 mm breaks. it does not show a plated connection through the bore. keep vacuum pickup away from the port. two outer lands are 0.40 × 0.60 mm; the middle is 0.30 × 0.60 mm. the 1.275 mm dimension ends at the nearest edge of that row, not its center.[1]
- nominal bore edge to copper is 0.225 mm. the board capability table lists 0.20 mm for non-plated hole to **track**, not approval for this special annular ground land. a 0.075 mm offset and 0.08 mm diameter growth reduce the local gap to 0.110 mm. agree the actual finished-bore and copper rules before the factory edits this ring.[1][9][10]

**r1 exit condition:** corrected SMT code or a written engineering override for the exact stock, reconciled manufacturer drawing, actual nozzle, mask and paste overlay, profile and disconnected response checks. reject wave, local hand fitting, a generic library footprint, or an instruction to ignore the mismatch. obtain the first two answers before spending money on layout or samples.

## r2: change sensing method, not just the footprint

`U5` becomes `SDP36-500PA-TR-250PCS` (`C3253775`, manufacturer order `1-101571-02`). the manufacturer specifies a two-port analog differential sensor. jlcpcb lists SMT for both services and flags high assembly difficulty and moisture sensitivity level 3. 209 pieces were shown in both assembly checks.[5][6]

`U19` adds `TLV7012DDFR` (`C2871502`, 549 shown), one dual comparator to check whether the analog reading lies between two limits. it has two separate push-pull outputs held low during internal power-on reset. do not connect those outputs together. the similar open-drain `TLV7022` floats at reset and cannot be substituted unchanged.[12][13]

**no safety credit.** sensirion excludes use as a safety or emergency stop device and where its failure could cause injury. this candidate is for an isolated, current-limited dry-air test with the power stage, cartridge and pouch physically absent. do not advance to product use without proving a sensor fault cannot cause injury and that the intended use is permitted. neither a comparator window nor the timer proves that.[5]

the sensor must not ingest condensate, dust, flux or oil-bearing vapor. `X8` needs a new dry pressure interface, soft radial seals, a clear reference and a verified release response. the measurement channel allows flow; a sealed dead-end membrane can decay toward zero during a held pressure differential. do not assume a liquid barrier transfers a sustained signal. reject if release, cleanliness or pressure transfer cannot be demonstrated.[5][7]

### assembly window

jlcpcb lists economic at 255 ±5 °C and standard at 240 ±5 °C. both sensors have a 260 °C upper limit. that leaves **0 °C** and **15 °C** respectively against the published upper peaks. use standard as the basis for a process inquiry, not an accepted job. neither number is a measured component trace. no service change was made.[1][4][5]

| check | r1 • YTL | r2 • SDP36 |
|---|---|---|
| assembly | catalog conflict | catalog agrees with surface mounting |
| profile | 150–200 °C in 60–180 s; 200–217 °C at 1.5–2 °C/s; above 217 °C for 60–150 s; within 5 °C of peak for 20–40 s | one pass only, final pass; above 200 °C at most 150 s; liquidus below 220 °C, time above liquidus under 150 s, peak dwell at most 30 s |
| slopes | average from liquidus to peak ≤3 °C/s; cool ≤6 °C/s; 25 °C to peak ≤8 min | above liquidus: rise ≤3 °C/s, fall ≤6 °C/s |
| confirmation | stock and process correction required | full time trace, port protection, peg fit, reel floor life, production stencil and inspection required |

limits come from YTL p. 6 and the sensirion handling note p. 2, fig. 1 plus the current sensor sheet p. 7. a missing value is not a pass.[1][5][7]

require no-clean paste and no board wash. jlcpcb's default agrees, but the handling plan must also prevent contamination and mechanical stress during depaneling. require level 3 floor-life evidence, including the 168 h limit at normal factory conditions (≤30 °C, 60% relative humidity), or documented compliant recovery. no direct port pickup.[7][8]

### drawing and tolerance check

[svg](lands.svg) · [measured model bounds](land-review.csv) · [replay](geometry.py)

- board top view, x right and y down, zero at the body center for r2. reflect the sensor's bottom view vertically to align the missing upper-left peg and center chamfer with the recommended pattern. the **three** corner holes are locators, not pressure bores. do not copy the old central drill. the two top ports are marked low and high on the package drawing.[5]
- use the p. 7 non-solder-mask-defined recommendation: the mask must clear the copper. keep 16 perimeter lands at 1 mm pitch, each 0.40 × 0.75 mm. two exposed center lands, not one solid plane: 1.8 × 0.9 mm envelopes, 0.8 mm gap. center apertures are 1.6 × 0.7 mm envelopes with a 1.0 mm clear strip. leave the package die vent unobstructed. upper copper chamfer 0.30 mm; the pictured paste bevel is **not dimensioned**. 0.25 mm is an explicit study assumption, not a cut instruction.[5]
- the handling guide suggests 0.100 or 0.125 mm laser-cut polished stainless foil. 0.125 mm is also the comparator DDF example. review the actual stencil, including the other board parts. one-to-one peripheral openings have no lateral reserve for perfect paste containment on copper. no transferred volume or joint quality is claimed.[7][12]
- the screen uses aperture area divided by wall area and narrow width divided by foil thickness. at 0.125 mm, the smallest ideal area ratios are 0.745 for YTL and 1.043 for SDP36. width ratios are 2.0 and 3.2. these clear the general 0.66 and 1.5 guidelines but do not check registration, mask openings or the actual process.[11]
- peg fit is a separate risk. the maker's 0.70 mm nominal hole and 0.59 ±0.05 mm peg allow only 0.030 mm centered radial play at largest peg. the factory blog calls ±0.08 mm typical for non-plated holes; the capability table lists ±0.075 mm position. these are sensitivity inputs, not a contractual peg tolerance.[5][9][10]
- with independent x/y offsets, radial reserve is `(diameter − 0.08 − 0.64)/2 − hypot(0.075,0.075)`. the nominal drawing gives **−0.1161 mm**. a 1.00 mm trial gives **+0.0339 mm**, with 0.4051 mm to the nearest modeled copper at the opposite diameter extreme. that small reserve still excludes package pitch, placement, rotation, and machine errors. no drill enlargement authorized. require a supplier fit check on the three-pin pattern or reject the option.

### isolated signal check

`U5` has no `TM` pin. pins 12–16 stay unconnected. use p. 4 table 1, not the digital model. `C13` remains a local bypass; `R9` changes to a 130 kΩ load to ground. do not reuse the old digital-output wiring. no added processor pin is claimed: the two flags require hardware qualification before any downstream observation. verify spare gate availability or reprice.[5][12]

for a dry-air desk check only, the positive differential convention places ambient at high and the lower-pressure sample at low. the bidirectional square-root curve and three-resistor ladder give an illustrative 98.50 Pa lower crossing. ±1% resistors alone span 93.54–103.55 Pa. the original −100 Pa was **typical**, not an acceptance band. no equivalent onset is claimed. these values exclude offset, hysteresis, pressure transfer, filtering, temperature and sensor error.[1][5][12]

at 3.3 V the sensor alone takes 3.8 mA typical and 5.5 mA maximum per its table. this is a significant standby penalty versus the original 5 µA maximum quiescent specification. the first reliable sample may take 25 ms. do not treat a power-up transition as an event. an output short rising toward the rail crosses the observation window; an in-range stuck output can resemble a real signal. preserve the independent stops, release check and all other holds.[1][5]

## cost and other routes

| five-board consumption basis | r1 | r2 |
|---|---:|---:|
| draw section, excluding unpriced mechanics | $0.1651 | $30.5480 |
| board placements / assembly codes | 96 / 46 | 103 / 47 |
| electronics per board | $12.3726 | $42.7555 |
| electronics for five | $61.8630 | $213.7775 |

new parts cost **$30.3829 more per board**, including all seven added placements. the old sensor is removed, not added twice. layout, manufacture, setup, loaded feeders, inspection, any manifold and all other external work are excluded from these board figures. no price is a factory quote. the [pooled price checks](five-board-cost.csv) use the [r1 quantity model](../stage-1-r1/README.md), including four independent billing scenarios. unchanged external allowances in the workbook are context, not a proposal to attach a pack to this fixture.

- a lower-cost Sencoch `GZP6897A0.5KPW50K` is a 5 V example with the manufacturer's illustrated maximum reflow curve at 200 °C. not a match for the budgeted logic rail or normal standard profile.[14][4]
- an `LPS22HH` threshold interrupt compares against a stored reading, not a second pneumatic port. a common ambient step can look like a pressure change. no equivalence credit.[15]
- an optical flag and diaphragm would require an entirely new mechanical transfer and failure test. the inexpensive sharp `GP1S092HCPIF` also has a 240 °C maximum profile, below the 245 °C upper standard screen.[16][4]
- `NSL0100` still needs an external sensing element. it does not remove the sensor soldering problem.[17]

[18 assembly records](candidates.csv) · [search results](search-evidence.json) · [price and stock evidence](assembly-stock.json) · [source excerpts and document hashes](evidence.json) · [all nine holds](holds.csv)

the live check covered the sensor alternatives and comparator, plus the six supporting passive codes in the new section. stock checks use the smaller reading. shared codes are repriced across the entire board. other lines retain the r1 snapshot. all r2 board codes now show SMT in the captured catalog. no purchase, supplier inquiry, production upload, physical sample or reflow test occurred. r1 remains the cost target. r2 is not released.

## replay

from this folder, with r1 at its original sibling path:

```sh
uv run --no-project --with openpyxl python -B check.py
uv run --no-project --with shapely python -B geometry.py
python3 -B test_reflow.py -v
```

`check.py --release` must refuse (exit 2). `workbooks.py` uses xlsxwriter. `geometry.py --export` regenerates only the review views; `rsvg-convert lands.svg -o lands.png` renders the image. no netlist, placement or manufacturing films are included.

`reflow_check.py --help` describes how to check a real single-pass thermocouple csv. the maximum 1 s sampling interval and a 5 °C near-peak proxy for SDP36 are conservative **review conventions**, not maker guarantees. supply the actual alloy liquidus. samples are linearly interpolated without sensor error correction. the four tests run artificial boundaries only; no actual profile is bundled. a numerical screen cannot waive the factory, use and first-article checks.

Sources:
[1] https://file.icallin.com/static/lcsc/documents/2026-01-22/fa2eb09bb983524a9b942efd66802ecb.pdf — ytl • YLLCGQ-01-2718-DA1, pp. 1–6 (no revision seen)
[2] https://jlcpcb.com/partdetail/C49230424 — jlcpcb • YTL exact code, manufacturing class
[3] https://jlcpcb.com/help/article/smt-stencil-data-prepared-for-smt-orders — jlcpcb • assembly stencil generation, rules II and III.4
[4] https://jlcpcb.com/capabilities/pcb-assembly-capabilities — jlcpcb • production capabilities, economic then standard
[5] https://sensirion.com/media/documents/EEAE95FF/6667FEA3/DP_DS_SDP3x_analog.pdf — sensirion • SDP3x-analog v1.2, pp. 2–9
[6] https://jlcpcb.com/partdetail/C3253775 — jlcpcb • SDP36 250 reel, process and moisture
[7] https://sensirion.com/media/documents/E7205274/646DFE93/DP_AN_SDP3x_Handling_Instructions.pdf — sensirion • SDP3x handling v0.6 pp. 1–2, fig. 1
[8] https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service — jlcpcb • assembly service terms, cleaning
[9] https://jlcpcb.com/capabilities — jlcpcb • drilling, spacing and hole position
[10] https://jlcpcb.com/blog/npth-design-guide — jlcpcb • mechanical NPTH design guide, typical only
[11] https://jlcpcb.com/blog/stencil-aperture-design-geometry-area-ratio-tips — jlcpcb • stencil transfer rule of thumb
[12] https://www.ti.com/lit/ds/symlink/tlv7022.pdf — ti • SLVSDM5F, pp. 4, 8, 15, 24, DDF0008A (PDF pp. 26, 38–39)
[13] https://jlcpcb.com/partdetail/C2871502 — jlcpcb • TLV7012DDFR, DDF-8
[14] https://xonstorage.z8.web.core.windows.net/pdf/sencochsemiconductor_gzp6897a05kpw50k_xonlink.pdf — sencoch • GZP6897A v1.4, table 7 and fig. 6, distributor copy
[15] https://www.st.com/resource/en/application_note/an5209-lps22hh-mems-nano-pressure-sensor-stmicroelectronics.pdf — stmicroelectronics • AN5209 rev 2 §8.1.2, p. 19
[16] https://global.sharp/products/device/lineup/data/pdf/datasheet/gp1s092hcpi_e.pdf — sharp • GP1S092HCPIF D3-A00201FEN pp. 1, 4, 9
[17] https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2506041705_WXNSIC-NSL0100_C49023247.pdf — NSIC • NSL0100, external sensor input pin 1
