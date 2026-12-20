# 2a · core 12 | electrical handoff

[Board](../../../layout/stage-2a/core-12/README.md) · [Schematic](../../../layout/stage-2a/core-12/Minimum.pdf) · [Parts](parts.csv) · [Pin map](terminals.csv) · [Results](results.json) · [Sources](sources.csv)

Use this circuit for the standalone functional review. Do not order, build or apply power. Keep the battery and heater disconnected. Do not load firmware from an earlier board.

## What fits

The board combines a regulated output, automatic draw input, three presets, a button, an indicator and charging. The protected pouch, keyed harness, socket, air path and seals remain external. The pins for the game link end at bare pads. This revision has no game controller, firmware, preheat, manual fire or cover switch.

| Scope | 11b | Core 12 | Target | Review above |
|---|---:|---:|---:|---:|
| Semiconductors except indicator | 19 | 14 | 10 | 15 |
| Non-passives including indicator | 23 | 18 | 15 | 20 |
| Fitted sites | 86 | 62 | 50 | 65 |
| Non-passives per board | $11.45484 | $9.39714 | $5 | $8 |
| Parts per board | $13.39258 | $11.24142 | $8 | $12 |

The counts overlap. Core 12 has 12 more sites than the target. It exceeds the non-passive cost threshold. The [catalog](catalog.jsonl) covers 34 codes. The records span 21:47–23:39 PT on December 19, 2026. Five part codes have new observations. The others use the 11b records. The [price calculation](prices.csv) uses the larger of the minimum quantity and demand plus loss for each code. The five boards consume 310 pieces. The model prices 496 pieces at $56.2071 total. These are parts costs, not a factory quote. They exclude fabrication, assembly, inspection, delivery, taxes and external parts.

The [reference](../lean-11/DESIGN_SPEC.md) and this circuit have different fault coverage. The 24-site difference is not proof of equivalent protection. You can trace each site in [the comparison](delta.csv).

| Function | Implementation | Tradeoff |
|---|---|---|
| Start without a charge grant | `U5.SYS` supplies `U6` directly | No separate feed stop or alternate startup supply |
| Select levels | Two controller outputs drive `RN9` into `U1.FB` | Requires known pin levels, supply and regulator stability |
| Read a live port with logic off | `U17/U18` isolate four inputs | Retain both parts and the discharge resistors until partial-power tests |
| Stop on draw release or a limit | `U10/U12` clear `U8` without a firmware sample | `U7` and `Q3` use complementary outputs of one latch |
| Check the pouch | `U12` compares the voltage on `U5.TS` with two references | The controller cannot measure pouch temperature independently |

## Where the controller connects

`U3.25/.26` reserve `PB10/TX` and `PB11/RX` for a future link. They reach `TP06/07`. You can develop the menu against a virtual controller without a powered board. Do not transfer the old pin map. Leave the alternate function on each shared pin inactive. Check the boot level at `PC17` and the external reset option `USER.RST_MODE=00`. `C8` provides the reset filter.

- Selection: `U3.23/.22` drive `a/b` only at rest for a new setting. Hold both levels during regulation. Refuse a setting without supply headroom. `U3.15/.16` observe shunt and lead voltage. Check acquisition for the 10 kΩ series path before relying on that reading.
- Draw: require a locked boot, explicit unlock, idle observation and fresh pressure at `U3.20`. `U3.27` permits draw. A rising edge at `U3.4` clocks `U8.11` with pressure high. `U3.17` requests regulation. `U3.2` reads the inverted grant, not current.
- Charge: `U3.24` arms the temperature check. `U3.21` clocks a grant only after the output stops and the source qualifies. `U3.14` reads the inverted grant. It does not prove that current flows or stops.

## What the models show

[The node checks](bench.py) use libngspice with an ideal feedback amplifier. They assume sufficient input headroom, a 1.3 Ω inert load and 20 mΩ leads. The two 30 mΩ resistors remain in the circuit. The switch-mode converter, coil temperature and aerosol performance are outside the model.

