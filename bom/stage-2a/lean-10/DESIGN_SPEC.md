# 2a · lean 10 · 58-component electrical review

[Editable schematic](../../../schematic/stage-2a/lean-10/Minimum.kicad_sch) · [PDF](../../../schematic/stage-2a/lean-10/Minimum.pdf) · [parts](parts.csv) · [changes](delta.csv) · [numbered pins](terminals.csv) · [checks](results.json)

**Hold before routing.** This is the first schematic of the [09 selector](../lean-09/DESIGN_SPEC.md) with three more cuts. It does not replace the [08E board](../../../layout/stage-2a/lean-08/README.md) for layout work. No order, fabrication, firmware installation or power approval. Keep the battery and heater disconnected.

## What changed

| cumulative change | fitted parts | five-board purchase model, USD per board |
|---|---:|---:|
| 08E routed reference | 65 | 11.22332 |
| 09 selector: omit U2, C5, R2 and R3 | 61 | 10.63994 |
| omit C8, retain reset access and pull-up | 60 | 10.63784 |
| replace R9 and R10 with separate elements of RN11 | 59 | 10.64894 |
| replace C2 and C3 with one 22 µF capacitor at C2 | 58 | 10.84196 |

The 58-part option minimizes placements among these cases, not price or area. It costs $0.20202 more than 09 and $0.38136 less than 08E in the pooled model. The two-capacitor fallback keeps the array and omits C8. It costs less and retains two separate output capacitors. Restoring only C8 to the 58-part version also gives 59 parts, at $10.84406. Neither fallback is a routed board.

The 58 positions include 14 semiconductor packages and 18 non-passives. They exclude two output contacts and seven service pads. All nine [reference sites](sites.csv) and twelve [open outcomes](coverage.csv) stay in scope. The protected pouch, leads, socket and air path remain external. No game electronics, preheat or cover switch. No claim of a smaller board. The targets remain 10 packages, 15 non-passives and 50 placements. A reset filter, input isolation or a new charge stop would count against the total if needed.

[Prices](prices.csv) cover all 58 positions across 34 codes. The [budget](budget.csv) pools five boards by code and uses the larger of the assembly minimum and demand plus loss. This gives $54.20980 for the batch. The other bases are alternatives. The two [new](catalog/C711414.json) [records](catalog/C309062.json) match JLCPCB search, detail tiers and the assembly pages. Retained codes use the 08/09 snapshots, not a new stock check. No inspection, setup, assembly fees, PCB, freight or tax. The U4 process discrepancy remains open. This is not a quote.

## Three decisions and their limits

**1. Omit the reset capacitor for review only.** The maker shows an internal filter and an external 0.1 µF capacitor together. The 300 ns minimum reset pulse width is not a guarantee that shorter noise pulses cannot reset the chip. Removing C8 loses the nominal 1 ms time constant of the external 10 kΩ and 100 nF pair. RN2 pins 2 and 7 still pull U3 pin 8 up. TP05 still reaches that pin. Retain the supply capacitors C6 and C7. Check `USER.RST_MODE=00` by readback. The default `11` selects ordinary I/O, not external reset. See [sources 1–2](sources.csv), WCH figure 3-3, table 3-16 and manual table 20-4.

The host test retains the external latch across a controller reset during a draw. It tries both orders of request loss and cancellation, plus simultaneous settled defaults. All end off. Held pressure through reboot stays locked. A fresh unlock, rest and draw work. This assumes the pins reach their external defaults. It does not test the reset waveform, brownouts, bootloader, flash retention or the actual controller. Restore C8 if the no-filter version cannot pass disturbance, supply ramp, probe recovery and held-request tests. Check both the socket and charging current before accepting reset behavior.

**2. Share a package, not a cable signal.** `RN11` is `YC164-FR-075K1L`, `C711414`. Pins 1:8 and 4:5 provide separate 5.1 kΩ ±1% paths to ground for CC1 and CC2. Both ends of the middle pairs go to ground. This uses eight joints instead of four and adds a common package failure. Check each return, a package loss and a bridge between channels. The [array drawing](sources.csv) uses the four isolated pairs in figure 11. Use the convex footprint, not the concave `TC164` pattern. Do not substitute two 10 kΩ branches in parallel per side. One open would leave 10 kΩ. With an 80 µA default source the model then accepts a higher current class in either orientation.

