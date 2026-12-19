# the load can restart after a short interruption

**hold.** a shared latch output can defeat the live port stop when enable stays high. the [schematic](Minimum.pdf) stops a sustained loss at the board but misses a break beyond the contact. the charger can also accept a temperature signal that only passes through the permitted range. these are model results. no physical tests.

## what the output sees

`U1.1/U7.3` means regulator enable and downstream switch command, in that order. `10` leaves the regulator on. `tip` is the voltage across a simulated 1.4 Ω resistor. `lead` is the board side of the contact. the [load study](load.csv) holds pressure and enable high through each interruption.

| event | 02 on return | 03 on return | 03 after fresh demand |
|---|---:|---:|---:|
| live port with `Q2` open, then detach | 2.0734 V | 23 µV | 2.0734 V |
| local regulator supply fails, then returns | 2.0734 V | 23 µV | 2.0734 V |
| modeled 1 ms collapse, low preset | not compared | 2.0734 V | 2.0734 V |
| contact opens beyond `P1`, then closes | not compared | 2.0734 V | 2.0734 V |

see [02 power partitions](../rearm-02/power.csv) for the controls. the small off voltage in 03 comes from the sense path. it is not a bound on leakage or stored energy.

1. `U8.3` samples idle on a pressure edge. a later enable edge clocks `U8.11`. `U10.2/1/14` sink `clear` on `CC1`, `CC2` or bus voltage. `U8.5` falls. `Q2` or `U12.2` can then sink `U8.13`. that cancels `U9.3` through `U8.8` and `U11.13`. both paths share the first latch, supply and receiving net. a conducting bridge across `U7` still leaves 2.0733 V despite `10`.
2. `R24/R25` sample the switched lead and `spent_n` at `U12.7`. a sustained low trips `U12.1` against `U12.6`. the stop must survive its own disappearance when `spent_n` rises. [the electrical replay](analog.py) solves the circuit again after that change. it tests a local loss of enable, loss of supply and an open switch separately.
3. with `spent_n` low, `proof` tends to half the lead voltage. the nominal time constant is 5 ms. from a 3 V lead, a step to zero takes 5.787 ms to cross 471.4 mV. the [passive simulation](timing.json) leaves 1.228 V after 1 ms. the low preset starts at 2.103 V on the lead. its 1 ms sample is 0.861 V. neither case trips. the load resumes in the **same** timer window. an open contact leaves the board side at 2.133 V even when `tip` falls to zero.

## one output can defeat both clamps

the [02 review](../rearm-02/review.md) found a false start if `U8.8` goes low with enable high and no pressure. the [pin replay](test_stop.py) rules out that exact start on 03: `U9.2` stays low. the same fault **during** a valid draw has a different result.

the [new trials](load.csv) start with a recorded draw and hold `U3.17` high to test the cutoff without software. only `U8.8` fails low. neither clamp has an open circuit. the table gives commands, cumulative timer triggers and voltage across the inert load before expiry.

| separate stop demands | healthy | `U8.8` stuck low |
|---|---|---|
| `CC1`, `CC2` or bus voltage alone, pressure held | `10/1`, 23 µV | `11/1`, 2.0734 V |
| pressure release alone, after `R31/C28` settles | `10/1`, 23 µV | `11/2`, 2.0734 V |

- port detection clears both latches. the failed output keeps `U11.13 → U9.3` high despite low `U8.13`. `U9.2` goes low but cannot end the existing pulse. the timer does not restart.
- pressure release lowers `U8.13` but leaves `U8.5 → U9.2` high. as `U15.13` clears the history, `U15.9 → U9.1` falls with `U9.2` and `U9.3` high. the model counts another trigger within the same high output, not a second rise at `U7.3`.

an independent reviewer traced both paths on the same export and found the same failures. see [SCES586E](sources.csv) pp. 6, 12–13, table 7-1 and footnote 1. the model assumes valid trigger spacing and supplies expiry as an event. it does not predict the actual extension.

a [separate control](test_analog.py) drops enable before expiry. commands fall to `00` and an enable retry without fresh pressure gives `10`. this does not prove controller response time. the next cutoff must work without a transition at `U8.8` or help from the controller.

## when the timer can start twice

`U15.11` records the first timer rise. `U15.9` drives `U9.1` high to mask another trigger. only a low on `U9.3` cancels an active pulse early. the falling edge on `U9.2` alone does not cancel it. see `SCES586E` pp. 12–13, table 7-1, in [sources](sources.csv).

- the [logic replay](test_stop.py) covers a false clear both before and after expiry. the mask works when `U15.13` releases before the first clock. `R31/C28` delay that release. after 50 µs the nominal voltage is only 0.161 V. if the first clock arrives during reset, a later reset release does not record it. a short false clear can then give `11 → 10 → 11` with two starts before the loss detector reacts.
- independently, a false low on `U15.9` can trigger `U9` after expiry while `run_ok` and `armed` remain high. this is a logic test before the slower loss detector acts. the model does not establish the physical pulse widths or ordering. `R20 × C21` does not give a guaranteed maximum duration.
- [the search](stop.py) visits 447 transitions nominally and 447 with `Q2` open. neither search finds a mismatch. suppressing both sinks gives six mismatches. each search changes one input at a time and stops at the first mismatch on each path. these counts do not measure reliability.

