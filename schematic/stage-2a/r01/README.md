# gameyboy-cart · 2a / r01 electrical study

**Hold.** This is the disconnected schematic candidate for phases 1–4. It does not pass the electrical safety checkpoints. Do not lay out, order, assemble, power or connect a cell or heater. No firmware, footprint release or game board accompanies it.

[Open the 16-page drawing](Cart.pdf) · [KiCad project](Cart.kicad_pro) · [root schematic](Cart.kicad_sch) · [open decisions](requirements.csv) · [review findings](review.md) · [model results](results.json)

Open `Cart.kicad_pro` in KiCad 10 with this directory intact. The first sheet links to 15 functional sheets. `Cart2a.kicad_sym` and `sym-lib-table` are local. The native sheets are the editable source. Boxed labels connect across sheets. Plain labels connect within one sheet. The symbols show physical package pins rather than individual gates. Use [terminals.csv](terminals.csv) to trace a signal and [positions.csv](positions.csv) for values and functions. `-` means an intentional open, never a shared net.

## What changed from the handoff

The [pre-CAD specification](../../../bom/stage-2a/prepcb-01/DESIGN_SPEC.md) and [corrections](../../../bom/stage-2a/prepcb-03/README.md) remain the baseline. This revision assigns circuits to X1–X7. It does not count those seven functions as parts. The [decision register](requirements.csv) maps all 12 requirements to parts, probes, pass conditions and missing evidence. All 12 remain on hold.

The design has 422 trial positions, including 109 IC designators, and 115 separate contact symbols. The latter are 112 test pads and three external lead interfaces. The 126 original candidate positions are present, plus 296 new ones. R35 changes from 30 kΩ to 30.9 kΩ to offset the added series drop in the dummy-load model. R12 remains 130 kΩ, R13 remains 680 Ω, and C19/C20 remain two 10 µF parts. F1, R26–29, R44–47 and R49–50 now have trial values. Do not substitute these values into the old costing workbook.

This discrete design is far above the [65-position review threshold](../../../bom/stage-2a/acceptance-01/README.md). It includes 67 HCS logic packages and 20 dual TLV7012 comparators. The separate observers, latches, bypasses and threshold dividers drive the count. This is a way to test the electrical decisions, not a recommendation to fabricate this many parts. The 127 non-passive positions include 119 semiconductor packages excluding LEDs. The counts overlap.

314 trial positions have a candidate manufacturer number. Another 108 resistors and capacitors have values only. [Catalog search](screening.csv) is a partial, dated screen. The detail endpoint returned HTTP 400. Search matches do not establish assembly eligibility or supply. For example, the `SN74HCS21PWR` search returned 26 units against 85 needed for five boards before losses. The `CandidateCode` and `legacyCode` fields preserve inherited leads only. No phase 6 parts or cost approval.

## Electrical decisions

### Power and temperature · pages 2–6, 15–16

- `J1 → F2 → U24 → PROT5` feeds two paths. U25 selects protected input ahead of U5 or the charger system rail. U6 powers the controller while U5 remains open. This removes the circular startup dependency in the drawing. `SYS` does not supply the load. F1 is a 4 A trial after the pack connector, not protection for a short upstream of F1.
- Restrict the source model to controlled 5 V with at least 1.5 A advertised. No data or power negotiation. U28–U35 check both CC orientations. A valid pair of comparators alone cannot prove source compliance. Test raw input faults, pre-grant current, cables, overshoot and reverse feed separately. The calculated U24 rising overvoltage range is 5.147–5.344 V under the screening assumptions. That leaves no proof of dynamic protection for U5. The data-sheet test conditions differ from the intended supply.
- U47 and U107 require a fresh charge edge. U48 controls the independent feed through U5. Q1 only pulls U4.4 low after TS becomes valid. The `R93/C56` grace interval allows the feed to establish TS bias. It does not prove absence of cell current if CE fails low. Monitor signed current at the cell, not `SYS` or the enable signals. Keep the original input-current class. Limiting can occur even before logic demand.
- The pack thermistor stays on TS. U10 checks a second bonded witness on J3. U40 checks a separate ambient witness on J4. Both use trial 10 kΩ B3435 sensors. The model gives cold transitions at 17.21–19.21 °C and hot transitions at 36.57–38.91 °C. It excludes beta spread, detachment, lag and gradient. The pack's +10 to +45 °C charge limits refer to ambient conditions. U7, U8 and U9 separately monitor port, charger and output. They do not measure the cell.
- U50 stores a write-ahead marker. U1 must read a valid clean token, invalidate it and read back the dirty token before asserting `SESSION`. Write protection must remain active during the session. Only a verified quiet close can restore clean state. Ordinary clean startup returns locked. A severe fault, uncertain close or loss during an active session requires local service. No last-second write. U54 needs a release and a new local edge at rest, not a held contact, UART or SW1. With a dirty marker and a depleted pack, service may need a separate supply. The port must be empty to clear. The logic does not inspect the memory contents independently of U1. This is a firmware contract, not working firmware or proof against a faulty controller.

### Load and shutdown · pages 7–12, 15–16

