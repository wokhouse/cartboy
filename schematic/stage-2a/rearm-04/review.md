# a held request can still start the load

**hold. keep the cell and heater disconnected.** all four stop tests with `U8.8` low now pass at the simulated load. two other failures can start a draw without a new request. neither needs a firmware command transition. the [observation plan](fixture.csv) is not permission to test hardware.

## the two commands now have different drivers

in [the drawing](Minimum.pdf), `want` at `U3.17` is only a request. `U1.1/U7.3` mean regulator enable and downstream switch command, in that order. `10` leaves the regulator on. `01` leaves the switch on. neither is a measurement of energy.

1. at rest both commands are low. pressure at `U4.2 → U8.3` samples the inverted request `U11.1 → U8.2`.
2. the next request raises `U11.4 → U8.11`. `U8.9 → U9.2` permits a timer trigger. `U11.13 → U1.1` enables the regulator when `U8.8` and `U11.10` are low.
3. `U16.3` requires pressure and `clear`. `U16.6` requires `want` and `en`. `U16.8` requires both results. `U16.11` also requires `accept` and drives `U9.3`. a low there cancels an active pulse. a low on `U9.2` alone cannot cancel it.
4. `U9.5` drives the switch and clocks `U15.11`. `U15.9 → U9.1` blocks a second trigger if `U15.13` had time to release reset. the model supplies expiry as an event. it does not predict a maximum time.

`U10.2`, `.1` and `.14` pull `clear` low on `CC1`, `CC2` and bus voltage respectively. this reaches `U16.1` directly. pressure loss reaches `U16.2` directly. neither route needs `U8.8` to change. `Q2` and `U12.2` can also pull `accept` low.

## where the old stop failed

[03 control](../rearm-03/load.csv) and [04 trials](load.csv) use a 1.4 Ω inert model. the low preset gives 2.0734195 V before the fault. the request stays high through the stop. the table shows commands and voltage across the load after the circuit settles.

| stop and separate fault | 03 | 04 |
|---|---:|---:|
| live port, healthy | `10` · 23 µV | `00` · 23 µV |
| each live input, `U8.8` low | `11` · 2.0734195 V | `10` · 0 V |
| pressure release, `U8.8` low | `11` · 2.0734195 V | `10` · 0 V |
| CC2, 20 mΩ bridge across the switch | `10` · 2.0732711 V | `00` · 1 µV |
| each live input, `U16.11` high | no such part | `01` · 1 µV |
| each live input, `U11.13` high | not compared | `10` · 23 µV |

zero means zero at the saved precision, not zero leakage. with `U8.8` low, 04 still supplies 2.1326605 V **before** the switch. pressure release no longer triggers the timer again. [the logic test](test_stop.py) checks both sides of history reset. request withdrawal and retry without a new pressure edge leave `00` in this case. a fresh draw after repair still reaches `11`.

[the 296 histories](vectors.csv) cover one output at a time and constant output combinations on `U8`, `U9`, `U11` and `U16`. only 128 still command `11` immediately before the stop. of these, 40 give `00`, 48 give `10`, and 40 give `01` at the stop. none gives `11` then. this does not cover a missing input or a blind `U10`. it does not count an early dropout as a successful stop.

## the timer can restart after the stop

**pressure returns while one package holds its outputs.** freeze `U8.5/.6/.8/.9` at `1001` during a simulated draw. pressure loss cancels the timer but leaves the regulator on. the history capacitor `C28` discharges faster than the output filter `C23`. the timer can start again before the filter detects the interruption.

| pressure low | history | output filter | on return | timer starts | load |
|---|---:|---:|---:|---:|---:|
| 3 ms | 0.1643 V | 0.5771 V | `11` | 2 | 2.0734195 V |
| 7 ms | 0.0030 V | 0.2593 V | `10` | 1 | 0 V |

these are [two sample cases](analog.py), not safe times. the model assumes an immediate drop at the lead and a low at the history input in both cases. `R31/C28` gives 1 ms. the parallel resistance of `R24` and `R25` with `C23` gives 5 ms. `U12.7` must fall below `U12.6` at 0.4714 V to pull `clear` low. the 3 ms case has no new controller request. the second timer rise can itself miss history capture.

an independent reader found the same mechanism on the [exported pins](terminals.csv). she assumed a 2.5 V lead and calculated 0.686 V at the filter after 3 ms. [ngspice](timing.json) gives 0.686055 V at that starting voltage. the low preset gives 2.1030398 V at the lead and 0.577121 V at the filter. both exceed the threshold. neither establishes physical pressure or switch timing.

