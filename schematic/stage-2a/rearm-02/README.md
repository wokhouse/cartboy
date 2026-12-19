# rearm-02 stops two retries but can miss a port veto

**hold.** keep the cell and heater disconnected. do not order, build, route or power this revision. the [03c board](../../../layout/stage-2a/route-03/README.md) has neither revision of the stop circuit.

[schematic](Minimum.pdf) · [KiCad project](Minimum.kicad_pro) · [review](review.md) · [pin map](terminals.csv) · [parts](parts.csv) · [workbook](non-passive-bom.xlsx)

## what changed at the load

the [previous review](../rearm-01/review.md) found two ways to regain output without releasing pressure. the [matched replay](faults.csv) keeps pressure high, drops enable and restores it before timeout. each row tests one fault. the model calculates voltage across an inert load. no measurements.

| fault | retry on 01 | retry on 02 | fresh draw on 02 |
|---|---:|---:|---:|
| `U11.10` stays low | 2.0734 V | 0 V | 2.0734 V |
| `U10.13` pulses low while enable is low | 2.0734 V | 0 V | 2.0734 V |

on both retries the regulator still produces 2.1327 V. the output switch stays off. [normal operation](normal.csv) repeats all 145 controller samples and reaches all three presets. the [03c control](events.csv) still restarts on a plain enable cycle.

`U10.13` now clears the first latch when enable falls after a start. `U8.6` turns on `Q2` to clear the second latch. a new pressure edge must sample idle before the next enable edge can start a timer. `U11` retains its separate stop memory. `RN5` sets the comparator reference and couples the pressure signal to the second clear input. the [register check](check.py) accounts for nine changed pins on retained parts, new `Q2` and `RN5`, and removed `R17`.

## why this revision stops here

- with pressure and enable held, an open `Q2` defeats the independent stop on either configuration pin or bus voltage. the [power study](power.csv) gives 0 V with the clamp intact and 2.0734 V with it open. this tests a frozen command. it does not show that healthy software permits simultaneous heat and charge.
- sensing enable at the regulator can detect a local enable drop. it cannot detect loss of regulator power. the load returns to 2.0734 V on supply recovery with logic still alive. a false timer-clear pulse can also start a new window. [review traces](review.md).
- the [five decisions](outcomes.json) remain open. an electrically silent plug still looks empty. the thermal screen misses both limits. a wrong selector changes modeled power from 3.071 to 4.386 W. a false pressure signal can still start a draw. grounding charger enable defeats charge inhibition.

**next electrical decision:** separate port cancellation from the single clamp and make loss of actual output revoke permission. require a valid fresh draw as well as the failed-start controls. a charge-feed break alone strands the depleted controller. the decision must include logic power and a valid temperature reading before charge permission. [future observations](fixture.csv) name schematic pins, not approved test access or a bench procedure. no measured limits or release authority exist here.

## parts and cost

68 placements, 17 non-passives, 13 semiconductor packages excluding the LED, 33 codes and nine bare contacts. the clamp and divider cost one net placement over 01. that puts 02 three above the 65-site review line. non-passives cost $9.4615 per board consumed, above the $8 review line. the timer, charger and regulator cost the most.

[archived five-board pricing](pricing.csv) gives $10.4356 consumed or $11.8509 per board with modeled loss and minimums. the pooled increase over 01 is $0.0688 per board. both additions use existing codes. no current stock or quote. board, assembly, setup, freight and [external hardware](../../../bom/stage-2a/minimum-04/external.csv) are extra. the `U4` test pin, process and signal behavior, controller reset option and pack wiring still need confirmation. `Trial65` names the inherited library, not the placement count.

## replay from the repository root

```sh
bash schematic/stage-2a/rearm-02/verify.sh
bash schematic/stage-2a/rearm-01/verify.sh
bash study/stage-2a/verify.sh
```

the first command checks the source seals, exports the schematic again and compares 303 numbered pins in 77 groups. it repeats the electrical rule check with skipped classes enabled. it runs the behavioral models and checks the workbook and release refusal. the next two commands replay the prior controls. use KiCad 10 CLI, Python, libngspice and the offline `uv` caches for `openpyxl` and `xlsxwriter`. see [the milestone](../../../MILESTONE.md) for the additional 03c dependencies.

success means that the evidence reproduced. `python3 -B schematic/stage-2a/rearm-02/acceptance.py --require-release` must exit 2. no firmware, layout or manufacturing files accompany this sheet.
