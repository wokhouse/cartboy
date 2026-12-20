# 09 · what the controller should own

**Take the 61-position selector forward for electrical review. Do not build it.** `08E` at `1bf7c70` remains the only current route. These are alternative pin lists and an executable control policy, not a layout change, MCU image or sign-off. Battery and heater stay disconnected. Do not run these pin assignments on 08E. Its selector works differently.

[Parts](parts.csv) · [changes](delta.csv) · [all 28 pins](pins.csv) · [cost](budget.csv) · [controller](policy.c) · [normal flow](controller.csv) · [faults](stops.csv) · [open decisions](coverage.csv)

## Decision

| separate option | fitted | semiconductors / non-passives | electronics USD each, five boards | decision |
|---|---:|---:|---:|---|
| 08E control | 65 | 15 / 19 | 11.22332 | unchanged, not released |
| `select` | 61 | 14 / 18 | 10.63994 | prototype candidate; validate feedback and readback first |
| `mcu` | 60 | 14 / 18 | 10.49212 | reject: input dropout can restart the socket before the next sample |
| `linear` | 59 | 14 / 18 | 9.68374 | separate alternative to `select`, not stacked with `mcu`; reject unchanged thresholds |

`select` drops U2, C5, R2 and R3, substitutes R1, and rewires two resistor arrays and U3. That is four placements, one semiconductor and $0.58338 less in this purchasing model. It remains 11 placements above the target. No PCB area saving has been measured. The 60-position option only saves another $0.14782. It needs Q3 in place of U11 and its bypass, not a free software substitution.

[Five-board price rows](prices.csv) aggregate common ordering codes before minimums and losses. `pool` buys max(minimum, demand + loss); `consumed`, `patch`, `after_min` and `purchase` are alternate scenarios, not additive. The [saved catalog](catalog/) updates the changed resistor, reused MOSFET, DBV feed and screened linear alternative on Dec 19, 2026 PT. Other codes retain the [08 evidence](../lean-08/pricing.csv). This is not a quote or a stock reservation. No board, fees, assembly, test, shipping or external assemblies. The non-passive subtotal of $9.30018 still exceeds the $8 review line. [Reference sites](sites.csv) and [coverage](coverage.csv) are for `select` only. The nine bare contacts remain; no feature removed for count credit. Neither physical preheat nor game hardware is implemented.

## What moved into the MCU

The old study already assigned ordinary policy to the MCU. [The C kernel](policy.c) makes the decisions executable without Python on the target side. It adds direct selector control intent, inverted-latch readback and an explicit two-write cancellation plan. The host library and the freestanding RV32IMC object are compiled from the same file. Only the host library was run. There is no GPIO driver, programmed chip, interrupt scheduling, button decoder, nonvolatile storage or battery test.

- Boot locked. Explicit unlock at rest, then idle, pressure, recheck, one request. Ignore setting changes mid-draw. No manual output or preheat. Earlier controls used 10 ms samples; 300 requested samples and 25 quiet samples are counts, not verified elapsed times. Refusals cannot extend the request. Battery admission uses the stricter of the revised and old headroom screens. Recheck at selection and while active. Above code 2695 even the existing lower-bound estimate exceeds 4.20 V: refuse as implausible, not as overvoltage protection.
- `step` decides draw intent. `first_write` revokes permission before dropping the regulator request. A time-separated hardware write is still needed. `select` uses PB12 high to kill; `mcu` uses PB12 low. The abstract drive word is **not** a port value. Validate PB12 defaults, reset and output ordering before writing a driver.
- U3.2 PC16 reads the complement of the socket latch through the spare RN10 3:6 resistor on `select`. The other two sense arms and the hot reference remain. This limits contention with U11.3, not isolation. Do not drive PC11, PC16, the USB PHY or a pull on that bonded pad. Leave PC10, PC14, PC15 and PB5 idle. Preserve PC3 reset, PC17 boot, debug and serial pads. Confirm reset options and actual loader behavior. Do not count latch readback as current feedback.[1][2]
- Capture pressure release, cancellation, source loss and wrong output separately. Use raw lead and return samples to check for unexpected power and missing load. A wrong level can reach the first pulse. A brief contact loss can still fall between samples. A fresh service input after rest returns only to locked. Severe history is caller-supplied across reboot; unreadable means blocked. Persistent storage, interrupted writes and real loss of power are unproven.
- `charge` consumes the same sampled inputs after `step`. Two off observations precede the temperature probe; then require the bias rise, release and fall before CE. Withdraw both requests on a failed check, source change, release fault or invalid reading. Require a clean detached interval after a rejected session in the same boot. Bits 0/1/2 are probe / feed / enable. Neither voltage readings nor a requested disable prove physical charge current. Do not infer a hardware charge lock across CPU reset. Both CC orientations and VBUS inhibit draw; a silent cable cannot be distinguished. This is not a general USB source implementation.

