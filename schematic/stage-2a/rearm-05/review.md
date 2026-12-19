# rearm-05b · a false rest can still extend a draw

**hold.** the circuit rejects the [04 failures](../rearm-04/review.md#the-timer-can-restart-after-the-stop) on recovery. it can still start late, resume within a window, or start a second window. keep the battery and heater disconnected.

## which edges matter

[schematic](Minimum.pdf) · [numbered terminals](terminals.csv) · [maker documents and hashes](sources.csv) · [test contract](contract.md)

read `U1.1/U7.3` as regulator enable / series switch command. `10` leaves the regulator on. `01` leaves the series switch on. the two commands alone cannot show whether current stops. the tables below use a 1.4 Ω inert model, not a cartridge.

1. `U10` sinks `clear` on a live configuration pin, bus voltage or detected withdrawal. `U12.1` can also sink it on sustained lead loss. low at the **preset** `U8.4` forces inverted `U8.6` low. `U8.1` stays high. the unused positive output `U8.5` is not a probe.
2. with `clear` high, pressure at `U4.2 → U8.3` samples `want` directly at `U8.2`. a low request arms the inverted output. `U12.2` releases `accept`. `U16.11` requires `clear`, pressure, `armed` and `accept` before the request edge.
3. raw `U3.17` clocks **both** `U8.11` and `U15.11`. `U8.9` drives the regulator. `U16.6` requires that command and the second grant (`U15.9`) to raise timer input `U9.2`. `U9.5` drives the switch. the two grants share clock, arm and logic power.
4. `U11.10/.13` store the observed window. `seen` at `U9.1` masks another start. pressure and request both low reset that record through `U11.1`. no `R31/C28` delay remains. low at `U16.11` clears the timer and the second grant. release of that shared clear alone does not clock another grant.
5. withdrawal while the second grant is active raises `U11.4`. `Q2` pulls `accept` low. losing the grant also removes the cause of this pulse. `U10.13` separately detects loss via `R22/R23`. the model does not establish simultaneous capture, pulse width or feedback timing.

see `SCLS782D` pp. 3, 6, 10 (preset, setup, complementary outputs), `SCLS776D` and `SCLS778D` table 7-1 (gates), `SCES586E` pp. 6, 12–14 (timer). the timer can trigger on a rising B, a falling A or clear release under the indicated input conditions. changing a trigger input is not a guaranteed way to end a pulse. no guaranteed 3.3 V delay or hardware deadline follows from the settled model.

## what changed at the load

[04 control](../rearm-04/load.csv) and [05b events](load.csv). each history starts from rest. the frozen package test holds **the running outputs** on the respective board. in `.5/.6/.8/.9` order these changed from `1001` to `0101`. the physical role of `U11.1` changed too. the fault still forces that pin high.

| fault, event | 04 load | 05b load | 05b commands · cumulative starts |
|---|---:|---:|---|
| healthy low draw | 2.0734 V | 2.0734 V | `11` · 1 |
| high `U11.1`, request first, repair under pressure | 2.0734 V | 23 µV | `00` · 0 |
| same fault during a draw, release and restore pressure, repair | 2.0734 V | 23 µV | `00` · 2 |
| active `U8`, pressure returns after 3 ms | 2.0734 V | 8 µV | `10` · 1 |
| active `U8`, pressure returns after 7 ms | 0 V | 3.6 µV | `10` · 1 |
| `U8.8` low, pressure release | 0 V | 0 V | `00` · 1 |
| open contact beyond `P1`, then return | 2.0734 V | 2.0734 V | `11` · 1 |

zero means zero at recorded resolution. 05b holds the calculated capacitor voltage through the instant of pressure return, then separately settles. at 3 ms `proof` is 0.5771 V, still above the 0.4714 V trip point. timer permission has already cleared. the 7 ms sample falls below the threshold. neither duration is a hardware limit. the model requires a fresh draw after repair. it does not count a prevented start as proof of interruption.

## three failures that a single on/off reading misses

- **retrigger on fault onset.** in `idle-used`, `U11.1` high clears `seen` while `U9.2/.3` stay high. the falling A input is itself a trigger. commands stay `11`, starts rise from one to two. after expiry, the same fault before voltage detection gives `10 → 11`, 2.0734 V. after detection it gives `00`, 23 µV. repairing the fault was not the cause. see `expires` and `expires-after-proof`.
- **delayed first start.** hold only `U15.9` low on a real request. after 1 ms, restoring it while the lead detector still permits operation gives `10 → 11` and the first pulse. interrupting the same pin after a recorded start does not create a second pulse. a shared `U16.11` low clears both receivers; a fault only at `U9.3` need not clear `U15.13`. see [receiver tests](test_stop.py).
- **return within one window.** a 1 ms regulator loss or suppression of `U8.9` permits restoration to 2.0734 V without a second trigger. opening the wire beyond `P1` leaves the pickup at 2.1327 V with zero simulated load current. on return the inert load again takes 1.4810 A. the board does not measure that current. `C2/C3` hold 45.48 µJ at the modeled low output using nominal capacitance. that is not a bound on delivered energy, short current or retry.

[328 fault inputs](vectors.csv) produced 360 histories. 32 whole-package repairs left the two feedback gates without a unique winner in the simultaneous-update model. [the sweep](vectors.py) follows both stable results. this does not predict analog resolution. 160 inputs kept both commands high and the count at one until the stop. these gave `00` in 97 cases, `10` in 23 and `01` in 40. 28 other inputs had already produced an extra trigger. none of these counts is a failure rate. the sweep covers the load outputs of `U15`, not its charge outputs. pressure spoofing, a blind common detector and arbitrary pulse order remain outside the sweep.

## why neither passive change qualifies

**faster lead sensing.** [passive transient comparison](timing.json) uses a linear rise after 250 µs to 95% at 1.25 ms. `SLVSEF9I` pp. 5, 9 gives typical regulator behavior, not a measured lead waveform. an added 500 µs delay is a sensitivity test. the threshold is 0.4714 V. the two 10 kΩ parts are a rejected comparison, not fitted.

| `R24/R25`, each | minimum at start | minimum with added lag | after 1 ms at zero |
|---|---:|---:|---:|
| 100 kΩ | 1.2819 V | 1.2109 V | 0.8609 V |
| 10 kΩ | 0.5500 V | 0.2764 V | 0.1426 V |

the faster pair sees the brief loss but can also veto startup. neither detects an open beyond the pickup. [tests](test_timing.py) repeat both ramps at half the time step.

**charger preflight.** the [4,096-corner screen](preflight.json) holds the divider design fixed. the prime-only interval for nominal `R27` is about 66.51–90.40 kΩ. the fitted 100 kΩ fails the cold screen. rejecting +45 °C on the hot side with both biases sustained requires at least 433.86 kΩ in the same screen. there is no shared value. this is not a claim that sustained overlap must occur. use a proven bias transfer or a separate measurement. no trial resistor is approved.

an open thermistor passes through the nominal voltage window from 7.41 to 15.42 ms after prime. the latest modeled upper crossing is 20.22 ms at the fitted resistance. waiting alone cannot fix a settled false permission. the 0.518 ms loss-of-bias example assumes a 2 µA sink, not a guaranteed handoff time. see [assumptions and equations](timing.py), [resistor bounds](preflight.py) and [prior review](../rearm-03/review.md#the-sensor-can-look-valid-for-part-of-a-fault).

## retry after a charge trip

`U15.5 → U14.B2` controls feed. `U3.21 → Q1` controls `U5.4` separately. positive cell current means discharge. at 3.6 V with `U5.4` shorted low, the [raw circuit](charge.csv) goes from −440.9918 mA to +0.5475 mA on trip. the held clock cannot restart it. a new grant edge can restore −440.9918 mA. a failed-on feed is a separate trial. neither operating point bounds the first pulse.

[the offline caller](guard.py) marks the attempt dirty before a grant. a trip, unreadable marker, interrupted caller or failed admission prevents a new attempt. [the guarded comparison](guard.csv) gives +0.5475 mA at the cold retry. only simulated repair, qualified local release and a fresh service edge return to locked. a separate new attempt works. normal confirmed closure lets a healthy caller reboot locked without service. the record survives a simulated caller reset, not process exit or physical power loss. the current schematic cannot prove a clean stop or a service condition. this experiment does not protect against an independent clock edge or change [the validation host](host.csv), which grants no charge.

## independent review and decision

the reviewer traced two frozen exports from numbered nets and maker files, without using project code. the first snapshot at `e985d38` still allowed a new request after false idle with no new pressure edge. interrupting `U15.9` could also retrigger after a completed first start. [05b](Minimum.kicad_pro) moved idle sampling to raw `want` and used the existing NOR gates for window history. the second review confirmed the delayed first start, false-rest retrigger and same-window recovery. the local models reproduced each. no independent approval of analog timing, charge safety or the whole board follows.

| evidence | sha256 |
|---|---|
| first review manifest | `831e7ad0c4cd688361a0b438c378a0b6d677e03708417df9d18b16f334d194de` |
| 05b review manifest, 20 files | `62ff3da7318f8948cdc9fc0655ac9cf0ef46e979c188660c10d2ad6379563a6f` |
| 05b review XML | `c429baec4846a1deda559c4c8b971a9e1792f339bebefbc1ebf986c5bfedfbb4` |
| [05b sheet](Minimum.kicad_sch) | `d966c3cab8ba7eb5d148a4126119b306cebe9798665037c40d3ff366e0b8aa18` |

the native sheet, drawing, parts, source index and terminals matched the second snapshot. a fresh export matched the net at all 391 numbered terminals. [the release decision](outcomes.json) remains on hold. the next design must prevent extension even when the mask fails, limit delayed starts, and prove load continuity independently of the lead voltage. do not try to qualify this by stretching either delay.
