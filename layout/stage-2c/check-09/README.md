# Pocket 2c.09 · R1.2 corners

[KiCad project](../pocket-09/Pocket.kicad_pro) · [before and after](../pocket-09/corners.png) · [front](../pocket-09/front.png) · [back](../pocket-09/back.png) · [electrical and assembly holds](../check-08/README.md)

The four outside corners have a **1.20 mm radius**. In KiCad 10 select the outer rectangle on `Edge.Cuts` and edit its corner radius. Its bounds are still 34.50 × 56.733333 mm. The display slot is separate and unchanged. Retain the rounded rectangle: on this board four separate arcs produced a 0.000033 mm endpoint mismatch in the lower Gerber corners. The single object plots a closed outline with four arcs. Its bottom arc centre offsets round by 0.000033 mm.

The nearest via is at (1, 1) mm from the top left. Its 0.30 mm copper radius leaves 0.617 mm to the curve. A 1.5 mm corner would leave only 0.493 mm, below the 0.50 mm rule. No components, tracks or vias moved. All 118 fitted fabrication outlines stay clear of the corner cuts. After refill the only changes in plotted copper are within 2 × 2 mm of the four corners. The smallest nominal outer-edge gap on the four SVG plots is 0.5005 mm. This is artwork, not a manufacturing tolerance.

Run `bash layout/stage-2c/check-09/verify.sh` with the [2c.08 dependencies](../check-08/README.md#replay). It rebuilds in scratch, checks the profile and slot, compares both drill files, positions, mask, paste and legend, and repeats ERC, DRC, schematic parity, connectivity, USB return and J2 stencil checks. [128 nets](../pocket-09/report.json) remain connected after subtracting holes. The renders are hash-pinned, not regenerated. No new assembly or electrical qualification. **Hold the order. Keep the battery and load disconnected.**