**a failed inverter recovers while the request stays high.** `U11.1` fails high. `U8.2` sees idle and `U11.4` falls. a pressure edge arms `U8.5`. when `U11.1` recovers, `U11.4` rises and clocks `U8.11` without a new edge at `U3.17`.

- `idle-unused`: the request was already high before pressure. recovery starts the first pulse.
- `idle-used`: the failure stops an active draw. pressure falls and returns during the failure. recovery starts a second pulse.

both [load trials](load.csv) reach 2.0734195 V. the [digital sweep](vectors.py) finds nine `11` results on repair after pressure returns. eight hold all four `U11` outputs constant and one holds only `U11.1`. these are test vectors, not failure rates. the separate `U8` case restarts **before** repair.

## why a longer delay or a wire change is insufficient

[the controls](test_handoff.py) keep the history bit across pressure release. after a recorded start the inverter case gives `10`, not `11`. without a first start, or if that start missed capture, the same assumption still allows `11`. suppressing a second pulse cannot prevent a false first pulse.

connecting `U8.11` directly to `want` would remove the ordering that currently puts `ask` first. when `want_n` and `spent_n` are low, the cross-connected gates have two stable results. `ask/blocked/en` can be `010` or `101`. a truth table cannot establish which wins. this is a reason to reject the shortcut, not proof of oscillation.

the next circuit must observe real idle and a later raw request independently of the output that generates the clock. it must cancel unused permission and retain a spent attempt until both demand signals return to rest. require healthy fresh operation as well as denial. do not give a second channel credit for the same package.

## other release failures

- `USB`: no signal distinguishes an empty port from a silent plug. a common `U10` failure can remove live detection. the [host](host.csv) locks after live attachment. it cannot check power at the load.
- `FAULT`: a false pressure edge starts the load. a 1 ms regulator loss and a contact break beyond `P1` each allow 2.0734195 V on return. the sustained loss gives 23 µV. a false low at `U15.9` just after expiry can start a new pulse before output loss takes effect. no short energy limit or persistent physical lock exists.
- `LEVEL`: forcing a different selector code changes the simulated load from 3.0707632 W to 4.3856317 W. the collapse detector cannot compare the output with the accepted setting.
- `CHARGE`: in the [separate charge model](charge.csv), positive cell current means discharge. with `U5.4` shorted low and a 3.6 V source, opening the feed gives +0.5475 mA. closing it before the normal enable gives −440.9918 mA. recovery with the clock held leaves the feed off. a new clock can restore charge after a thermal fault. `U13` supplies logic before the charge grant but does not limit all source current.
- `TEMP`: `C26` starts empty. an open sensor looks valid from 7.41 to 15.42 ms. the [4,096 cases](timing.py) retain negative margins at cold preflight and hot bias overlap. [03 assumptions](../rearm-03/review.md#the-sensor-can-look-valid-for-part-of-a-fault) still apply. the host does not authorize charging.

## what the evidence covers

`RN1` now has one 10 kΩ pull-down each for `want` and `en`. at +1% resistance, 39.60 µA into the pull alone reaches the regulator's 0.4 V low limit. at −1%, a 3.3 V high costs 333.33 µA. these are sensitivity checks. the high-state leakage row cannot certify an unpowered driver. the `U11` 20 µA output row cannot prove high drive under this load. do not interpolate the 2 V or 4.5 V gate delays to 3.3 V.

see [maker pages and hashes](sources.csv): `SLVSEF9I` p. 5, `SCLS776D` pp. 3–5 and 9–10, `SCLS778D` pp. 3, 5–6, 9 and 16, `SCLS782D` pp. 3, 5–6 and 10, `SCES586E` pp. 6 and 12–13. the models use ideal drivers, averaged supplies, resolved logic and passive timing examples. no proof of clock spacing, actual exposure time, battery protection, discharge energy or hardware operation follows.

the independent review used the circuit and maker files, not the project solver. the drawing, native sheet, inventory, source index and terminal table matched the snapshot. a fresh export matched the net at each of the 395 numbered terminals. this review covers the load path, not a new independent charge review.

| item | sha256 |
|---|---|
| review manifest, 20 files | `df91e080c35319323583003ad5981d6ddf4dfda7e175466a5b477b04fdf23745` |
| reviewed xml | `44948e73795a13533ef6278dd61966522c899eb56f6d6e48cc4c02a7ceaafff9` |
| [native sheet](Minimum.kicad_sch) | `0db4e92c49a5dc6becf21b2c5fa333a4a73efa0c548f2a4f8a32a37533b0845c` |