The powered screen uses both resistor source voltages and current sources from Type-C 2.4 tables 4-27/28. It varies cable ground offset from 0 to 250 mV and adds ±2 µA leakage as a sensitivity. It uses 3.267/3.333 V rails and ±24 converter counts. This does not bound all leakage, thermal drift or debounce. For a valid bus sample and the same modeled sensor sequence, no default source entered charging in 250 distinct code/orientation cases. The controller accepted 248 of 258 medium and 252 of 264 high cases. Some legitimate sources can be refused. These are endpoint checks, not field rates. The total termination must meet the specification, including internal loads. Both live cable signals and bus voltage still inhibit a draw. A silent plug remains undetectable.

**Unpowered inlet hold:** J1 pins 4 and 10 still connect directly to U3 pins 10 and 11, as in 09. At zero controller supply the WCH absolute input ceiling is 0.3 V. A nominal 330 µA source and 5.1 kΩ give 1.683 V without clamping. This is a failed worst-state screen, not a measured pin voltage. Do not assume internal clamps can safely absorb the difference. Resolve isolation, dead-battery detection and current injection before layout. Restoring discrete resistors alone does not fix the path.

**3. Consolidate the filter before U7.** `CL32B226KAJNNNE`, `C309062`, is a 1210, 25 V, 22 µF X7R part with ±10% tolerance. TI table 8-3 recommends either two 10 µF parts or one 22 µF part with 0.47 µH for `TPS62827A`. The effective minimum is 10 µF. The table anticipates 14.3–26.4 µF for the 22 µF option. The non-A device has different limits. The single part is taller and one open now removes the entire filter.

The [Samsung typical curve](sources.csv) at 120 Hz and 0.5 Vrms gives about 5.15% loss at 3.3 V bias. Applying the tolerance and 15% temperature allowance as illustrative factors gives 15.96 µF. An assumed 45% loss instead gives 9.26 µF, below the limit. Neither is a guaranteed bound. Check actual capacitance, aging, ripple and stability. At the modeled high corner of 3.004785 V, the +10% tolerance calculation increases stored energy from 99.32 to 109.25 µJ. The top of the TI matrix gives 119.18 µJ. These figures exclude continuing supply current, overshoot and switching dynamics. They are not a safe fault limit. A short at C2 is upstream of U7 and R32. Prove source interruption separately. Samsung requires a short protection review and calls for consultation before electric heating use (source 5, pp. 31 and 36). No supplier contact or use approval.

## What stayed independent

The controller still uses the 09 pin assignment. RN1 keeps both off defaults. The two selector pins float or sink current. The regulated control supply, fault memory, timeout, restart interlock, socket switch, temperature paths and charger supply switch remain. The stored permission signal at U3 pin 2 is not a current reading. Do not load the [09 host policy](../lean-09/policy.c) on 08E.

- At each setting, losing the request between samples and then restoring it leaves the socket off. Removing U11 in the rejected comparison restores the output at all three settings. The six separate events are release, either live cable signal, bus voltage, excess current and timer expiry. All leave the switch command off through recovery with a held request. `10` means regulator on and switch off. `00` means both commands off. Neither is a measurement of interruption.
- The [DC and policy tests](checks.py) reuse the 09 models only after comparing all unchanged parts and pins. A DC model cannot test a capacitor change. Of 1,536 wrong-level comparisons none passed. The controller refused 67 of 768 matching endpoints. C4 matches TI's low setting calculation, not the middle or high one. Loop stability, the first wrong pulse, the timer duration and actual fault energy remain open.
- Start healthy, then apply the cold demand. Either a grounded enable pin or an open U12 pin 14 leaves about 441 mA of modeled charging until software responds. A timely sample removed charging in the model. This does not establish an independent cold stop. Other holds include lead protection, a detached battery sensor, contact heating and a false pressure indication.

An independent desk review checked the three proposed changes against the 09 inventory and the seven [source documents](sources.csv), not the finished drawing. It flagged the reset deviation, unpowered cable inputs, shared array and capacitor conditions above. The review did not approve hardware. The [08E baseline](../../../layout/stage-2a/lean-08/README.md) remains separate.

## Reproduce

Run `bash bom/stage-2a/lean-10/verify.sh` from the repository root. Use the same KiCad 10.0.6 project libraries, the headless KiCad MCP environment (`KICAD_PYTHON`), libngspice, `uv` with the cached compiler and PyMuPDF, and a writable `TMPDIR`. The script checks the preserved inputs and regenerates the schematic in scratch. It compares the native file, checks fresh parts and pin exports, replays the controller and compares the PDF. The unit tests deliberately reproduce the remaining holds. Passing them is not release approval.