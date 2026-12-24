# CARTBOY 2c.37 · silkscreen review

[KiCad project](../pocket-37/Pocket.kicad_pro) · [Board](../pocket-37/Pocket.kicad_pcb) · [Front and rear](proof.png) · [Find a part](locator.svg) · [Position key](results/key.csv)

**Lettering passes the two requested dimensions. Manufacturing and power remain on hold.** The board and lower front stamp identify the artwork as 2c.37. The schematic, footprints, parts, copper, drill pattern, masks, paste, outline and component placement stay at [2c.36](../check-36/README.md). No upload package. The inherited [review gates](../check-36/gates.csv) still apply. This changes the short-lettering item in FAB36 only. It does not resolve the U104 process or drawing, J102 body clearance, J4 soldering or any electrical or fit check.

![Red and white proof from the actual legend plots, front and rear viewed from the component side](proof.png)

## Reading the board

The part numbers do not always sit beside their components. In particular, **J102** is in the reference row above the rear slot. The PH connector itself remains at the bottom beside `BAT`, `+` and `−`. Those three marks did not move. The two probe lands still have the `T` mark. Use the [locator](locator.svg#J102) in a browser: point to a part, tap its tag or tab to it to highlight its printing. [The key](results/key.csv) uses each face as viewed from outside, in mm from the top left. Do not use legend positions for assembly.

## Measurements

JLCPCB support specified 1.0 mm minimum lettering height and 0.15 mm minimum stroke in its Dec 24 PT reply. See also the [process table](https://jlcpcb.com/capabilities/pcb-capabilities). This is a drawing check, not physical print approval.

- The 2c.36 control fails: 156 nominally short labels, 136 with printed word span below 1.0 mm. This revision raises all 156 and retains all 187 labels plus four polarity symbols. It moves 145 text objects, including 45 rotations. The layout keeps the 757 graphic segments, including the wordmark, portrait, smoke and 28 pin-one marks.
- The minimum nominal height is 1.00 mm. The shortest of 562 individually separated letters and digits measures 1.14996 mm across its plotted ink. All legend pens are at least 0.15 mm. The raw [word screen](results/legend.csv) also measures symbols: two minus signs and one plus sign span less than 1 mm. They are not short letters. [Individual measurements](results/glyphs.csv) include these signs and the USB-C hyphen separately.
- The old `L2` ink joined the two characters. Six labels got more width: `L1`, `L2`, `L101`, `L102`, `SW3`, `SW7`. The closest adjacent characters now have a 0.0329 mm geometric gap. Check printed separation on the supplier proof, especially `L101` and `L102`. The stroke minimum is not a promise about ink spread.

Minimum clearance in mm, over all text and graphics:

| Face | Outline or slot | Mask opening | Bore | Nominal body | Reserved seat |
|---|---:|---:|---:|---:|---:|
| Required by this check | 0.30 | 0.15 | 0.08 | 0.10 | 0.05 |
| Front | 0.30768 | 0.15143 | 0.08214 | 0.10768 | 0.07430 |
| Rear | 0.30100 | 0.15214 | 0.08109 | 0.10768 | 0.05390 |

## Reproduce

Run `bash layout/stage-2c/check-37/verify.sh` from the project root. Use a copy if opening the project in KiCad. The verifier uses KiCad 10.0.6 and the same MCP and geometry Python environments as 2c.36 (`KICAD_MCP_PYTHON`, `GEOMETRY_PYTHON`). `--release` stops with status 2.

[Placement](placement.json) fixes the selected KiCad text UUIDs at `[x, y, angle]` in front-view mm from the board origin, also for rear text. The layout search tested offsets and quarter-turns against enlarged obstacles, then selected non-overlapping locations. Replay uses the saved positions, not the search. It regenerates and refills a private copy, compares the final file, checks the control fails for the expected reason, compares the exported Gerber strokes with the native graphics and SVG text paths, and measures each connected character in its own writing direction. Both sides keep their original mirror flags. The [comparison](results/delta.json) permits text edits and the board revision only. Of 15 plot and drill files, only the two legend images differ after excluding timestamps and revision metadata. The inherited native reader compares J102 to 2c.35; the separate 2c.36 comparison confirms that no component moved in 2c.37. All temporary fabrication outputs stay in scratch.
