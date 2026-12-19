# lean 08 · evidence and limits

[Decision](DESIGN_SPEC.md) · [inventory](parts.csv) · [nine commercial sites](sites.csv) · [risk register](risks.csv) · [model](model.py) · [screens](screens.json)

## Scope

`parts.csv` is a proposed allocation in package pin order, not an export from CAD. One row is one board placement. `U14` is in A1,A2,B1,B2 order. The isolated arrays pair 1:8, 2:7, 3:6 and 4:5. `P+` and `P−` are bare lead and shunt-return pads. Keep the seven bare pads for ground, rail sense, debug data, clock, reset, TX and RX. The protected pouch with custom AUH harness, socket, air path and programmer remain [external](../minimum-04/external.csv). Never give the programmer power authority.

- The comparison reads each prior inventory against its own ordered terminals, not against another revision. The [07 sources](../../../schematic/stage-2a/rearm-07/sources.csv) give maker URLs, hashes and pages. Also see [earlier component sources](../minimum-04/evidence/sources.csv) for the pressure sensor, array pin pairs and connectors. `U10/U12` use LM339LV DYY, not the alternative RTE pin numbers. Check package and lands separately from logic.
- `U3` uses WCH G8R6, V2.3 PDF pp13,26,33. Pins 9/10/11/13/14/15/16 read pack, CC1, CC2, bus, TS, shunt and lead on ADC0/1/2/6/8/4/5. Pins 4/5 use PA12/13, with PC14/15 inactive. Pin 20 reads pressure with PB5 inactive. Keep PC11/10 inactive, PC17 boot low and PC3 reset option readback. No ADC3/7/11/15 credit. Pins 17,21–24,27 carry want, charge, selector B, selector A, prime and kill. Pins 12/18/19 drive RGB. Reserve pins 25/26 without fitting a link. Check sampling time, leakage, rail transitions, boot overrides and flash behavior before pin freeze.
- The forced-mode TPS63031 supply is a trade: pin 7 follows AUX for the 3.267–3.333 V screen (SLVS696D pp3,5,12). Recheck idle drain. U13 uses the higher input with both configuration pins low (SLVSFG1A p10). USB can supply logic ahead of U14. The low-cell trace starts with rails valid, not from a cold ramp. Do not credit that trace with depleted-pack startup proof.
- The cost model checks both archived stock counts and exact part identity against search and detail. At five boards it buys the larger of the minimum and five times use plus loss for each code. [35 codes](pricing.csv), 26 extended, nine basic, snapshots Dec 18–19 2026 PT. The sensor has a process discrepancy. No current availability, fees, assembly, PCB or external hardware included.
- Board space: the passive change alone removes 33 × 0603, 7 × 0402 and one 0805, and adds four 0603×4 networks. The [03c planning boxes](../minimum-04/area.csv) give `33×3.36 + 7×1.60 + 6 − 4×14.4 = 70.48 mm²` less passive allowance. This excludes removed semiconductors. It is not a routed area or a board dimension. Do not assume four separate resistors always occupy more space than an array.

## Behavioral evidence

The [host trace](ux.csv) calls the established [validation policy](../../../study/stage-2a/features/product.py) without changing it. The guard sees external edges before the host reacts. The sample order does not model propagation delay. `charge_A` gives signed cell current at the admitted charge sample only. A blank is not a current measurement. The policy's `observed` field is separate from the test observer. The model maps the new 1% divider bounds to the host's existing decision thresholds. It logs the raw pack code separately. Source admission is for a controlled 5 V sink, not a general Type-C implementation.

**Regulation.** [DC load points](load.csv) use the [averaged buck](../minimum-01/power.cir), nominal switch and wire losses of 20 mΩ each, 30 mΩ shunt, and the reference [1.3–1.5 Ω](../../../references/cartridge/cartridge.md). The ADC spans the two pads, not the bare resistor. Compare `2 × lead_s − sh_s` with the pad span expected over that interval, plus a 5% classifier allowance. Guarded start codes are 2235/2307/2445. Run codes are 2063/2063/2127. The logic refuses unavailable high rather than changing the accepted setting.

The model compares three actual levels, three loads and three expected levels. It tests both rail endpoints, both divider factors and independent ±24-code errors on each channel. The 432 comparisons gave no false level match or false refusal. These are scenario endpoints, not guaranteed 3.3 V ADC accuracy. The screen excludes component drift, settling, current pickup leakage and a bypassed shunt. The controller detects a wrong level **after** it appears. It cannot prevent that first pulse.

