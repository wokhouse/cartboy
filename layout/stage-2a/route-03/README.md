# route 03 · disconnect study

**hold. no fabrication or power.** this board adds an independent output switch, not an independent charger disconnect. it is not a production package. keep battery and heater disconnected.

[editable KiCad project](Minimum.kicad_pro) · [schematic](Minimum.pdf) · [board](Minimum.kicad_pcb) · [part index](parts.png) · [functional design](../../../bom/stage-2a/minimum-04/DESIGN_SPEC.md) · [pin review](pins.md)

[![labeled front view](map.png)](map.png)

## what changed

[route 02](../route-02/README.md) has 44 placements on 36 × 40 mm. this trial keeps the controls and bare contacts, replaces the battery header and adds the 21-position cutoff. the new 46 × 40 mm bounding box takes 27.8% more area. this is one layout, not a minimum size. components are on one face. internal layers 1 and 2 are solid-return pours. the outer layers carry the signals and power.

`J2` is the three-circuit JST AUH header. `+`, `T`, `−` are design assignments. the off-board harness, pressure path and sensor polarity remain unverified. `TP02` is a monitor, not a supply. `P1` and `P2` are bare solder points. the front legend names the functions. [all reference numbers](parts.png) are a separate overlay. component bodies are for orientation, not tolerance data.

## electrical checks

run `env -u PYTHONPATH /usr/bin/python3 -B layout/stage-2a/route-03/verify.py` from the checkout with KiCad 10, system `pcbnew`, libngspice, `uv` and cached `shapely==2.2.0`. the verifier works on a disposable copy. it enables normally ignored checks and compares the plots before and after refilling both planes. [measurements](measurements.json) come from the saved files. [negative controls](controls.py) break the pack feed, bridge both orientation pins and bridge the new disconnect in memory.

- 65 placements, nine contacts, 278 numbered terminals in 71 groups. two unnumbered connector anchors are isolated. no stencil or placement output. 783 trace segments, 156 through vias. the checked exports have zero netlist differences, rule violations or open connections. neither a rule check nor a model current establishes assembly yield or physical safety.
- the front current path stays on the face from `J2.1` to `U1`, `L1`, `U7` and `P1`. each short `U7` lead uses a 0.24 mm neck. the two input pins and two output pins share the respective trunks. do not add their conductances as if the full runs were parallel. measure joint sharing, switch drop, neck temperature, the return and the one-open-joint case. the 35 µm strip calculation excludes solder and spreading. even a uniform 0.38 mm outer strip at the high current corner gives a 46.1 K sensitivity estimate. not a junction or board temperature prediction.
- both inner plots cover the projected `U1`, `U5`, `U6`, `L1` and `L2` rectangles. simulated removal of any one ground barrel leaves 41 selected lands with another connection. [the same report](measurements.json) lists lands without redundancy. this does not test a cracked trace common to both vias, a missing weld, or a shared sensor fault.
- the inherited `U4` annular land has only 0.225 mm nominal drill-to-copper distance. this is below the earlier 0.25 mm screen even with no rule finding. the first placement also puts a via in the rear seal and conflicts with the trial access envelopes. these are mechanical failures, not proof of process acceptance.

see [faults](../../../bom/stage-2a/minimum-04/faults.csv) for the frozen-command test, automatic restart within a still-open window, and a grounded charge-enable input. the board itself has no preheat path. no production firmware, charge isolation or proven deadline.
