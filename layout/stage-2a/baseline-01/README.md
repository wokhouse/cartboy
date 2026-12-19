# 2a · baseline 01

Open [Minimum.kicad_pro](Minimum.kicad_pro) in KiCad 10. The [board](Minimum.kicad_pcb) and [schematic](Minimum.kicad_sch) use the same 45 parts as [minimum-02](../../../bom/stage-2a/minimum-02/DESIGN_SPEC.md). Keep the local libraries and `Shapes/` beside the project. You can also open the [schematic PDF](Minimum.pdf).

**Review only. Do not order, build or power this board.** It has no traces, vias, copper zones or paste apertures. All footprints exclude machine placement exports. The lines between pads in the editor show intended connections, not copper.

[![Component view and reference map](preview.png)](preview.png)

## What fits

The trial outline measures 36 × 40 mm with 1.6 mm corner radii. All parts fit on the front. The nearest two placement boundaries, `R3` and `RN1`, have a 0.11 mm gap. This is a gap between courtyard centerlines, not an assembly tolerance or a routing channel.

The 20 local 3D models illustrate 45 package positions. They do not specify heights or mating geometry. The USB shell extends 0.5 mm beyond the lower edge in this trial. The map shows the space around each part, not the exact body size.

- [parts.csv](../../../bom/stage-2a/minimum-02/parts.csv) defines the population. The nine bare contacts add no components.
- `TP01` to `TP07` mark ground, rail monitor, data, clock, reset, TX and RX. `P1` and `P2` correspond to `P+` and `P-` in [terminals.csv](../../../bom/stage-2a/minimum-02/terminals.csv).
- `J2` uses logical names only. Do not infer the pack pinout from pad positions. The harness polarity remains unknown.
- `U4` has a separate air hole. The model assumes an open `TM` and an active-high `GATE`. The pressure path and the `SW2` cover mechanism need physical checks.

This study excludes the [external items](../../../bom/stage-2a/minimum-02/external.csv), game electronics, preheat and extra protection circuits. It does not establish independent shutdown or safe charging. Keep the cell and heater disconnected.

## Check the baseline

Run these commands from the repository root. The board check uses KiCad 10, its Python module `pcbnew` and `sha256sum`.

```sh
(cd layout/stage-2a/baseline-01 && sha256sum --strict --quiet -c SHA256SUMS)
/usr/bin/python3 -B layout/stage-2a/baseline-01/check.py
bash bom/stage-2a/minimum-02/verify.sh
```

The first command checks the saved snapshot. The second compares a fresh schematic export and the board against 201 model terminals. It checks 41 shared nets and 14 isolated pins. KiCad reports 146 unrouted connections and no other findings. The last command runs the original simulation, not a simulation of routed copper.

## Pattern references

All land patterns are provisional. The [source index](../../../bom/stage-2a/minimum-02/evidence/sources.csv) identifies the exact drawing revisions. Page numbers below count PDF pages from one.

- `U1`, `U2`, `U5`, `U6`: TI example layouts DMQ p. 33, DCT p. 23, DLH p. 30 and DSK p. 25. `U5` and `U6` include pad 11. The study omits thermal vias.
- `U3`: WCH p. 38, QSOP28. `U4`: YTL p. 4 and the [matching archived ring geometry](../../../archive/stage-1/layout/stage-1-s/review/Cart.pretty/U5.kicad_mod). The ring is pad 4. The 0.50 mm hole has no electrical connection.
- `J1`: HRO p. 1 and the KiCad `HRO_TYPE-C-31-M-12` pattern. The model counts 12 tails and four shell lands. `J2` uses the 43650-0324 pattern dimensions, not a verified cavity assignment.
- `SW1`: XKB p. 1, A/B and C/D. `SW2`: [Panasonic ESE18](https://industrial.panasonic.com/cdbs/www-data/pdf/ATB0000/ATB0000C8.pdf) p. 2, drawing 1, without bosses. Two pads on `SW2` and two on `J2` are mechanical only.
- `D1`: Everlight p. 9. `Q1`, `L1` and `L2` use trial dimensions from matching archived parts `Q2`, `L2` and `L1`, respectively. Other passives use nominal chip or array patterns. No stencil or assembly process has approval.
