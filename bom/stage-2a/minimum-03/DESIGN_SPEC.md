# minimum-03 · usb power and heating

**review only. keep the cell and heater disconnected.** this is a host simulation, not firmware or a hardware cutoff.

[board map](../../../layout/stage-2a/route-02/map.png) · [schematic](../../../layout/stage-2a/route-02/Minimum.pdf) · [parts](parts.csv) · [workbook](non-passive-bom.xlsx) · [pin map](terminals.csv) · [trace](trace.csv)

## what the controller can detect

this revision replaces the cover assumption in [minimum-02](../minimum-02/DESIGN_SPEC.md). the functional rule is no heat while charging. the controller also blocks heat when it detects a source that cannot charge the cell. it does not wait for a charge status indication. it keeps the output off after the cell reaches full charge if the source remains present.

`U3` (`CH32X035G8R6`) samples these three inputs at a nominal 3.3 V reference:

| observation | signal path | model stops a draw at |
|---|---|---|
| usb power | `J1.2/.11` → `R7/R8` → `U3.13` | 620 counts, nominal 0.50 V at the pin or 1 V on the bus |
| first configuration pin | `J1.4` → `U3.10`, `R9` to ground | 186 counts, nominal 0.15 V |
| second configuration pin | `J1.10` → `U3.11`, `R10` to ground | 186 counts, nominal 0.15 V |

any one indication stops a draw. missing or out-of-range usb codes also block both commands. a valid-looking zero can still mask a fault. the thresholds are model choices, not guaranteed physical trip voltages. a loose passive cable can give the same three readings as an empty port. `dead-plug` shows this case during an active draw. the circuit cannot prove physical absence. this electrical rule does not meet the earlier [physical occupancy test](../requirements-01/matrix.csv).

`U3.4` (`PA12_PC14`) and `U3.23` (`PB8`) have no connections. keep both functions on the shared lead inactive. the spare element of `RN4` has pin 4 open and pin 5 at ground. the other three elements still bias the charger and logic controls. the [external hardware](external.csv) has no port cover.

## stop before charge

`U3.17` drives the output enable at `U1.1`. `U3.21` drives `Q1`, which pulls `U5.4` low to permit charging. the [controller model](control.py) checks the usb inputs before it processes a draw or a level change.

1. on a detected connection during a draw, the model withdraws both commands on its next sample.
2. it checks the source again on the following sample, 10 ms later in the model. it permits charging only with an indicated 4.6–5.35 V bus and one configuration pin in the 0.76–1.97 V range. the other pin must read below 0.15 V. the model only covers the controlled 5 V source. it does not establish usb compliance.
3. if either configuration pin remains active after bus power fails, heating stays off. when all three readings fall below their thresholds, a held draw cannot restart the output. the model must see the draw input go low before it accepts a new request.

## evidence and limits

[ngspice](board.py) solves 65 states before and after the controller decision. the [trace](trace.csv) uses positive current for cell discharge. the [charge curve](charge.csv) uses positive current into the cell. all 11 powered states and both configuration-only states have zero modeled load power after the decision. `attach-stop` starts with enable high. `attach-charge` is the next sample, not a measurement of switch timing or stored energy. the [input tests](test_usb.py) also check 900 combinations of bus and configuration readings at two successive samples.

the [grid](grid.csv) and [pressure model](pressure.csv) use the earlier inert load and sensor assumptions. [results](results.json) count 44 placements, including 11 non-passives, plus nine bare contacts. [pricing](pricing.csv) reuses [archived observations](evidence/catalog-origin.csv), not current stock or quotes. `U4` still needs process confirmation. see the [source index](evidence/sources.csv) for the controller, charger and sensor documents.

run `bash bom/stage-2a/minimum-03/verify.sh` from the project root with Python and `libngspice.so.0`. the [board review](../../../layout/stage-2a/route-02/README.md) checks actual routed connections separately. a stalled controller can keep the output on. a command to charge is not evidence of current into the cell. preheat, explicit unlock, independent interruption, physical qualification and firmware stay outside this model.
