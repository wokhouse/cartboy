# minimum-02 · functional checkpoint

**passes the minimum simulation checkpoint.** one controller reads pressure, the button, port and battery. the original converter sets the output. the charger powers the logic separately. all three levels work on the modeled resistor. no game, preheat, second controller or new protection design.

[one parts list](parts.csv) · [workbook](non-passive-bom.xlsx) · [system netlist](system.cir) · [numbered connections](terminals.csv) · [results](results.json)

![power paths, available levels and modeled charging](overview.svg)

| checkpoint | delivered evidence |
|---|---|
| stepped output | [previous load study](../minimum-01/DESIGN_SPEC.md) plus the [combined discharge grid](grid.csv) |
| automatic activation and release | [pressure cases](pressure.csv), [controller](control.py) and the [circuit trace](trace.csv) |
| temporary controls | `SW1` selects while idle. `D1` indicates the new setting. the button never requests output. |
| rechargeable battery | [charge trajectory](charge.csv), [six scenarios](charge-corners.csv) and [charge removal](discharge.csv) |
| one integrated circuit | [board simulation](board.py), [device equivalents](blocks.cir) and the inherited converter model |
| size and cost | [block totals](budget.csv), [area allowances](area.csv), [pooled prices](pricing.csv) and [external items](external.csv) |
| repeatability | `bash verify.sh` from this directory. no internet, board or instrument needed. |

## what changed at the load

| setting | indicator | A B when enabled | power at 1.40 Ω | first open-circuit point accepted | accepted grid cases |
|---|---|---|---:|---:|---:|
| low | green | `11` | 3.16 W | 3.60 V | 117 |
| middle | blue | `01` | 4.51 W | 3.70 V | 99 |
| high | red | `00` | 6.10 W | 3.95 V | 54 |

**high loses availability first.** 3.30 V in phase 2 was the required voltage *under load*. the same voltage at rest leaves no allowance for voltage drop. the controller now decides before the draw and monitors voltage again during it. it refuses a setting rather than substituting a lower one. these are points on a 50 mV grid, not physical thresholds or cartridge settings.

the existing 13 placements remain. `U2` and its local `C5` now use regulated `v33`, so their control levels track the controller supply. `U1` still takes power from the pack. the switch only sees the interior divider taps. `EN` remains separate: `00` selects high, not off. the unused `10` alias never appears as a request.

## phase 3 · pressure and selection

one `CH32X035G8R6` replaces the scripted decisions of phase 2. the pressure switch alone cannot store a button selection, read the pack and decide whether a level is available. the [host logic](control.py) runs in 10 ms samples. it is not a firmware image.

- boot to low. see idle before accepting a draw. a press lasting three idle samples advances once. keep the setting in memory through draw and release. discard a press that began during a draw. the temporary indicator shows the choice for 300 ms.
- route a dry pressure branch from the [ref 624 socket concept](../interfaces-01/README.md) through a sealed takeoff to the sensing face. vent the opposite face to ambient through the separate board opening. do not treat the bore as a terminal. neither thread fit nor a hollow center proves that the reference cartridge transfers pressure.
- the YTL sheet lists a typical −100 Pa threshold and 30 ms turn-on at 3.7 V. sheet 3 grounds `TM` while sheet 4 says to leave it open.[2]
- choose sheet 4 for the **model**. assume active-high `GATE`, release on pressure recovery, 12 s sensor limit and the same response at 3.3 V. use 80% transfer for the example. at −170 Pa the model responds with 60% transfer but misses with 40%. we have no measurements of pressure transfer, polarity or release time.
- on an accepted edge, set `A/B` with `EN` low. sample again before enabling. release withdraws `EN`. a denied held draw cannot come back on its own if voltage recovers.

### control inputs

the [terminal table](terminals.csv) maps the QSOP28 pins. `PA0/1/2/6` sample `bat_s`, `cc1`, `cc2` and `usb_s`. `PA4/5/7` drive `A/B/EN`. leave the second functions of bonded pins inactive. keep the reset option `00`, `PC17` low at boot, debug and serial pads available. disable native USB and PD. the reference lists 75 µA in stop and 4.2 mA in the selected 48 MHz active example.[1]

