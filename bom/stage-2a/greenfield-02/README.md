# 2a · seven proposals, not a build BOM

[Combined register](proposal.csv) · [input](../greenfield-01/bom.csv) · [requirements](../requirements-01/README.md). Run `python3 -B check.py` here to regenerate. Gap numbers follow the original open-row order. All 12 reviewed, none closed. This is a cost-in-positions scenario, not a minimum or a qualified design.

72 base plus 81 proposed additions = 153 quantified onboard positions. 1 selected, 43 candidates, 109 held (including 28 with unknown MPN). 20 unquantified support rows are not placements. 13 pads and 14 external units separate. Reuse counted once with stricter holds; USB replaces one of three shunts, not all three. Specific shared packages or redundant new functions cannot be resolved from a role list. No live stock evidence added.

- [USB](usb/notes.md) +27. Dual shutters and a separate input stage are proposals, not requirements. Do not accept without evidence of physical coverage, source headroom and coordination with charge disconnect.
- [Thermal](thermal/notes.md) +9; [charge](charge/notes.md) +7. Need actual pack limits and sensor/lead design, valid startup and independent current interruption.
- [Level](level/notes.md) +12. Absolute limits are not requested-level verification.
- [Detection](detect/notes.md) +9; [stop](stop/notes.md) +17. Check as one chain: detection, retained trip and actual current decay before retry. Residual converter energy remains unresolved. No credit for separate partial checks.
- [Draw](draw/notes.md) +0 quantified, one probe, conditioning unknown. Process conflict open.

No changes to the baseline. No electrical qualification, schematic approval, ordering or energization. The useful next evidence is actual mechanical and pack specifications and controlled measurements on a representative unit, not another independent part-count pass.