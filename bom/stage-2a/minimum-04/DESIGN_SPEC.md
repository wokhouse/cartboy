# minimum-04 · separate output disconnect

**engineering study, not for build or power.** the cutoff can interrupt a frozen enable in the model. it does not fix unsafe charge temperature, pin faults, sensing errors or establish a maximum on-time. no cell or heater.

[parts](parts.csv) · [workbook](non-passive-bom.xlsx) · [numbered pins](terminals.csv) · [normal trace](trace.csv) · [fault injections](faults.csv) · [maker documents](evidence/sources.csv) · [previous study](../minimum-03/DESIGN_SPEC.md)

## two physical controls

`U3.17 → U1.1` enables the buck. `U9.5 → U7.3` controls a second switch **after** the inductor and output capacitors. `out` feeds `U7.1/2`; only `U7.7/8` feed `lead` at `P1`. `P2` is return. the existing two bare pads are the boundary, not a fitted resistor. `U7.4` takes bias from the protected pack. `R21` biases its command off. `C16–19` bypass the four new packages.

`U10.2/1/14` pull `U8.1` low on either live configuration pin or divided bus voltage. `R13–16` set nominal trips of 82 mV on either configuration pin or 164 mV at the inlet. `R22/23` set the fourth comparison at half rail. `U4.2` rising clocks `U8.3`; `U8.5 → R17 → U8.13` releases the second latch only with pressure present. `U3.17` must then rise at `U8.11`. `U8.9` releases clear at `U9.3`, triggering one pulse with A low and B high. release sinks `U8.13` via `U10.13`. expiry leaves the latch spent. these are logic decisions, not measured switching times.

| experiment | result with enable held high |
|---|---|
| active → CC1 alone, CC2 alone, or 5 V alone | raw rail remains above 2 V; modeled tip falls below 1 mV in each settled case |
| detach with demand held; retry enable | no output until fresh pressure, then a fresh enable edge |
| release or nominal timeout | switch opens. holding enable high across a new pressure edge does not clock the second latch |
| bridge the disconnect with 20 mΩ, then attach | tip returns above 2 V despite veto. this combined stress is a negative control, not a single-fault pass |
| remove timer expiry with frozen request | still on at 10 s. no independent deadline beyond this timer |
| drop and reassert enable inside the window | output can restart within the old window. **open defect**, not a new timer grant |
| silent cable | indistinguishable from empty. no mechanical switch. physical vacancy is unproved |
| ground `U5.4` through 0.1 Ω with charge request low | simulated charge about 441 mA vs net discharge with healthy disable. no independent feed break |

## changes after the desk checks

- the independent [route 02](../../../layout/stage-2a/route-02/README.md) reviewer found physical pressure could start one sample before removal. the 10 ms reference now needs 25 consecutive clear samples after usb. the delay covers the trial 30 ms qualification. the 4.60 V policy, current balance and circuit endpoint now agree at the tested boundary. the ordinary run limit is 300 ticks; this is not a hardware deadline.
- independent pin and restart review of the pre-change proposal (`parts.csv` digest `b9c9f7ba1df6f0ae04ca4e298362ef3adad599145445e27dfbc69cf6e6bc8065`) matched `U7–10` and the JST drawing. the reviewer flagged a weak pull-up and false recovery delay. `R18` is now 10 kΩ instead of 100 kΩ (330 vs 33 µA at 3.3 V). the RC model now tracks charge on `C20` through `R19`. a 1 ms ideal clamp rebounds to 2.447 V, already above the assumed 1.98 V threshold. from full discharge the crossing takes 8.65 ms. **never credit this filter with a guaranteed idle interval**. the desk review predates that resistor change.
- `U8.5` stays high after release, drawing through `R17`. the 3.70 V sleep estimate changes from 530 to 923 µA with that latch set. a gate glitch can clear spent without clearing armed. the two stops still share the pressure signal. challenge actual pressure, short pulses, chatter, lag, software reset, supply ramps, unpowered inputs and power loss, not only stable logic levels.

## limits and decisions

- `R20/C21`: 470 kΩ × 10 µF gives 4.7 s at assumed K=1. the 3.3 V curves do not qualify this combination. require a bounded timer over voltage, leakage, temperature and effective capacitance before crediting expiry. establish a load-specific safe deadline first. `U7` startup below its recommended input range, output discharge, reverse drive and bias sequencing remain unproved. do not interpret the DC endpoints as transient results.
- short circuit: the nominal 20 µF output bank at a hypothetical 3.1 V holds 96.1 µJ before any continuing converter energy. it is upstream of the new switch but still connected during a fault until opening. neither that number nor the converter current rating bounds the initial peak. require measured loop resistance, fault detection, no retry, maximum interruption time, let-through energy and switch stress limits. there is no downstream current/level monitor or retained severe-fault trip here.
- `U5` provides charge regulation and thermistor input, not proof of the pack's +10 to +45 °C limits. [pack evidence](../interfaces-01/README.md): direct 10 kΩ B3435 sensing misses both entry thresholds. even the recovery screen gives −43.0 and −30.1 mV at the two boundaries. require independent temperature veto and charge interruption, including lead open/short, thermal lag, hot port, cold start and fault retention. cutting the only input without a separate startup supply could strand a depleted pack.
- 100 kΩ `R11` and 680 Ω `R12`: 995 − 490.20 = 504.80 mA headroom **before** system demand. at 1.5 A advertisement, 400 mA remains beyond a 1.10 A input cap before other loads. 4.1205 V regulation corner leaves 79.5 mV below 4.20 V. these are not surge, overshoot, thermal, pack or adapter qualifications. the 5 V model excludes data, negotiation, reverse feed and illegal sources.
- `J2` uses [three-circuit JST AUH](harness.csv), the mounting-side drawing with pin 1 above 2 above 3 at zero rotation. our assignment is positive, thermistor, negative. only the outer power positions use 22 AWG. the reference pouch ships with a different connector. the [external set](external.csv) needs a custom protected harness and verified mating orientation, continuity and thermistor return. not a stock pack selection.

## replay and cost

`bash bom/stage-2a/minimum-04/verify.sh` from the checkout. [results](results.json) cover 810 steady cases and 145 normal samples with three DC solves each. [29 fault endpoints](faults.csv) use input nodes, a separate event model and the behavioral circuit with the CPU command held. passing tests include reproduced failures. no firmware or live I/O. `U4` polarity and test pin remain conditional. the power-only model starts unlocked to exercise the circuit; product lock belongs to a separate host layer.

65 board placements, including 11 semiconductor packages excluding LEDs and 15 non-passives. the stop adds 21 placements and $3.1140 at archived tiers. including the connector swap, consumed cost goes from $7.3949 to $10.2049; pooled parts total $11.55628 per board at five including the modeled loss allowance (larger of the minimum or five-board quantity plus loss per code), before setup, board, assembly and the external set. [pricing](pricing.csv) is historical, not a quote. the total placement count reaches the 65-part review boundary. no parts freeze.