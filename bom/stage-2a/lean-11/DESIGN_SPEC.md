# 2a.11b | standalone controller

[Board and circuit](../../../layout/stage-2a/lean-11/README.md) · [PDF](../../../layout/stage-2a/lean-11/Minimum.pdf) · [parts](parts.csv) · [pins](terminals.csv) · [simulation results](results.json) · [source pages](sources.csv)

Use this pin map for the next design step. Do not put the 09 controller code on this board. The selector, measurement ratios, temperature input, charge commands and deadline differ. This revision has no firmware, preheat, game interface or physical cover switch. The models cover a controlled source and inert load only. Keep the cell and heater disconnected.

## 1. Power before the controller starts

`J1.4/.10` retain separate 5.1 kΩ terminations in `RN11`. They reach the hardware inhibits at `U10.4/.6` directly. `U17` isolates both controller inputs and both half-rail dividers. `U18` enables these four paths after the logic rail rises. Its output does not replace external reset. `RN13` discharges the isolated inputs.

The direct connection in 10 predicted 1.683 V without clamping. With 2 µA through 101 kΩ the isolated static estimate is 0.202 V against 0.300 V. This uses the switch leakage test at zero drain voltage. It does not bound a floating pad during a supply ramp. The modeled switch-release margin is 73 mV. Check each input during insertion, controller power loss and discharge, including other unpowered paths. Do not count internal clamps as protection.

The loaded termination spans 4.641–5.372 kΩ in the [screen](screen.py). The ADC voltage ratio for `pack` and `usb` spans 0.47118–0.48119 before offset. Do not reuse the previous half-scale thresholds. Check leakage, acquisition, idle readings and both orientations. Require refusal of Default for the present charge setting. Both CC lines and VBUS independently inhibit draw when live. A silent plug remains indistinguishable from no plug. Check inrush, downgrade response and depleted startup before unrestricted cable use. `U13` can supply logic ahead of `U14`. This is not a surge limiter.

## 2. Cold charge and recovery

`RN14` biases the pouch sensor continuously. `U5.6` and `U3.14` read the attenuated `ts_mr` node. The temperature comparators read raw `ts`. The independent resistor ladders use `RN6/R15` and `RN12/R13`. The charger alone cannot enforce this window. The model assumes an attached 10 kΩ B3435 sensor and a valid control rail. It does not equate pouch and ambient temperature.

- `U3.24` permits the two clears to release. A bad temperature can still pull either clear low. The controller must check the source, sensor, fault record and output before the **first** feed edge.
- `U3.4` clocks the feed grant. `U16.5` drives `U14.3` through `RN8`. With `CE_N` grounded the first feed edge can already start charge. Never use that edge to probe the sensor.
- `U3.21` separately clocks the enable grant. `U16.9` drives `Q1` through `RN3`. Withdraw the arm before clearing both clocks. Never clock a stored request again after a trip. The latches exclude a held clock, not a new software edge.

[The ngspice replay](thermal.py) uses the linear equivalent in [blocks.cir](../minimum-04/blocks.cir), 5 V input and a 3.6 V cell equivalent. It assumes 80 mΩ on-resistance and 150 Ω discharge at `U14`. Positive current enters the cell. These values describe steady states. They do not establish turnoff times.

| one fault | active mA | cold mA | grants at cold | after return with clocks held |
|---|---:|---:|---:|---:|
| none | 440.99 | −0.19 | `00` | `00` |
| `CE_N` grounded | 440.99 | −0.55 | `00` | `00` |
| `U12.14` open | 440.99 | −0.55 | `01` | `01` |
| `U15.2` open | 440.99 | −0.19 | `10` | `10` |

Order: feed / enable. The 22,897 Ω demand follows a healthy 10 kΩ start. No controller sample intervenes. All four cases charge again after a fresh sequence. Test the first current pulse, both cutoffs, their release and sensor attachment on a separately approved fixture. The model excludes propagation, startup through the valid sensor window, sensor detachment at a plausible temperature, and interrupted writes to fault memory.

## 3. Regulator

`U2` bridges sections of the upper feedback resistance. `R4` stays at 2.55 kΩ. `C4` spans the entire upper arm. Its 4.7 nF value follows TI equation 5 at all settings. The worst modeled deviation of the RC product is 5.22% rounded up. Both selectors high select the low ratio. Neither selects off. Set the ratio only at rest. A swapped or stuck selector can still produce a wrong first pulse.