| `a/b` | Converter output | Across inert load |
|---|---:|---:|
| `11` | 2.341 V | 2.206 V |
| `10` | 2.678 V | 2.523 V |
| `00` | 3.015 V | 2.840 V |

`01` duplicates the middle ratio nominally. No code means off. [The range check](model.py) assumes a 3.267–3.333 V logic rail and up to 100 mV pin error. The predicted ranges do not overlap. This does not establish first-pulse accuracy. Check feedback stability, effective capacitance, loaded startup, selection during reset and output decay.

`U7.3/U1.1` are commands. The healthy sequence is `00 → 10 → 11`. With a high request, the nominal divider gives `U1.1` 1.65 V when `Q3` releases it. The data sheet specifies a 1.0 V high threshold. Check the level during supply transitions.

`U10` checks pressure release, both configuration pins and shunt voltage. `U12` checks bus voltage and elapsed time. Either chip can clear the draw latch. Loss of permission or reset also stops both commands in the settled model. Each stop gives `11 → 00 → 00` with no new clock. The nominal timer starts on the grant, not the first current sample. Its ideal duration is 2.417 s. The conditional range is 1.576–4.692 s. This is not an exposure limit.

`U5` uses 130 kΩ for the 4.1 V and 500 mA class. The 820 Ω setting predicts 344–388 mA of fast charge. A 50 mA concurrent load leaves 11.97 mA against the 450 mA lower limit. The 50 mA load is an assumption. Do not assume default USB power suffices. Only 1.72 mA remains at 498 mA plus the divider, before other losses. Check source changes, inrush, startup with a depleted pack and the `CE_N` bias from `SYS`.

## Independent check of this circuit

The independent pin review matched 329 fitted pins and nine contacts to the 338 exported terminals. The reviewer checked the chip roles and active levels, not physical current or layout. The [review inputs](CHECK_CORE) identify the exact parts and pins. The review found that an adapter blocks draw. This is intentional. The pack supplies the output path, not a USB test lead.

The replay gives `usb_s` 2.500 V before measurement and 2.381 V with the measurement path active. Both exceed the 82 mV reference. In a separate fault test, an open `R14` raises that reference to 3.3 V. A 5 V input alone then fails to block a fresh request. This test assumes no software veto. It does not predict current. The pressure input holds a stop while pressure stays low. The timer releases its stop as `Q2` discharges `C32`.

## What blocks use

1. **Restart.** A held draw clock cannot restart the modeled latch after timeout. A second rising clock can restart with pressure still high. A frozen `U8` output pair can also defeat both stop commands. The shared `R14` reference affects three input checks and the shunt check. A silent cable remains invisible. No persistent service lock exists here.
2. **Charging.** With 38 µA bias, 10 kΩ gives 0.380 V inside the 0.235–0.540 V window. The model rejects 4.85 kΩ and 18.41 kΩ. At 18.41 kΩ, grounding `CE_N` bypasses that stop. The charger can still see an acceptable sensor voltage. This is not a cold restart rule. Check actual charge interruption, sensor bias before permission, harness polarity and local temperatures separately.
3. **Fault energy.** The modeled shunt threshold spans 2.545–2.930 A. An isolated 26.4 µF bank with a 30 nH loop and 59.4 mΩ reaches 36.15 A in simulation. That pulse excludes continued drive. The converter limit cannot bound it. Check cutoff timing, shunt stress, stored energy and retry under fault before any load test.
4. **Interfaces.** Check the pressure sensor pin rule, drive polarity, vent and seal. Check the connector, battery protection, thermistor attachment and current rating of the complete harness. Check reset, partial supplies and the startup state of every control. The [factory list](../../../layout/stage-2a/core-12/factory-questions.md) covers process questions only.

Run `bash bom/stage-2a/core-12/verify.sh` from the project root. The checks enforce the recorded failures as well as the nominal cases. They do not authorize hardware.