## why the charge feed stays disabled in the host

`U13.4/.5` are low. the higher of `usb` and `sys` supplies `U6` through `aux`. `U13.8` signals input selection, not source authorization. `U14.A2 → A1` feeds the charger separately. `U15.1` clears the feed latch when temperature, input selection or the request vetoes it. recovery alone cannot set the latch. `U3.27` can clock it again. see `TPS2116` pp. 3, 10–12, `TPS22916` pp. 3, 5, 7, 17 and `SN74HCS74` pp. 3, 6, 10.

[82 charge states](charge.csv) assume valid logic, initial clear and an immediate change of sensor bias on admission. positive `cell_A` means discharge. the operating points do not model the startup interval.

| simulated pack | logic, feed off and 5 V present | `CE` grounded, feed off | `CE` grounded, grant before normal charge request | feed welded on, healthy disable |
|---|---:|---:|---:|---:|
| 2.75 V | 3.3 V | +0.145 mA | −88.095 mA | +0.140 mA |
| 3.60 V | 3.3 V | +0.548 mA | −440.992 mA | +0.183 mA |

`CE` is the active-low charger enable at `U5.4`. each stop can block charge with the other ineffective at these settled points. a failed `CE` allows current as soon as the feed switch conducts. `C10` alone stores 58.75 µJ at 5 V with nominal capacitance. neither the first pulse nor the interruption energy has a bound. `U13` also exposes an input outside the charger current limit. no surge, total input current or reverse-feed qualification follows.

### the sensor can look valid for part of a fault

`U3.24` biases the pack thermistor through `R27` before the charger has input power. it then goes to high impedance. `U5.6` supplies a nominal 38 µA with an adapter. `U12.13/.14` must both release `eligible`. `U3.4` reads `feed`, not `eligible`, cell current or temperature. leave `PC14` inactive on the shared pin. `U3.23` requests a feed, not a timer start.

| pack sensor screen | prime only | charger only |
|---|---:|---:|
| 10 °C | 513 mV | 700 mV |
| 25 °C | 300 mV | 380 mV |
| 45 °C | 153 mV | 184 mV |

these are nominal sensor proxies for the [drawing](../../../bom/stage-2a/interfaces-01/evidence/pack.pdf), not cell or enclosure limits. `R26/RN6` set a nominal 235.7–471.4 mV window. the two biases do not accept the same resistance interval.

- with `C26` initially empty, an open sensor passes through the window from 7.41 to 15.42 ms.
- at 10 °C the interval is 9.56 to 39.04 ms.
- [ngspice](timing.py) gives 373 and 276 mV at 12 ms.

neither result establishes that a real latch clocks at 12 ms. the comparator level alone cannot prove valid temperature.

- at 25 °C the nominal maximum gap between biases is 2.412 ms before crossing the lower boundary. overlap reaches the upper boundary in 6.233 ms.
- the [4,096 combinations](timing.json) assume 3.3 V and fixed beta. the sweep uses ±1% resistors, ±10% capacitance, 36.5–39.5 µA and ±3 mV offsets. the 2.9 V and 3.3 V drive endpoints are assumptions. `WCH` p. 27 gives the lower value at 6 mA, not this load. `LM339LV` p. 12 specifies offset at 1.8 and 5 V. these are sensitivity checks, not guarantees.
- minimum gap in this grid: 0.559 ms without leakage. the independent reviewer included 2 µA sink leakage after release. the same calculation gives 0.518 ms with that assumption. `TPS22916` gives 1.4 ms typical under different test conditions. it does not bound the start of sensor bias. the cold preflight margin reaches −39.24 mV. if both biases persist, the hot margin reaches −111.37 mV. no firmware delay can establish a guarantee from these data.
- thermal veto followed by a held clock leaves the feed off. a new clock after the veto clears restores current even after a failed attempt. a charge fault needs independent retained inhibition. the `U15` package also owns timer history. do not count a common failure twice.

## evidence and limits

two independent readers reconstructed the load and charge paths from the same 19-file snapshot without the project code. both rejected release. the [pin check](check.py) matched all 379 numbered terminals in a fresh export. the schematic, pdf, parts, terminals and source index matched the reviewed files byte for byte.

| snapshot item | SHA-256 |
|---|---|
| independent review manifest | `9eaea14a305d1785c1ed697ec2121da2a865aa57e3e788cfe038713469e6f52b` |
| reviewed XML | `cb4c0f2111991cb08629f1f81757669320853d8c574b8c9c658e2714902539da` |
| [native sheet](Minimum.kicad_sch) | `b39cd0a78c64f0368df58f49a25ff7ccf7ec8d0e6d4a3c6edb07f6cc289a6dca` |

[the analog model](analog.py) uses averaged behavior, ideal drivers, assumed switch resistances and resolved states. the [transients](timing.py) cover only passive networks with ideal steps. the model omits switching stability, initial reset uncertainty, real fault capture, cell protection and thermal coupling. the low-source model cuts off battery-only logic below its assumed threshold. it is not a battery discharge curve. the [fixture matrix](fixture.csv) identifies missing evidence, not permission to connect hardware.