## The selector is the useful cut

Keep the 3.3 V supply, U1, L1, C1–C4, R4, the regulator and switch off-bias arms, and the independent switch. R1 is now 6.65 kΩ (`C861536`), from output to feedback. The other two RN1 arms each add a 10 kΩ path from feedback to an existing port pin. PB8 and PB7 are either floating without pull or driven **low**, never high. Ordinary GPIO on this part is not a general-purpose open-drain output. Preload the low latches before changing modes. Both ports float at reset; that selects the low ratio, not OFF. The separate enable and socket switch must be off. Serialize the two GPIO configuration words with charge, probe and permit control. Check leakage and injection with MCU power absent.[1][2]

In [the DC screen](corners.csv), masks 0/1/2/3 are numbers of switched legs encoded as bits, not old physical logic levels. 1 and 2 both select middle. With 3.6 V input and a 1.4 Ω inert load, ngspice gives 2.062 / 2.441 / 2.821 V across the load, versus 2.031 / 2.427 / 2.824 V for 08. These are characterization points, not validated settings. Formula: `Vout = Vfb + R1 × (Vfb/R4 + Σ Vfb/(Rleg + Ron) + leakage)`. Use 594–606 mV feedback, 0.1% fixed resistors, 1% legs, ±0.05 µA feedback leakage and ±2 µA per floating pin. A nominal 10 Ω sink swept over 0–100 Ω is a sensitivity assumption. The 0.4 V maximum at 50 mA is not a measured on-resistance at this small current.[1][3]

The [same expanded grid](limits.py) uses rail endpoints 3.267/3.333 V, 1.3/1.4/1.5 Ω, 20 mΩ each for switch and wiring, 30 mΩ shunt ±1%, ±1% divider scale and separate ±24-code ADC offsets. 08 uses its own divider and decision function. The two middle combinations are deliberately included on both sides. Neither accepted another level in 1,536 wrong-level comparisons per design. The new logic rejected 67 of 768 matching endpoints versus 55 with the prior selector. This is a stress grid, **not a field rate**. It extends the earlier nominal 432 checks. The first nuisance refusal appears at ±5 codes in the [error sweep](sensitivity.csv). Establish the real error before adjusting thresholds. Do not widen them based on a synthetic sweep.

The remaining low-corner margin is only about 5 mV over the reference floor at the assumed path loss. The converter's compensation rule gives 4.71, 5.90 and 7.10 nF for the three effective lower resistances. C4 is still 4.7 nF. This discrepancy is not proof of oscillation. Require stability, overshoot and startup evidence for each ratio, including a stuck selector, before adopting it. If one capacitor cannot serve all three, reprice the fix or keep U2. The DC model cannot settle that question.[3]

## Where taking more out fails