**Cancellation.** In [stops.csv](stops.csv), `pair` is `U1.1 / U7.3`. `10` means the regulator is still on while the physical series switch is off. `01` is not equivalent: the switch is still commanded on. `starts` counts rises of the switch command. U8.3 clocks pressure into A, then U8.11 clocks want into B while U11.13 permits it. The U11 NOR outputs detect loss, combine it with kill and require both pressure and A. A clear cancels the pressure grant. A released veto cannot by itself clock a new grant. Test the first pressure, loss, demand held, a new edge without fresh pressure, then a successful fresh draw.

The withdrawal clear is self-terminating. The host now asserts `kill` before lowering `want` and maintains it through withdrawal. In `ux.csv`, `prior`, `after_kill` and `pair` show these steps. A blank intermediate field means no withdrawal that sample. A false pressure indication still looks like a draw. A contact can open and close between samples. A frozen request and a forced closed series switch together are a diagnostic stress, not two independent single-fault passes.

**Deadline and energy.** R38/C32 charge from the pressure grant toward a two-thirds threshold. Q2 discharges through RN8 while denied. `RC ln(3)` is 5.163 s with 10 µF initially empty but 2.582 s at 5 µF. Half-charged storage gives 1.906 s at nominal capacitance. The modeled reset time constant is 97.9 ms. A 3 s ordinary software window therefore cannot be promised under rapid reuse. The event model injects the age voltage separately. No worst-case duration follows from these calculations.

The nominal overcurrent threshold is 2.735 A. With ±1% rail, upper arm and shunt, ±0.1% lower leg and a ±3 mV offset sensitivity it spans 2.554–2.922 A. A 20 µF charged bank at the high rail corner stores 91.19 µJ. A hypothetical 70 mΩ short loop gives 43.14 A initially, not a measured peak. TPS22965 SLVSBJ0F p5 lists 8 A for pulses under 300 µs at 2% duty. Do not extrapolate that row. Check actual loop impedance, capacitance, shunt integral, comparator overdrive and delay, switch stress through turn-off, continuing converter current and time to retry. This calculation does not establish a current or energy limit.

## Charging

The [charge trace](charge.csv) uses a [linear charger model](../minimum-04/blocks.cir), a 5 V source and a cell with 0.1 Ω source resistance. The model assumes switch resistances and a nominal 38 µA TS bias with the adapter present. Negative `cell_A` means charging. Positive means net discharge in that branch, not a leakage specification. This is not a full board power balance. The held tests ignore host interventions. The sampled tests introduce a fault **after** admission and respond to TS and prime readback. Do not interpret one favorable sample as a time bound.

1. Prime the thermistor through RN9 before feed, with CE inactive. Require a plausible sample. Request feed, require a TS rise, release prime to high impedance, require a fall and a valid TS window before enable. With 10 kΩ the nominal samples are 300, 645 and 380 mV. Refuse a missing transition. At 2.75 V the model supplies about 88 mA of precharge. These values describe steady states only.
2. In 07, `U12.13` open defeated both actions. In 08 `U12.13` and `.14` can sink the CE driver, while **U10.13** can independently sink `U14.B2`. The two hot thresholds are each nominally 235.7 mV on separate resistor paths. Under the same 4.7 kΩ demand with `U12.13` open, CE stays asserted but the feed drops to 13.1 mV at its enable pin. Simulated current changes from about −441 mA to +0.545 mA. With `U10.13` open, CE alone stops charging but recovery with both commands held can restart it. The same applies to a welded feed. A sampled stop must withdraw both requests and retain the trip.
3. The first 100 kΩ proposal denied a healthy warm start. A change to 130 kΩ with an extra 10 kΩ upper arm left a −2.18 mV hot margin under adverse leakage. Parking that arm gives 130 kΩ over 10 kΩ. The hot sensitivity is now +13.11 mV. The CE ladder gives +104.99 mV at the cold boundary. The 45 and 10 °C cases assume fixed β3435, 1% R25 and a 36.5–39.5 µA adapter bias. They include two ±2 µA MCU inputs, 1% resistors and rail, and ±3 mV comparator offset. See SLUSF65B pp4,8,18 and SNOSDA4D pp5,12–13. The model excludes ambient-to-pouch lag, sensor bond, reference drift and input clamps.
4. A stuck high prime drive can bias a hot 4.7 kΩ sensor to about 319 mV and allow charging. The sample check reads PB9 after release as well as TS. A high or undefined readback blocks the request in the model. This depends on a live controller and pin observability. With a grounded CE or an open cold sink, 18.41 kΩ still permits charging until the controller responds. Grounded CE can also charge during initial feed admission, before software permits it. The next decision turns on signed current and time under these faults, not more command counts.

## Review findings

