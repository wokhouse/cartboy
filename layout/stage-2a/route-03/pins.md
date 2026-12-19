# native sheet · review only

[editable sheet](Minimum.kicad_sch) · [PDF](Minimum.pdf) · [pin allocation](controller.csv) · [model and fault results](../../../bom/stage-2a/minimum-04/DESIGN_SPEC.md) · [source ledger](../../../bom/stage-2a/minimum-04/evidence/sources.csv)

`python3 -B check_sheet.py` here exports the sheet in a disposable copy and compares part codes, pin numbers, net groups, the controller table and local footprint names. the sheet uses `0` for return. local libraries and illustrative component bodies belong with the project. no released land patterns or stencil apertures.

- `U3` is the QSOP28 G8R6. pins 9, 10, 11 and 13 use A0/A1/A2/A6, not a sequential block. pins 25 and 26 are TX1/RX1. never drive an internal alias twice. reserve the two debug pins. verify actual PC3 option bytes, reset release, floating boot aliases and recovery with an isolated fixture. charge-only USB has no data connections. check source impedance, ADC acquisition, overvoltage and unpowered-pin injection before giving firmware credit for port detection. no peer or peer bias is fitted.
- `U4.1` uses the provisional open TM interpretation. the maker's conflicting ground/open instructions require resolution. validate the active level and timing at `U4.2`. `J2.1/2/3` is the project requirement, not evidence of an actual harness. these two items alone prevent pin freeze.
- `U7.1/2` and `U7.7/8` carry switched power. their passive pin types represent a pass element, not a power source. `U7.6` is open and pad 9 grounded. `U8/U10` use the DYY0014A land, `U9` the DCU0008A land. `J2` uses the mounting-side view, not the view looking into the plug. check connector hold-downs, exposed-pad treatment, stencil, wetting and the sensor opening before assembly.
- `P1/P2` are the output pair. `TP01–07` are unpopulated. `TP02` is a monitor only. `U5.4` controls charge, not inlet isolation. zero electrical rule findings do not establish a safe circuit. keep battery and heater disconnected.