`TPS62826DMQR` has a 5 A upper static switching limit instead of 6.4 A. It uses automatic power save. The 0.47 µH inductor and two 10 µF capacitors follow table 8-3. Require at least 3 µF effective input and 10 µF effective output. Check the effective inductance under load. The 2.95 A peak estimate uses the typical frequency. Check startup, ripple, load steps, overshoot, missing headroom and the change of mode on each setting. A DC solution does not demonstrate stability.

## 4. Reset

`C8` restores the typical 100 nF reset filter. `RN2` retains the 10 kΩ pull-up. `TP05` reaches `PC3`. Read back `USER.RST_MODE=00`. Check brownout, probe recovery, boot pin levels, cancellation and a held draw through reset. Do not credit a simulated reboot with physical fault retention.

## 5. Current interruption and deadline

`U7` now cuts the input of `U1`. `U8.9` controls the switch. `U15.14` can clamp `U1.1` against a stalled high request through `R21`. `R23/R24` combine the complementary output and current reference. `U15.1` clears permission if the output stays low after the ramp. `U10.14` still clears on excess return current. The hardware timer starts on pressure authorization, not on the first current sample.

The [replay](power.py) covers release, either CC, VBUS, overcurrent, timeout and loss of output. It checks a fresh start after each stop. `U7.3/U1.1` are commands, not evidence of zero current. A single externally high `U8.9` can leave `10` instead of `00`. This assumes `U8.8` survives. An open `R14` inhibits the converter while open, but blinds the original vetoes. Check short interruptions and restoration before latch capture. Two outputs in one chip do not imply independent survival of package failure.

| engineering screen | result | condition |
|---|---:|---|
| load current vs trip | 2.382 A vs 2.537–2.928 A | 1.3 Ω minimum, no added loss in the current ceiling |
| missing-output delay | 2.42–7.20 ms | 3–5.64 µF effective, bounded initial charge |
| timer | 1.576–4.692 s | 15–26.4 µF, 100 kΩ ±1%, stated leakage model |
| timer discharge | 1.18 s to 50 mV | assumed reset path, not a guaranteed rearm interval |
| isolated output | 115.32 µJ | 24 µF at 3.10 V |
| downstream of `U7` at input | 105.84 µJ | 12 µF at 4.20 V |

The timer allows 5.1 µA of opposing leakage in the slow case. The current design cannot promise three seconds at every corner. The five-second engineering check is not a safe exposure limit. The 1 kΩ bleed model allows about 31 mV unloaded from the floor detector. It predicts less than 50 mV after 123 ms with other sources absent. Check the actual tail at both pads and at `SW` versus falling `VIN`.

`R22` and `R32` place 59.4 mΩ minimum in the modeled external short loop. At 30 nH the isolated 24 µF case peaks at 36.08 A. This is **not** a worst-case current. The output capacitors can discharge directly through that loop, outside `U7`. A local capacitor short can bypass both resistors. The model excludes continuing drive, capacitor ESR, wiring variation, converter retry and shunt bypass. Do not use the sum of stored energies as a clearing limit.

Before any real load, establish permitted fault energy and measure pulse current, current squared over time, switch stress and interruption before retry. Include lead protection, a short before the shunt, contact heating, false pressure, sustained pressure and loss of control power. Check the actual pack harness, temperature lead and protection timing before cell connection. `P2` must never share a fixture ground with board return.

## 6. Evidence and cost

The [tests](test_paths.py) require rejection of unsafe cases and successful recovery. The [catalog](catalog.jsonl) contains dated search, detail and part-page observations. [Prices](prices.csv) pool the five boards by code. The reported purchase quantity is the greater of the applicable minimum and fitted demand plus loss. The [checker](report.py) requires matching codes, packages, tiers and enough stock on both observations.

86 fitted sites, 19 semiconductor packages excluding the indicator, 23 non-passives, 40 order codes. This exceeds the [review thresholds](../acceptance-01/README.md). The non-passive model is $11.45484 per board. The complete model is $13.39258 per board, or $66.9629 for five. No fabrication, assembly, inspection, shipping, tax, external pack, harness or socket costs. Not a quote or reservation.

The design adds 28 positions relative to [10](../lean-10/DESIGN_SPEC.md). Input isolation uses six. Charge logic and bias use eight. Feedback and filtering use five. Reset uses one. Output protection uses eight. `RN14` also supplies the collapse timer. These categories count it once. `U2` fixes the compensation dependency. `U15` physically inhibits power. `U16` retains two charge grants. `U17/U18` isolate measurements without startup firmware. This choice prioritizes the prototype over the placement budget. It does not establish a minimum count.