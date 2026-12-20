# vape 14 · 36 components for normal operation

[pcb](../../../layout/stage-2a/vape-14/Minimum.kicad_pcb) · [schematic](../../../layout/stage-2a/vape-14/Minimum.pdf) · [parts and roles](parts.csv) · [pins](terminals.csv) · [controller](../../../firmware/stage-2a/vape-14/controller.c) · [results](results.json) · [source index](sources.csv)

This is a circuit for review, not a build release. Keep the battery and heater disconnected. Do not use firmware for a different board.

## What each group does

| Function | Fitted | References |
|---|---:|---|
| Regulate the output at three levels | 8 | `U1 L1 C1 C2 C4 R1 R4 RN9` |
| Read pressure | 2 | `U4 C9` |
| Control the output, read signals and show status | 10 | `U3 SW1 D1 U17 C6 C7 C8 RN2 RN3 RN13` |
| Accept USB power, charge and connect the pack | 11 | `J1 J2 U5 Q1 RN4 RN11 R11 R12 C10 C11 C12` |
| Supply the logic at 3.3 V | 5 | `U6 L2 C13 C14 C15` |

The 36 sites include 11 non-passives and 25 passives. Seven of the 11 are semiconductor packages apart from the indicator. Each resistor array counts once. No empty component sites or spare protection footprints contribute to the count.

This circuit does not require the rest of [feature 13](../feature-13/parts.csv). `J2.1` supplies `U1.6` directly. `U5.SYS` supplies `U6` even before a charge request. `U3` handles both requests on one output. The game processor, protected pack, harness, socket, seals and air path are external.

The [36-site subtotal](../core-12/parts.csv) counted the right functions but left some pins without a path. This board keeps 33 of those exact sites. It reallocates `RN1` and `RN5` to `U17` and `RN13`. The other arrays absorb the bias and divider functions. `Q1` uses one dual transistor instead of a single transistor.

- `U17` connects four live signals only when the controller requests a sample. Direct connections could drive an unpowered controller during normal insertion.
- `RN13` supplies the upper leg for bus detection and three input drains. `RN11` supplies two separate USB terminations and two lower legs.
- `Q1.1` controls the charger through `Q1.6`. USB power at `Q1.3` pulls the converter enable low through `Q1.4`, including during preheat. `RN3` limits the current from the controller during that transition. No second controller or external event sequencer is present.

## What the controller does

The [host tests](../../../firmware/stage-2a/vape-14/test_controller.py) use 5 ms scans. A long press at rest toggles the lock. One tap selects the next level. A pressure edge requests a draw. Two taps request one timed low preheat. A press or pressure cancels preheat. A held button cannot request continuous output.

`U3.23/.22` set the two level bits before `U3.24` requests output. Only `buck_en` disables the converter, not the level bits. `U3.16` reads the regulator status, not load current. The controller needs internal pull-ups on the button and regulator status inputs. `PC3` needs external reset mode and its internal pull-up with `C8`. Keep the secondary functions on shared pins inactive.

The [DC model](bench.py) uses an ideal regulator, a 20 mΩ lead loop and inert resistors across the [reference range](../../../references/cartridge/cartridge.md). It assumes sufficient input voltage. For 1.3 Ω:

| Code | Output | Across resistor |
|---|---:|---:|
| `11` | 2.341 V | 2.306 V |
| `10` | 2.678 V | 2.637 V |
| `00` | 3.015 V | 2.969 V |

`01` duplicates the middle level. These are simulation results, not settings for a cartridge. The tests do not measure startup, stability, loss under load or temperature.

## What the controller reads

`PB12` enables all four channels of `U17`. `C7` bypasses this switch. `C6` stays at the controller. The physical driver must wait for the inputs to settle. The analog checks use nominal resistors, 2 Ω switches and a 3.3 V reference.

- At 3.7 V, the pack input reads 0.934 V, not half the pack voltage. `RN11.3–6` loads the divider when the switch closes.
- At 5 V, the bus input reads 0.243 V. Either configuration pin or bus voltage inhibits draw and preheat. A passive cable with no electrical signal remains invisible.
- The charger uses `R11` for the 4.1 V and 500 mA class. The charge request requires a higher current advertisement. `R12` sets a calculated fast charge range of 344–388 mA. No test measures battery current.
- At 38 µA, a 10 kΩ pack sensor gives 0.380 V before sampling. The 100 kΩ readback load reduces this to 0.345 V. The charge model assumes adapter bias before permission. Check the bias, acquisition time and pack limits on the actual combination. The charger does not provide this bias in battery-only mode.

## What remains outside this board review

The two modes share one controller output. The USB clamp is not an independent timeout. This circuit does not implement a separate energy cutoff or persistent service lock. The source for the controller compiles to an object, not a flash image. The board still needs startup code, device drivers and physical validation.

Check the [pressure switch](../screen-01/puff/notes.md) pin 1 rule, polarity, pressure transfer and assembly process. This board leaves pin 1 open. Check the harness against `J2` before any connection. The board cannot establish the polarity of a mating harness.

The [catalog records](catalog.jsonl) cover 26 codes. They span December 19–20, 2026 PT. `C112133` has a new record. The other codes use the [feature 13 snapshot](../feature-13/catalog.jsonl). The [five-board calculation](prices.csv) includes minimums and loss. It gives $38.9329 for parts, or $7.78658 per board. This is not a quote. It excludes fabrication, assembly, freight, taxes and external hardware. `U1` needs Standard assembly. The catalog lists a through-hole process for the surface-mount sensor. No factory acceptance follows from this calculation.
