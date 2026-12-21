# Pocket 2c.13 · component and marking checkpoint

**Not a production freeze.** This is the last rectangular-envelope comparison with R1.20 corners. Use [2c.14](../check-14/README.md) for the concentric outline, current STEP, drawings and [searchable assembly book](../check-14/assembly.pdf). The [2c.13 project](../pocket-13/Pocket.kicad_pro) isolates the assembly changes from the corner reroute. Do not order the 2c.12 list.

## What changed after checking the drawings

- **R9 and R10, USB series termination.** The value field said 27R, but `0402WGF2700TCE` / `C25099` actually buys **270 Ω**. The schematic fields, board fields and [parts list](../pocket-13/parts.csv) now specify `0402WGF270JTCE` / `C25100`, **27 Ω**. Same 0402 site. The manufacturer coding rule and USB requirement are in [08](reviews/08-resistors.md). [Old](evidence/C25099.json) and [replacement](evidence/C25100.json) retain the search, detail and page checks. `audit.py` rejects the previous description on both refs even if code and MPN agree. A code lookup alone would have missed this.
- **L102, rear choke.** The fitted copper already expected terminals left and right. The assembly outline and the 3D proxy instead showed a vertical axis. Kept the pads, nets and native rotation, corrected B.Fab, library, model ledger and proxy to the [FXL0630 drawing](reviews/06-sensor.md). The replacement block uses nominal 7.00 × 6.60 and max height 3.00 mm. See `model.py`. In 2c.14 the STEP gauge checks the two actual terminal solids, not just the body. Require a placement overlay before trusting the reel rotation.
- **Labels.** 24 native strings and 22 index marks replace the scattered library ink. The front marks Up/Down/Left/Right, A/B, Select/Start, game-only power and travel, SD, SWD and revision. Rear: Boot/Reset, speaker, LCD, controller service, output polarity and battery order. `T` means the pack thermistor. The game slider is **not** battery isolation. Speaker contacts are a driven pair, not ground. Keep component references off hidden pads, the display and the pressure seat; the assembly book identifies even the smallest passives. The board dots mark **pad 1**, including the winding cue on L1, not generic tape-feed arrows. The original missing-ink findings in the eight reports describe 2c.12.

## What was actually checked

The eight reports below reviewed `pocket-12` at `9700a71ba9550e0046b69cda9d70c3e778d8f916`, local tag `pocket-2c.12-checkpoint`. Each report lists the exact references, drawing URLs and evidence gaps. They are the **input** findings, not eight approvals of the changed board. The audit carries them forward only after comparing the placements, pin mapping and geometry. Part-family guidance, nominal drawings and simplified 3D solids do not establish fit across tolerances, feed orientation, yield or power behavior.

| Evidence | Scope | Remaining issue |
|---|---|---|
| [01 · switches](reviews/01-switches.md) | SW1–SW11, asymmetric contacts, pegs, direction and travel | SW1 retention gap; low-current use and side-key stroke |
| [02 · ports](reviews/02-ports.md) | J2–J5, J102, both Type-C orientations, cable and plug views | actual flex shoulder and latch sweep, shell process, harness order |
| [03 · core](reviews/03-core.md) | U1–U3, Y1, L1, L2 | U1 regulator loop, L1 orientation, exact U3 land drawing |
| [04 · interface](reviews/04-logic.md) | U4, U5, U7, U117, Q1, D1 | lead overlap and stencil exceptions, off-state and control limits |
| [05 · power](reviews/05-power.md) | U101, U103, U105, U106, Q101 | U101/U105 land openings, U106 return, exposed pads |
| [06 · pressure and indicator](reviews/06-sensor.md) | U104, D101, L101, L102 | TM strap, vent/reflow, winding application and reel indexing |
| [07 · capacitors](reviews/07-caps.md) | all fitted capacitors | C16 recommendation, C21–23/C102 toe margins and height, effective capacitance |
| [08 · resistors](reviews/08-resistors.md) | all fitted resistors and arrays | R9/R10 fixed above; verify array type, pad mapping and solder allowance |

**SW1 addendum.** A second check against [Littelfuse / C&K, PCM Series, revised 03/14/25, p. 2](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-pcm-series-datasheet?assetguid=d2f6a96c-7a9a-4c4e-a5aa-4fe3075dffe5) reproduced the 2019 finding. PDF SHA-256 `6a758d151b7eee7f8cd59594bd92cfec4c9b1470e0743094f185f19e7ac2a868`. The 1.13 mm callout is the **inside gap**, not the center spacing. At the existing 1.41 mm gap the leads are not proved to miss; nor is full overlap proved. The peg fit alone cannot key the part. See page 3 of the assembly book and the [unsent questions](../check-14/questions.md).

### Reconciliation and limits

[inspection.csv](inspection.csv) lists all 118 fitted placements (66 front, 52 rear), 54 exact catalog codes and the report responsible for each. It includes viewed-face coordinates and native KiCad angles, **not** machine rotation corrections. [contacts.csv](contacts.csv) includes each physical land, repeated pad, anchor and open contact. `pins.csv` has 544 distinct electrical pin keys; all match the schematic export and native board. No reversed electrical pair was identified. JLC's final placement proof and a physical first article are not available.

[Description snapshots](evidence/descriptions.jsonl) record the page title, public URL, retrieval time, hash and description of every selected code plus rejected `C25099`. All 85 passive placements also have the required nominal value token in the corresponding catalog description. This supplements, not replaces, the JLC search/detail/page snapshots for [retained codes](../check-08/evidence/01-parts.jsonl), [newer J2](../check-10/C19273934.json) and the two resistor candidates. Times are per record. This is not a live allocation, price quote or process approval. In particular, U104 is still classified as wave soldering in the catalog despite its surface pads.

The [film comparison](unchanged.csv) excludes only revision and generation headers: both drill sets and all nine non-legend Gerbers are unchanged from 2c.12. The exported positions are byte-identical. `printcheck.py` matches every legend stroke to plotted coordinates and measures the mask, via holes, seats, model bodies, cut edges and other marks on each side. It does not model registration errors, a factory order stamp or ink clipping at production. Local stock-library derivatives in these revisions remove only the default 0.12 mm silk graphics. Attribution: [KiCad Community, 2026](https://gitlab.com/kicad/libraries/kicad-footprints), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with [KiCad library exception](https://www.kicad.org/libraries/license/); same terms for those derivatives. Input template hashes in `templates.json`.

Run `bash layout/stage-2c/check-13/verify.sh` from the repository. This uses KiCad 10.0.6 with the exact stock footprints, the KiCad Python environment and the offline uv packages in the script. It first checks the older files and verifies that the previous design fails the new tests. It regenerates into scratch only. `check-14/verify.sh` includes this replay.