The independent pin check used [parts.csv](parts.csv) `268e8899f926768bb746f407005bc219bb8babb18be28d13849f1d18569ed5b6` and the [maker tables](../../../schematic/stage-2a/rearm-07/sources.csv) for U5/U8/U10/U11/U14. The reviewer counted 65 single placements and checked the pressure-first clock order and both nominal hot stops. The reviewers checked pin behavior, not the host implementation or actual current. The earlier reviews used different feed dividers. The following comparisons use the final inventory.

**Withdrawal.** The first review (`fc7954fe577f`, 275 mV feed threshold) found a restart if `U11.1` stays low. The subsequent divider edits did not change that path. With pressure held, dropping `want` alone gives `11 → 00 → 10` on reassertion. Losing the feedback gives `11 → 01 → 11` instead. The [lost-pulse control](stops.csv) returns to 2.031 V without a new pressure edge. The switch command stays high, so the start counter misses this restart.

The [ordered stop test](test_model.py) suppresses the same feedback. Asserting `U3.27` before lowering `U3.17` gives `11 → 10 → 00`. Reassertion under held pressure gives `10`, not `11`. A new pressure edge followed by a new request restores `11`. If pressure drops during withdrawal, the next draw needs no extra release sample in the guard model. Reversing those edges at idle gives only `10`. This is a controller action, not proof of asynchronous pulse capture or protection against a stalled controller.

**Warm start.** The second review (`90b4f1c346e1`, 220 mV) found a −4.68 mV sensitivity at 8269 Ω. With the final 235.714 mV threshold, the nominal preflight margin is +16.32 mV. At 2.9 V drive, 101 kΩ prime, 128.7 kΩ upper and 10.1 kΩ lower, the comparison becomes 219.46 versus 240.13 mV. The [−20.67 mV margin](screens.json) predicts a refusal in that scenario. The ADC would also refuse code 272 before feed. WCH V2.3 table 3-14 (printed p25, PDF p27) specifies the drive minimum at 6 mA, not the nominal 30.5 µA here. Check the actual pin high under load. This is an availability question, not evidence of unsafe charging.

**Cold stop.** The final check found that `U12.14` open leaves both commands asserted at 15 kΩ, or 570 mV. That resistance corresponds to about 14.9 °C, still inside the [pack's ambient range](../interfaces-01/evidence/pack.pdf). A sensor temperature is not an ambient reading. To test a clear violation, assume equilibrium at 5 °C for the endpoint. The nominal 22,897 Ω sensor gives 870.09 mV. This exceeds the external 471.43 mV stop but falls below the charger's 957.5 mV minimum cold entry (SLUSF65B p8).

The [charge replay](charge.csv) starts at 10 kΩ. The suffix identifies the later challenge, not the starting resistance. Negative current flows into the cell. Each row below gives a separate case at 3.6 V. The sampled branch starts healthy and introduces the fault at demand. The held branch includes the fault from startup.

| 5 °C equivalent, mA | held at demand | held on return to 10 kΩ | after sample | after sample and return |
|---|---:|---:|---:|---:|
| no fault | +0.180 | −440.994 | +0.185 | +0.185 |
| `U12.14` open | −440.994 | −440.994 | +0.185 | +0.185 |
| `CE_N` grounded | −440.994 | −440.994 | +0.545 | +0.545 |

The held case isolates hardware behavior. It does not show a live controller ignoring the temperature change. With either fault, separate nominal samples allow charging at 20 °C and stop it at 19 °C. Neither sample specifies elapsed time. Even without a fault, the cold stop releases on recovery with held requests. The sampled trace keeps both requests low on return. This does not prove durable fault memory.

**Why two shortcuts fail.** `U10.13` cuts feed only below its reference. Any `R13` setting that admits 380 mV also admits 870 mV. Reusing `U12.14` as an immediate veto on both paths would leave one common failure. It would also veto normal startup: the two bias sources briefly give 645.45 mV, above the 471.43 mV threshold. The healthy sequence holds the charger disabled during that interval, not its input supply.

**Next comparison.** Keep the same 65 positions as the control. Require charge admission at 10 kΩ and rejection of a cold start. Check charge before permission with `CE_N` grounded. Then test the 5 °C endpoint after admission with each fault separately. Require actual interruption and no automatic restart. Keep both hot tests and a fresh healthy recovery. Track the shared probe drive fault separately. A wider charging window does not justify weaker stops.

## Replay

Use Python 3.10+ and libngspice. From the repository root:

```sh
cd bom/stage-2a/lean-08
bash verify.sh
python3 -B budget.py --screen ../../../schematic/stage-2a/rearm-07/parts.csv
```

The last command returns 2 for exceeding 65. The default check compares generated reports to saved bytes. `--screen` scores a proposed inventory without authorizing it. Review the cost flags separately. No checker rewrites a prior revision. For an intentional regeneration in a scratch checkout use `python3 -B budget.py --write` and `python3 -B evidence.py --write`. Review diffs before changing any seals.