- **Uncommanded return of enable.** `U8` stores permission after pressure and a subsequent request. `U11` clears it when an active request falls. `mcu` removes U11/C22, changes the PB12 default to inhibit, and uses Q3 through RN10 to preserve immediate release and the timer/port/current vetoes. [Pairs](gaps.csv) are regulator enable / socket switch command, not measured current. Commanded withdrawal works on both: `11 → 10 → 00`. During continued pressure, an uncommanded low and return on the shared request between samples gives `11 → 01 → 11` in `mcu`, including 2.062 V again in the settled model. `select` gives `11 → 00 → 10`, no load voltage. The controller catches a gap that overlaps its sample. The event assumes a pulse long enough for hardware but invisible to the task, not an observed board glitch. This is a single-line disturbance, not an arbitrary broken board. The physical pulse width and restart energy remain unknown.[7]
- **Frozen CPU or a short.** With a valid start then no CPU progress, release, either CC, VBUS, overcurrent and timer expiry individually command `10` on both candidates. [Pure software](stops.csv) leaves `11`; simple level gating reasserts on recovery. Leave U7/U8 and the hard deadline in place. A voltage stimulus at the timer input is not a time measurement. MCU watchdog reset uses HSI/1024, not a separate proof of interruption. Stored output energy is present without any fault. In contrast, a welded switch plus a frozen CPU, or an open Q3 plus a stalled CPU, are combined stresses, not single-fault evidence. Do not assign invented likelihoods or add hardware solely for coincident unrelated failures.[2][7]
- **U10 and U12.** Keep all eight functions: CC1, CC2, current, hot feed; elapsed time, VBUS, cold and hot CE. MCU sampling handles routine source checks, temperature decisions, accuracy and diagnostics. Moving one detector frees no package. The MCU's three comparators cannot stand in for two four-channel devices here. Their negative inputs are PC3/PA23, PC3/PA22 and PC3/PA2. PC3 is reset, PA22/23 are not on G8R6 and PA2 reads CC2. No unrestricted alternate pin or hardware break path was assumed.[1][2]
- **U6 and U13.** The [linear option](power.json) keeps C13/C15, swaps U6 for `TLV75533PDBVR` and drops L2/C14. With an illustrative 3.18 V loaded pack and 40 mV total path loss, a tracking 3.14 V supply gives battery code 2074, the same as about 3.342 V on a regulated supply. Simultaneous output feedback still passes; low run continues. The fixed 3.3 V control reads 1973 and stops. This challenges the 3.20 V policy floor, not a claim of cell damage or actual dropout. Internal reference ADC15 is unavailable on some lots. A different calibrated reference or earlier verified cutoff would reopen the decision. The LDO cannot boost.[4] U13 selects the higher source and allows USB power with feed off.[5] With an open pack protector and only SYS feeding the logic, starting the controller would require its own prior permission. The reachability check is not cold-start qualification. Do not remove the common inlet bypass C25 with U13.[1][2][4]

The selected logic supply is still TPS63031 in forced mode, not the linear alternative. Check its idle draw and the U13 handoff under load.[5][6]

## Hold and next decision

[Charge replay](charge.csv) uses DBV pin 1 input, 3 control, 5 tied to 6 output. This is the 08 behavioral charger with a static 80 mΩ switch and 150 Ω discharge, not a device validation. The switch resistance is a 200 mA test point, not guaranteed at the modeled current. Negative cell current is charging. A 22,897 Ω cold demand after healthy admission leaves about 441 mA flowing with **either** `CE_N` grounded **or** `U12.14` open while commands remain high. A software sample stops it, with no elapsed-time guarantee. Grounding CE from startup also allows charge during the bias test. Resolve independent cold interruption and this first-current interval before committing copper. Do not add a second firmware test and call it a new stop.[8]

Other holds: actual fault current and clearing energy, timer reset on rapid reuse, sensor pin and air path, pack wiring, supply limits, assembly acceptance, and persistent severe lock. No power, ordering or manufacturing release. No independent reviewer sign-off for 09.

## Reproduce

Run `bash bom/stage-2a/lean-09/verify.sh` from the project root with a writable `TMPDIR`, KiCad 10, Python 3.10+, libngspice, binutils and cached `ziglang==0.15.2` via `uv`. It authenticates the input manifests, exports the 08E schematic in scratch, runs the pin contract and negative controls, builds host and target objects, runs tests and compares all derived tables to disk. It does not regenerate 08E or write hardware. [Source hashes and PDF pages](sources.csv) use file page numbers, not printed labels.

## Sources

[1] https://file.wch.cn/download/file?id=443
[2] https://file.wch.cn/download/file?id=445
[3] https://www.ti.com/lit/ds/symlink/tps62827a.pdf
[4] https://www.ti.com/lit/ds/symlink/tlv755p.pdf
[5] https://www.ti.com/lit/ds/symlink/tps2116.pdf
[6] https://www.ti.com/lit/ds/symlink/tps63031.pdf
[7] https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf
[8] https://www.ti.com/lit/ds/symlink/tps22917.pdf
