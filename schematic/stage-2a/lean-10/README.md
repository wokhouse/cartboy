# 2a · lean 10 · schematic only

[Drawing](Minimum.pdf) · [editable project](Minimum.kicad_pro) · [schematic](Minimum.kicad_sch) · [58 parts](../../../bom/stage-2a/lean-10/parts.csv) · [review and limits](../../../bom/stage-2a/lean-10/DESIGN_SPEC.md)

No board layout or build approval. Keep the battery and heater disconnected. The [08E board](../../../layout/stage-2a/lean-08/README.md) uses a different selector and pin map.

Open this project inside the checkout with KiCad 10. It uses the pinned `Trial65` symbols and trial footprints from `08E`, plus the standard `Resistor_SMD` and `Capacitor_SMD` libraries. The four-pair array symbol shows terminal pairs, not the package shape. `RN11` uses the convex array footprint. Check the land patterns before placement.

Run `bash bom/stage-2a/lean-10/verify.sh` at the repository root to check the saved schematic against a fresh capture and export.