- `BAT → U17 → U11/L2 → Q2/Q3 → R49 → J5`. U17 interrupts feed, U11 disables conversion and the opposed transistors isolate the socket from charged capacitors. Q5 and Q6 discharge the input and output banks. `U49/U58` check decay before rearm. The trial pack range is narrower than the original 3.30–4.10 V envelope. U72 also refuses high at low supply. No automatic downgrade.
- U13 isolates divided telemetry. RN1 and the ADC bleeds give one third of input at steady state, not one half. Allow at least the calculated settling interval before crediting any reading. This does not check acquisition or clamp behavior during power loss. The idle probe uses a separate switch pair, R110/R111 and U56/U57. The cold screen predicts 0.632–0.761 V at `PR_AMP` for the reference dummy loads. Excitation can persist. Its calculated peak load power is 8.424 mW with both series resistors, or 16.85 mW with one shorted. These are not approved safety limits.
- U62 freezes selector drive and U63 records intent on the qualified idle edge. `00`, `01` and `11` request low, middle and high. `10` is invalid. `00` does not turn power off. U64–U68 compare the loaded socket with accepted intent. U14 checks absolute limits separately. A common input error can still corrupt both registers. Check feedback stability for every setting. C22 is not proof of stability.
- For disconnected modeling only, draw requires pressure and authorization. Preheat uses the low intent and one deliberate request. Cancel, loss of its request source, pressure or reset must stop preheat. Link handling is a firmware requirement. No automatic transfer or extension. The test contract requires normal completion before the earliest independent timeout. No result qualifies a heater duration.
- U15 sees downstream current. The static threshold screen is 2.83–3.07 A. A capacitor discharge can outrun that detector. The startup voltage check has a 2.53–4.03 ms blind interval in the model. U74 and U103 observe both actual commands. U76 and U105 set parallel hardware deadlines. The screened common limit is 0.970–1.547 s and the shorter preheat limit is 0.509–0.811 s. U16 is only a 6–9 s backstop. U81 distinguishes hard expiry from severe trip. Ordinary completion spends permission and requires release. A hard timeout locks. A severe trip requires local service. Capture, disconnection and decay must precede the first possible retry.

### Controller · pages 13–14

The [controller map](controller.csv) uses one `CH32X035G8R6`. The [interface review](review.md) covers the aliases, LED polarity, switch pairs, J2 and disputed U3 termination. U94 shares status on pins 5 and 24. `RAW1:RAW0` selects the report pair: `00` source/health, `01` charge-arm/hard, `10` ready/trip, `11` service/level. Status reads must not clock REARM. The separate pins 22/23 serve the journal. The design claims no spare pin or peripheral bus.

[Access map](probes.csv): TP01–05 are ground, monitor-only 3V3, data, clock and reset. Both programmer supply outputs must stay disconnected. TP06/07 reserve UART without a fitted game peer. All ordinary probes are observation only. TP38 is the separate service input. No permanent strap. The dual cover witnesses must open before a plug enters and stay open through withdrawal, including a dead cable. Electrical tests cannot establish the mechanics.

## Replay and limits

Run from the repository root. The checked tools were KiCad 10.0.6, Python 3.14 and `libngspice.so.0` version 47. Python uses the shared library, not a separate `ngspice` executable. Keep assertions enabled. `check.py` copies the native project into temporary storage.

```sh
python3 -B bom/stage-2a/prepcb-03/reconcile.py
cd schematic/stage-2a/r01
sha256sum --check --strict SHA256SUMS
python3 -B check.py
python3 -B -m unittest discover -v
python3 -B limits.py
python3 -B logic.py
python3 -B protocol.py
python3 -B screens.py
```

- `check.py` compares every exported reference, numbered pin, net scope, intentional open, value and candidate code. It rejects four deliberately wrong ties. The fresh KiCad export has 2,089 pins, 377 connected groups, 94 intentional opens and zero electrical-rule findings. This checks structure, not physical operation.
- `logic.py` evaluates the connected gates with settled digital inputs. It does not model delays or infer the analog inputs. The [replay](results.json) includes 800 fixed package vectors at armed idle. Separate all-high challenges cover 1,632 load stops and 1,020 charge stops. No tested case kept both primary commands high. Some left a single command high. Read the load bits as feed, converter, socket. The charge order is CE permission, feed. `protocol.py` exercises 8,217 abstract cases, including an arbitrary interrupted byte in otherwise ordered writes. This excludes wrong addresses, malicious writes and electrical corruption of other bytes.
- [Power simulation](power.cir) assumes a protected ramp and idealized regulation. At 18 ms the model reached 3.291 V before charge permission. Moving its only source behind the open charge switch gave 0 V. The model does not contain the actual charger state machine, battery detection pulses or a full inrush budget.
- [Output simulation](load.cir) uses an averaged transfer, trial impedances, an imposed stop and an assumed isolation delay. The original 36 points include 30 policy refusals and six nominal in-window points. Three additional 3.9 V high controls gave 3.177–3.190 V. Forced voltages in refused rows are counterfactual, not permitted operation. A short produced a modeled 34.16 A peak through the shunt. It depends on assumed impedance and ideal capacitors. It is not a measured peak or a bound. No hardware trip time follows from imposing a stop in a deck.
- `limits.py` uses 0.1% divider assumptions, 1% timing resistors, ±20% timing capacitance, ±0.5% reference and a 22 mV comparator allowance where applicable. The error ranges need component, voltage, temperature and layout confirmation. Passing the outside limits does not guarantee availability. [Sources](sources.csv) cover pin functions and selected data-sheet screens, not production qualification.

**Next decision:** bound the first short pulse and the charge-current path during TS startup with a failed CE. Require appropriate device models or separate approval for isolated fixture measurements. Do not use a clean electrical-rule report to advance the board.
