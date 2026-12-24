# CARTBOY 2c.39 · upright title

[Title detail](title.png) · [Front](front.png) · [Both faces](proof.png) · [Locator](locator.svg) · [KiCad](../pocket-39/Pocket.kicad_pro)

The front now reads CARTBOY once. All seven letters keep their original stroke paths, with the slant removed and spacing tightened. `39R` is the 2c.39 board revision, not a firmware number. Its bottom sits 0.5552 mm above the wordmark baseline, separated horizontally from the Y by 0.3613 mm. The printed revision is 1.16 mm tall with a 0.16 mm stroke. The old bottom stamp is gone. The air guide, controls, service marks and rear artwork are unchanged.

## Verification

From the project root run `bash layout/stage-2c/check-39/verify.sh`. It uses the [2c.38](../check-38/README.md) toolchain, checks the old board as a negative control, rebuilds the new art in scratch, runs KiCad ERC, DRC and refill with schematic parity, and checks plotted output. `test_art.py` reads the 45 strokes as seven letters on an upright grid. `test_delta.py` checks the empty footer, actual ink separation and header placement, compares the other 14 films/drill files (apart from timestamps and the project revision header), and checks that no front pixels outside those two areas or rear pixels changed. [Geometry](results/delta.json) · [Printed labels](results/legend.csv) · [Text glyphs](results/glyphs.csv) · [Part key](results/key.csv).

The [2c.36 engineering holds](../check-36/gates.csv) and 2c.37 print-spread review still apply. Artwork review only. No supplier upload, order, assembly or power. `--release` exits 2.