`R5/R6` and `R7/R8` each halve their input. use 3 MHz sampling clock and 11 acquisition cycles. source resistance is about 5 kΩ. model a 12-bit converter. the pack lower estimate uses 3.267 V, the high divider ratio, 2 µA pin leakage, half a count and 24 additional counts. the latter is a trial allowance, not a guaranteed 3.3 V error. enter forced regulation before measuring. no decision uses a hidden charge fraction or future load voltage.

`start floor = loaded floor + 0.20 Ω × (upper output power / (0.85 × loaded floor) + 0.015 A)`. the input cost includes the feedback divider. reserve 3.20 V for the full system on low and middle, 3.30 V on high. on a running draw the voltage already includes sag, so do not deduct it twice. 0.20 Ω is an assumed **whole source** ceiling. it needs a measurement at the board connector.

## phase 4 · power and charging

choose the protected `LPHD7430085` family as a reference. its drawing lists a 2 Ah single pouch, a 5 A maximum discharge, a 10 kΩ temperature sensor and the `43645-0300` housing.[5]

`J2` is the board half. `POS / NTC / NEG` are logical nets only. pack leads and the keyed mating housing belong to the pack set, not three additional board parts. the simulated temperature return is negative. physical cavities, actual impedance, capacity curve and crimps still need confirmation. the largest modeled normal draw in the grid is 2.1054 A from the pack.

`U5` powers `SYS` from the pack or the input. `U6 TPS63031DSKR` makes the fixed 3.3 V logic rail. it uses power save at rest and forced switching for measurement. its specified forced-mode output spans 3.267–3.333 V.[4]

at 3.7 V open circuit and 0.10 Ω, the power balance gives 0.333 mA in stop and 7.31 mA awake at idle. the always-connected pack divider alone accounts for about 0.185 mA. the model assumes 75% conversion efficiency in stop and 85% awake, plus input allowances of 35 µA and 2 mA respectively. the output stage uses 90% in the nominal sweep. the simulator does not estimate device life.

### charging path

`J1` is power-only. `R9/R10` provide the two orientation lines with pull-downs. `U3` samples both lines and the divided input. the simulation uses a controlled 5 V source with one 22 kΩ or 10 kΩ pull-up. accept one line between 0.76 and 1.97 V and the other below 0.15 V, with an indicated 4.6–5.35 V bus. these are model windows, not USB compliance. default-current and unpowered plugs do not charge. no data or power negotiation.

`SW2` represents a closed cover that excludes a plug. a scan supplies about 330 µA through the contact, within the listed resistive rating.[6]

the scan goes low in stop. after waking, read cover position before a draw. the simulation treats the switch as a perfect witness and does not infer vacancy from bus voltage. an occupied port ends a draw, including the dead-plug example. the mechanical proof is later work.

`U5 BQ25185DLHR` can supply logic before the controller enables charging. `RN4` pulls `CE` up to `SYS`. `Q1` pulls it down on a valid charge request. a depleted 2.75 V model starts with the logic off. the default USB example brings up logic without charging. a supported source then allows precharge.

- table 6-1 selects 4.10 V and the high input class at 100 kΩ. the 5 V input limit spans 995–1100 mA. the timer is 360 minutes. `ISET` uses a nominal 300 AΩ gain.[3]
- with 680 Ω the current targets are 88.24 mA precharge, 441.18 mA constant current and 44.12 mA termination. the 995 mA input corner minus 490.20 mA worst programmed current and 15 mA other load leaves 489.80 mA. the nominal 25 °C temperature input is 0.380 V. this single-point model does not qualify the pack temperature range.
- the six synthetic charge curves reach termination in 251.8–323.2 minutes. the nominal example takes 278.7 minutes. these figures depend on the assumed [open-circuit curve](supply.py), fixed capacity, source resistance and an unrestricted thermal environment. the actual charger can reduce current and defer termination during thermal regulation.[3]
- `charge.csv` counts positive current **into** the simulated cell. `trace.csv` and `grid.csv` count positive current **out**. `discharge.csv` repeats a low request at decreasing charge fractions until refused. it is not a continuous-use prescription.

