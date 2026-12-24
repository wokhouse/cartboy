# CARTBOY 2c.38 · front artwork

[Front](front.png) · [Both faces](proof.png) · [Find a part](locator.svg) · [KiCad project](../pocket-38/Pocket.kicad_pro) · [Measurements](results/delta.json)

Removed the seven decorative crosses around the top wordmark. Replaced nine radial dashes with one unfilled circle centered on the actual U104 air hole, not the component origin. The small front footer reads `CARTBOY  38R` and sits slightly lower to clear the circle. All other labels, the separate A-button accent, service marks, and rear portrait and smoke remain in place.

The circle is front ink only. It has a 4.08 mm outside diameter and 0.17 mm stroke. Its inside edge clears the 0.50 mm bore by 1.62 mm and the reserved 1.80 mm radius by 0.07 mm. The nearest other ink is 0.1798 mm away. No hole, seat or seal dimensions changed. The guide does not specify the mating gasket.

[Lettering](results/legend.csv) meets the [2c.37](../check-37/README.md) minimums on both faces: 1.00 mm nominal height and 0.15 mm stroke. The [character check](results/glyphs.csv) separates the polarity signs and hyphen from letters and digits. Check L101 and L102 for print spread on a factory proof, as before.

## Verification

From the project root run `bash layout/stage-2c/check-38/verify.sh` with the 2c.37 toolchain. Work from a copy when opening the sealed design in KiCad. The verifier rebuilds from 2c.37 in scratch, checks that the control fails the new art test, then compares every unchanged board record and the component key. Only the front silkscreen changes across 15 fabrication plots and drills after timestamps and revision headers are excluded. The rear image is byte-identical. `air.py` checks both native Gerber half arcs against the drill coordinate and the stroke width before separating the ring from straight strokes. The test rejects a broken half arc and a wrong center offset.

**Review only.** No upload, order, assembly or power. The [electrical and manufacturing holds](../check-36/gates.csv) remain in effect, with only the lettering size corrected as of 2c.37. `--release` must exit 2.
