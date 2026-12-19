# 07 · a single open output still defeats both thermal stops

**Hold.** Start with [the charge traces](charge.csv), [pin connections](terminals.csv) and [maker evidence](sources.csv). Under a valid simulated source a single open at `U12.13` leaves the two stop commands high on a hot demand. The event solver and the independent reviewer found the same path. No energized tests, new layout, ordering or build.

## What the extra circuitry changes

There are two changes to existing terminals: `U15.2` takes `unused` instead of constant high, and `Q1.2` now returns through `Q3`, not straight to ground. [24 new terminals](check.py) belong to `U18`, `C34`, `Q3`, `Q4` and `R43`. The draw circuit is unchanged from [06](../rearm-06/review.md).

Read `feed/ce_ok` as `U15.5 → U14.B2` and `U18.5 → Q3.1`. The actual charger enable `U5.4` is active **low**. `RN4` pulls it up to `SYS` unless the `Q1/Q3` series path conducts or another fault sinks it. That pull-up needs a valid rail. Commands are not current measurements.

| settled event | feed/ce_ok | actual enable, healthy circuit |
|---|---|---|
| request `U3.23` low | `00` | high; `U18.13` resets `unused` high |
| request high, after preflight | `00` | high; `eligible` releases both clears |
| `U3.27` grant rises | `10` | high; `U15.3` samples old `unused`, `U18.11` spends it |
| later `U3.21` rises | `11` | low; `U18.3` samples `feed`, `Q1` and `Q3` conduct |
| thermal veto | `00` | high; `U15.1` and `U18.1` both go low |
| sensor recovers, clocks held or only grant cycled | `00` | high; grant is still spent |
| full request reset, grant, fresh enable | `11` | low again, even without local service |

`U3.4` reads a command, not actual input isolation. Both flip-flops use rising edges. The [edge model](charge.py) samples old data at simultaneous clocks. `SN74HCS74` pp. 5–6, 10 do not bound both paths at 3.3 V. Skew can deny a real start. Missing the spend clock can admit a retry after the trip. [Tests](test_entry.py) reproduce the retry with no short at enable. The `spend-missed` row in the CSV additionally grounds enable to test the feed by itself. Do not conflate the two histories. No power-on state is credited without the assumed initial clear.

## Signed current decides the result

Positive current means net discharge. These are operating points of the behavioral circuit for a 3.6 V open-circuit source. They do not establish physical current, isolation, response time or delivered energy. The [paired challenge](charge_control.py) first requires healthy active charge and both active fault controls. `warm` is a refusal test, not proof of interruption.

| event | [06](../rearm-06/charge.csv) | [07](charge.csv) |
|---|---:|---:|
| healthy active | −440.99 mA | −440.99 mA |
| failed-on U14, hot veto with enable held | −440.99 mA | +0.1825 mA |
| same, temperature recovers, commands held | −440.99 mA | +0.1825 mA |
| enable grounded, cold trip, then grant clock alone | −440.99 mA | +0.5475 mA |
| U17.13 open, prime held, 36 → 45 °C at 36.5 µA | −440.99 mA | +0.1875 mA |

The last result comes from `Q4` sinking the prime bias when feed is commanded. `U17.13` still acts on divided `vinchg`. Opening either sink alone rejects the warm comparison. Opening both restores the false permission. That is a combined control, not a claim that two unrelated faults occur together. The held-prime current in `R40`, the interval to adapter bias and the clamp low voltage need evidence. The [static screen](timing.json) models a working low clamp and the failed overlap separately. It does not guarantee the transition. At 7 kΩ, the nominal capacitor loses its hot-side margin after only 0.407 ms without bias. The 25 °C gap calculation does not cover that case.

### Remaining failures

- **One shared sensor output.** In `shared-hot-miss-active`, the thermistor reaches the +45 °C model point. `U12.13` cannot pull low. Both commands remain high, actual enable remains low and simulated current stays at −440.99 mA. The [4.7 kΩ test](test_entry.py) gives 168.97 mV at `U5.6`, below the 235.71 mV external threshold but above the charger's maximum hot-entry threshold of 125 mV. `U12.14` watches only the opposite limit. `LM339LV` pp. 5, 12, 20; `BQ25185` pp. 8, 18. A second actuator on the same signal is not an independent observation.
- **Return without service.** A request cycle alone can replenish credit. A failed-high `U15.5` also allows a later enable edge to restore current without a fresh grant. [The separate caller](guard.csv) refuses retries using assumed persistent state and confirmation of stop. Neither exists as verified hardware here. The [validation host](host.csv) grants no charging.
- **The capacitor remembers a healthy sensor.** In [the opening test](entry.csv), the sensor opens just as an already valid grant is accepted. `C26` begins at 0.34734 V. For an ideal clamp, immediate 38 µA adapter bias and nominal 1 µF, the first-order calculation crosses the cold threshold after 3.757 ms. A simulated enable edge at 1 ms can still authorize charge. Waiting until after the modeled veto denies it. Grounding enable permits charge at admission itself. An open from the start can also look valid at 10 ms. [The model](entry.py) imposes capacitor snapshots, not a measured charger startup, nor a guarantee that current flows for the full calculated interval. A fixed wait cannot prevent an opening at its end.
- **The remaining load risks are real design holds.** The same 383 load samples, 23 host samples, timer histories and passive screens as 06 reproduce here. See [06 limits](../rearm-06/review.md#limits-of-the-result) for unequal reset capture, the unqualified pulse order, startup contact loss and stored energy. No proof of pressure, actual selected level, or empty receptacle from silent electrical signals.

## Review boundary

The physical changes were checked independently against a frozen 14-file snapshot at `9e6644a`. Both source checks passed in the reviewer’s report. The reviewer matched 469 pins and identified the shared hot sink, missed spend, short bias gap and clock ordering. Local solver tests reproduce those cases. The reviewer did not certify the model's signed current. The five corresponding project files matched the snapshot byte for byte. The snapshot XML and a new export both passed the numbered checks. No logic model establishes actual transistor drive, body-diode behavior, setup/hold, back-power, battery limits or board geometry.

- snapshot manifest `ebe2e48f3b27dd0df3d93b1f4fc38b298bccb51918d9daccafbf937e6e3fae96`
- snapshot XML `e770df5180e3ed58cfde811fdc0ba2c8e5400e1cdc9bca4aa403399e0f51f98b`
- native sheet `68220f591d1f3ee17075dae4ccc69d70a6ddb1593370ed051b58878d57bad0b3`
