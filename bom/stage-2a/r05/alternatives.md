# integration does not remove the downstream fault

[decision](DESIGN_SPEC.md) · [component documents](evidence/sources.csv) · [search results](evidence/discovery.jsonl) · [exact-code checks](evidence/added.jsonl)

## application-specific chips

some commercial designs can replace several packages with one. their behavior also changes. this check used public documents and factory catalog records only. it did not identify any part in the commercial photos.

| chip | catalog codes | decision |
|---|---|---|
| `NSL0100` | `C49023247 C53463335` | reject for charge accuracy and lack of a documented host interface |
| `NSL2020B` | `C49021832 C53463336` | reject for charge accuracy and lack of a documented host interface |
| `EC0059H EC0050H` | no exact result | no factory route established |
| `EC0051E` | `C17954276` is `EC0051-000` | unrelated search hit |

- [NSL0100](https://datasheet.lcsc.com/datasheet/pdf/41b60197ffe065e814da2b9a6fcfc222.pdf?productCode=C49023247), v2.0 pp4–5,7. pin 1 accepts a pressure element. pins 5 and 6 drive the load. the example has a capacitor, a pressure element and one indicator outside the chip, excluding power and load. there is no corresponding port for independent level selection or controlled preheat. the charge table gives 4.15–4.25 V, above the 4.20 V ceiling at the upper end. page 1 says 650 mA. page 5 says 420–580 mA with 500 mA typical. do not use either as a guaranteed limit for a different part.
- [NSL2020B](https://datasheet.lcsc.com/datasheet/pdf/9b23e3a879b670396279051b513d7a82.pdf?productCode=C49021832), v2.0 pp1,4,6. pins 4 and 6 give sensor input and load output. the 3.5 V figure is for no load. 4.2 V ±50 mV also permits 4.25 V. the two chips list an 8–12 s timeout. that does not establish independent restart denial.
- these documents apply to the two `WXNSIC` records. do not infer identical internals from the names on the two other records. all four pages present wave soldering. the detail records specify `THT`. the drawings show surface packages. no process exception or electrical credit.
- [EC0059H](https://www.hotchip.com.cn/ec0059h/) combines sensing, charging and switching. [EC0050H](https://www.hotchip.com.cn/ec0050h/) and [EC0051E](https://www.hotchip.com.cn/ec0051e/) advertise an external transistor drive. the brightness steps refer to a lamp, not evidence of three regulated load levels. the same catalog search found `C49118551` as a control. a catalog miss does not prove worldwide absence.

## replace the regulator and selector together

[TI SLVSFS3B](https://www.ti.com/lit/ds/symlink/tps62869.pdf) pp3,7,13–15,21–24. `TPS6286920CRQYR` supports a programmable 0.8–3.35 V range. it starts at 1.2 V. the serial interface becomes available after the enable delay. power must start behind open isolators.

| comparison | positions | parts per board at five |
|---|---:|---:|
| `U11 L2 C18 C19 C20 C22 R35 R36 U12 C21 R37 R38` | 12 | $2.2691 |
| serial selection and support | 7 | $8.2783 |
| whole trial with this change only | 190 | $41.0373 |

[trade calculation](review5.py) · [totals](totals.csv). use `C3190182`, `C19191670`, two `C3039698`, two `C1517827` and one `C66697` pull array. this uses the example in table 9-2, with no selector resistor for the fixed-start option. count the available `XAL4020-221MEC` packaging candidate, not an assumption of equivalence. no claim of simultaneous pin availability. the inductor price drives this comparison. the controller chip alone already costs $2.5366.

- the output text recommends at least 30 µF effective. table 9-3 also shows a single 22 µF option. keep the larger trial bank. prove the effective value under voltage and temperature.
- default overload handling retries. disabling retry changes the response after 32 current-limit events. reset, thermal recovery and software control still matter. table 8-8 calls the register write-only but lists read/write fields. do not assume readback. no delivered-current measurement or charge retention credit.
- `MIC23356-SAYFT` and its `-TR` variant showed zero assembly stock. [DS20006130A §4.15](https://ww1.microchip.com/downloads/en/DeviceDoc/MIC23356-Data-Sheet-20006130A.pdf) describes retries before final shutdown.

## other regulated stages

- [LM3645](https://www.ti.com/lit/ds/symlink/lm3645.pdf) pp5,13,18–19,48,58. the example uses the chip, an inductor and two capacitors before interface pulls. current accuracy at 2 A is ±7% under the stated flash test. one channel cannot cover the highest dummy point. the short detector can stop only the affected channel. a status read can permit a pending enable. no equivalent resistor drive or maintained stop.
- [DRV8214](https://www.ti.com/lit/ds/symlink/drv8214.pdf) pp4,7–8,29–30,33,51. the bridge includes current sensing. it controls time-average motor voltage, not the mean square voltage that sets resistive power. its voltage tests use higher supplies. both overcurrent and thermal recovery default to retry.
- [TPS25210L](https://www.ti.com/lit/ds/symlink/tps2521.pdf) pp23–24. a hard short can produce another turn-on after a nominal 30 µs. [TPS22950L](https://www.ti.com/lit/ds/symlink/tps22950.pdf) pp6,13–14 can resume current limiting after a transient disconnect. neither suffix removes the need for a maintained stop.

these are exclusion tests, not other inventories. none qualifies a smaller board.