## inventory and area

| block | placements | consumed per board |
|---|---:|---:|
| original power levels | 13 | $2.3003 |
| control and indication | 10 | $0.7350 |
| pressure input | 2 | $0.1631 |
| charging and connectors | 15 | $3.7343 |
| logic supply | 5 | $1.1246 |
| **total** | **45** | **$8.0573** |

27 distinct assembly codes. 12 non-passives including seven semiconductor packages excluding the indicator. [non-passives](non-passive-bom.md) are a subset, not a second list to add. [catalog evidence](evidence/catalog.jsonl) uses the saved December 18, 2026 PT observations. [origin rows](evidence/catalog-origin.csv) preserve the source of each quote. no fresh availability or reservation claim.

five boards consume 225 pieces at $40.2865. applying `max(minimum, quantity + loss)` gives 384 pieces and $8.84312 per board. applying losses after minimums gives $9.07788. these are alternative billing assumptions, not quotes. eight lines fall below the separate placement minimum at consumption. the table also tests that constraint. exclude boards, assembly, fees, shipping, [pack, harness, socket and mechanical sets](external.csv).

`U4 C49230424` contributes $0.1610 and one placement. the stored service says wave/manual despite the manufacturer's surface-mount drawing. carry it as conditional until factory preparation. the other 26 codes cover $7.8963 in consumption.

[area](area.csv) sums one rectangular allowance per package to 817.03 mm². add 48 mm² for seven test pads and two lead lands. at 60% utilization the one-face planning estimate is **1,442 mm²**. at 70% and 50% it is 1,236 and 1,731 mm² respectively. these are planning assumptions, not measured footprints or routed fit. `J2` and `J1` drive the mechanical budget.

## replay and handoff

```sh
bash bom/stage-2a/minimum-02/verify.sh
```

requires Python 3.10+ and `libngspice.so.0` (tested with 47). the frozen baseline stays in `minimum-01`. the new driver reuses its transfer equations, SPICE blocks and simulation interface. it replaces the scripted decisions. the [system deck](system.cir) is a self-contained middle-level example. [board.py](board.py) couples the physical pin voltages back to the host logic for 52 scenarios, solving before and after each decision. the samples include independent stimulus changes, not a continuous real-time waveform. the source/cell and regulator models are behavioral, not transistor-level models.

the [grid](grid.csv) uses 30 open-circuit voltages, three source resistances, three dummy resistors and three requests. 270 delivered the requested level, 324 declined, 216 had no logic supply. the counts reflect grid coverage, not use probabilities. the pressure and battery sweeps are Python models. the circuit trace uses ngspice. the separate power calculation agrees within 15 µV at the simulated output. this only checks model consistency.

two independent calculations reproduced charge settings and the counted parts subtotal. the checks did not qualify hardware. `workbook.py` can check cached workbook values with `openpyxl` and `xlsxwriter`. the standard replay needs neither. [source index](evidence/sources.csv) includes exact document hashes and the pin evidence reused from `r01` by part rather than reference number.

**stop here.** no board layout, fabrication, production firmware, powered tests or actual cell or heater. the next phase is the combined review of unintended activation, interruption, temperature, charging protection and recovery. keep the unresolved sensor, connector and mechanical assumptions attached to this revision. preheat, locking and the game link stay outside this checkpoint.

## sources

[1] https://file.wch.cn/download/file?id=443 · wch · CH32X035 V2.3

[2] https://file.icallin.com/static/lcsc/documents/2026-01-22/fa2eb09bb983524a9b942efd66802ecb.pdf · ytl · YLLCGQ-01-2718-DA1

[3] https://www.ti.com/lit/ds/symlink/bq25185.pdf · ti · BQ25185 SLUSF65B

[4] https://www.ti.com/lit/ds/symlink/tps63031.pdf · ti · TPS63031 SLVS696D

[5] https://www.lipoly-battery.com/wp-content/uploads/2024/05/LPHD7430085-2000mAh-5A-with-Molex-43645-0300.pdf · lipol · LPHD7430085

[6] https://industry.panasonic.com/ap/en/products/control/switch/detector/number/ese18l11a · panasonic · ESE18L11A
