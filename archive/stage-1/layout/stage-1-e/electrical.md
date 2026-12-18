# charge interlock · stage 1e · review only

**this revision fixes a single downstream gate failure in a model of the charger-enable pin. it does not demonstrate that cell current stops.** both proposed switches remain off the bench assembly. no battery was used. see [the holds](README.md).

## from a stop to a physical pin

`U3.4` is active low. a low requests charge. `R8` pulls it up to `SYS`. in the proposed population the only intended pull-down path is `CE_N → Q2.3 → Q2.2 → CE_MID → Q3.3 → Q3.2 → GND`. the board has no single combined permission gate at the end of the chain. both switches must conduct. `Q2` is no longer the 1d bipolar transistor. do not substitute the old device or footprint.

| input | upper switch `Q2` | lower switch `Q3` |
|---|---|---|
| `U18.6`, `U18.4` hot/cold | `U20.6` | `U23.6` |
| `U26.6`, `U26.4` hot/cold | `U19.3` | `U25.3` |
| both temperature decisions | `U19.6` | `U25.6` |
| charge request and reset released | `U24.11` | `U25.8` |
| gate drive | `U19.11`, `R37`, `R38` | `U25.11`, `R51`, `R52` |

`U19.8` and `U24.8` still participate in the load controls. the two charger decision paths use separate logic packages, but both consume the same sensor leads, request, reset, ground and logic supply. `U26` is near the charger; `U18` is near the pack connector. neither measures pouch temperature. do not assume that both will see the same local fault. [terminal map](review/terminals.csv) · [pin checker](pincheck.py)

## what the fault injection proves

- [control](control/board-1d.json): `U19.3` stuck high with `RESET_N=CHG_REQ=1` allowed charge for hot, cold and both faults. this refers to the hypothetical populated circuit. the old bench omitted its switch too.
- [1e normal states](review/charge-control.csv): four thermal inputs, reset and request. the hypothetical pull-down conducts only in the all-high state. the as-fitted bench has no such path in any state. a controller that always refuses to charge would fail this test.
- [1e fault states](review/charge-faults.csv): each of the 64 states with 102 separate injections. for each of `U19`, `U20`, `U23`, `U24`, `U25`, force one output high or force the four outputs to each binary pattern in pin order 3, 6, 8, 11. separately short either switch drain to source. no forbidden pull-down in 6,528 combinations. 62 rows still conducted when all six inputs permitted it. the named stuck-output tests include `U20.6` and `U23.6`, which now process the original sensor. fault counts are not probabilities.
- [test controls](charge.py): the checker intentionally joins the two gate drivers in a copy and requires the false permission to return. it also reverses each switch separately and requires the ideal body diode to defeat it when the other switch conducts. the body-diode check tests direction, not diode voltage or actual enable thresholds. a logic output stuck high is not an internal power or pin short.
- **remaining failure:** [shared input tests](review/charge-blind.csv) found a false permission when the only asserted stop was hidden by a line stuck high. for instance, if only `U26` is hot, loss of its open-drain hot indication can make both gates see “good”. [two-sensor tests](review/thermal-pair.csv) only show successful inhibition when both sensors actually trip and one indication is lost. a `CE_N` short to ground bypasses both switches. an open `R8`, charger damage, power sequencing, loss of ground, field contamination, gate-drain faults and pack faults are not covered by that 6,528-case result.

## conditional electrical screen

[calculation](bounds.py) · [corners](review/charge-margins.csv) · [results](review/bounds.txt) · [source urls and digests](sources.json)

- [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf), pp. 3, 5, 9: inputs 9 and 10 feed output 8. the high-output minimum at 20 µA is supply minus 0.1 V. using three assumed 3.0/3.3/3.6 V operating points, initial 1% resistor tolerances and ±100 nA leakage sensitivity, each gate network draws at most 15.91 µA dc in this screen. the lowest calculated absolute gate voltage is 2.77 V. for `Q2`, the source must then be below about 0.27 V to retain 2.5 V of gate drive. `CE_MID` can float during turn-on. this dc check cannot prove transient operation.
- [AO3400A](https://www.aosmd.com/sites/default/files/res/datasheets/AO3400A.pdf), rev 3.1, pp. 1–2: 48 mΩ maximum applies at 2.5 V gate drive and 3 A, not at the intended pin current. 100 nA gate leakage is at ±12 V with zero drain voltage. drain leakage uses 30 V with zero gate bias. neither value qualifies this circuit at all temperatures. [drawing PO-00001 N](https://www.aosmd.com/sites/default/files/res/package/SOT23.pdf) calls for 0.80 mm square lands, 1.90 mm paired pitch and 2.40 mm row spacing. local numbering: gate 1, source 2, drain 3. the two 270° placements have the drain on the left. no paste on these six lands.
- [BQ25185](https://www.ti.com/lit/ds/symlink/bq25185.pdf), pp. 4, 7–8, 10, 17: the logic table specifies 0.4/1.3 V at 1.8 V pull-up. `R8` instead uses `SYS`. the listed 5 V input, 3.6 V battery and 100 Ω load case gives 4.41–4.59 V. using the two thresholds **only as targets** gives 308 µA total low-going leakage budget for high, or 945 Ω series resistance budget for low ignoring pin current. validate applicability, actual leakage, startup, off states and charge current at the real terminal. disabling charge does not block supplement current. toggling the enable can clear a safety timer fault. this circuit does not retain a thermal stop after recovery.
- [TMP390A2](https://www.ti.com/lit/ds/symlink/tmp390.pdf), pp. 3, 5, 8–9, 11: `R53/R54` repeat `R33/R34` at 2.15 kΩ and 18.7 kΩ. programmed die trips are 40°C hot and 10°C cold, with 5°C hysteresis. with the specified ±1.5°C grade over 0–70°C and 2.5–5.5 V, nominal trip intervals are 38.5–41.5°C and 8.5–11.5°C. these exclude thermal gradients and dynamic lag. confirm resistor drift, programming capacitance, startup qualification and sampled response. the previously unresolved pouch thermistor limit still applies.

before granting hardware credit, require a separate means to interrupt charge independently of `CE_N`, source authorization, pack sensing and fault retention. verify stop and restart on an instrumented battery emulator. do not connect a pouch or load to this review configuration.
