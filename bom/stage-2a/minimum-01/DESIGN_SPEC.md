# minimum-01 · the load and its three power levels

**decision:** use one adjustable step-down converter. a dual switch changes its target voltage. the switch handles only the feedback signal. this gives three distinct electrical power bands on the reference resistors without a processor in the power stage.

[diagram](circuit.svg) · [executable circuit](power.cir) · [one parts list](parts.csv) · [results](results.json) · [source records](evidence/sources.csv)

![three-level step-down circuit and nominal dummy-load results](circuit.svg)

## 1 · what the cartridge requires

the 1 ml `ILEVA FCC01` is the reference, not a specification for everything with a 510 thread. the maker lists 1.4 ± 0.1 Ω and 2.0–4.0 V. [1] treat the two contacts as the terminals of a resistor. keep the resistance of both leads and contacts outside it. the [reference record](../../../references/cartridge/reference.json) and the [63-point electrical envelope](cartridge.csv) separate what the manufacturer says from what we calculate.

- at the terminals, `I = V / R` and `P = V² / R`. the corners of the published rectangle imply 1.33–3.08 A and 2.67–12.31 W. reproducing the upper endpoint is **not** a product requirement.
- with wiring included, `I = Vout / (R + Rloop)`. the load gets `I²R`. the loop dissipates `I²Rloop`. the nominal simulation uses 20 mΩ total for the loop. that is an assumption, not a measured contact resistance.
- electrical power is the rate of energy input. heating also depends on heat capacity, airflow, evaporation, time and changing resistance. the model contains no hot resistance curve or thermal transfer data. the three levels below are electrical test points on inert loads, not instructions for a cartridge.

## 2 · the simplest repeatable adjustment

| approach | decision |
|---|---|
| switch the cell directly | no level control. at fixed resistance a change from 3.30 to 4.20 V increases power by 62%. |
| pulse the cell for a fixed fraction of each cycle | `Pavg = duty × V²/R`. three duties give three levels, but the same 62% drift. compensating for drift requires measuring or estimating the loaded supply. |
| regulate a selectable voltage | **selected.** the converter compensates for battery variation. voltage sets a reproducible band, not identical watts for different resistances. |
| regulate above and below the cell voltage | would extend high operation further into discharge. defer unless we need all levels at low battery. |

the three power bands must stay separate across 1.30–1.50 Ω. all three must work at 3.30 V **under load**. each available level must hold terminal voltage within ±5% of nominal. these are engineering choices, not additional product requirements.

| level | A B | nominal load voltage | load current | load power | modeled power range | first loaded pack point |
|---|---|---:|---:|---:|---:|---:|
| low | `11` | 2.103 V | 1.502 A | 3.158 W | 2.779–3.652 W | 2.75 V |
| middle | `01` | 2.513 V | 1.795 A | 4.510 W | 3.978–5.197 W | 2.85 V |
| high | `00` | 2.923 V | 2.088 A | 6.103 W | 5.390–7.015 W | 3.30 V |

nominal means a 1.40 Ω resistor after the loop. the [limits](limits.csv) distinguish regulator voltage from terminal voltage. the narrowest gap across different loads and opposed tolerances is 0.193 W. above 35 mΩ loop resistance this result no longer applies. a 100 mΩ counterexample makes the upper bands overlap.

### circuit and budget

`U1 TPS62827ADMQR` supplies the current. `L1`, `C1` and `C2/C3` filter the supply and output. `C4` spans the entire upper feedback leg. the adjustable version requires it. the manufacturer's equation gives 4.706 nF for the 2.55 kΩ lower leg. [2]

`U2 SN74LVC2G66DCTR` contains two normally open switches. `A` bypasses `R2`, `B` bypasses `R3`. each closed switch removes nearly 1.78 kΩ. `R1` stays in circuit. `Vout ≈ 0.600 × (1 + Rupper/R4)`. the [model](study.py) includes switch resistance in parallel with each bypassed resistor. `C5` bypasses the switch supply. the catalog calls the package MSOP-8. use the manufacturer's DCT drawing, not the catalog label, for any later land pattern. [3]

`RN1` is one package of four isolated resistors. two bias enable low and the others bias A and B. `00` selects high. **it does not turn the stage off**. the separate enable does that. [5]

13 placements: two chips, one inductor, five capacitors, four discrete resistors and one resistor array. [ten catalog lines](pricing.csv) total $2.3003 per board at five boards **consumed**, not an order total. search, detail and page observations are in [catalog.jsonl](evidence/catalog.jsonl) with the original timestamps. the sum excludes minimum quantities, attrition, assembly, boards, fees, cell, harness, socket and the missing control stages. the source, control signals and dummy load in the simulation are not board parts.

### what the sweep established

[270 operating points](power.csv) cover three resistors, three settings and 30 loaded supply values in 50 mV steps from 2.75 to 4.20 V. those endpoints come from the reference pouch drawing, not a selected battery or an estimate of state of charge. [4]

- 231 requests fit the model. the **test driver** kept enable low for the other 39. these are not 39 converter failures or evidence of a hardware lockout. `if_forced_V` gives the nominal result if the driver ignores the minimum voltage. forcing high at 2.75 V across the nominal load yields only 2.626 V in the circuit simulation.
- the first resistor set needed 3.454 V for high. changing the divider brought that to 3.259 V, leaving 41 mV at 3.30 V. the calculation reserves 90 mΩ for the converter and upstream path, 250 µA for the divider and another 30 mV for loss. these are design allowances, not part guarantees.
- [810 source cases](source.csv) ask whether the requested power could be sustained after voltage sag. use the high-voltage solution of `Vloaded = Vopen − Rsource × Pout/(0.90 × Vloaded)`. 90% efficiency and 0/100/200 mΩ are sensitivity inputs only. the first open-circuit points supporting all combinations are 3.30/3.55/3.75 V respectively. this is why an idle voltage alone cannot authorize high. rejected rows describe the attempted demand, not current actually delivered.

### scope of verification

[ngspice](simulate.py) solves the resistor network, switched branches, loop loss and an averaged converter with a limited drive voltage. the independent calculation uses the closed-form divider. they agree within 16 µV on the 270 steady states and [18 opposed corner cases](corners.csv). that is numerical agreement, **not** a claim of 16 µV hardware accuracy. the three enable pulses check off → selected output → off in the surrogate. its artificial control loop does not predict startup timing, switching ripple or stability. the source current estimates come from the separate Python power balance, not from that surrogate's ideal voltage source.

the model uses a 594–606 mV reference, ±0.1% resistors and 0–30 Ω closed switches. it also includes ±2.05 µA at feedback and 0–35 mΩ loop resistance. the switches' leakage and resistance test conditions differ from this application. recheck these assumptions with real drive levels. the capacitor screen requires at least 3 µF effective input and 10 µF effective output. maintain the tighter 13 µF output floor for the chosen nominal 20 µF combination. the bias graph gives typical behavior only. [2] [3] [6]

at 2.2 MHz assumed switching and 70% of nominal inductance, the ripple calculation gives 3.05 A peak including the load. adding 30% gives 3.96 A against the inductor's published 5.1 A saturation and 4.9 A temperature entries. frequency, effective inductance and current at temperature still need checking. [2] [7]

one independent arithmetic check of `power.cir` (`d036d94d1c22ce7e8d9931928f09d029a4b3efea635ffded8b1b04e22fa3037f`) reproduced the three nominal powers, both band gaps and the high-level margin. it did not review hardware or establish whether the assumptions hold.

## handoff to phase 3

replace the three simulated inputs with the eventual draw and level controls. select while disabled, then drive `EN` only for an available level. `10` is an unused alias of middle, not a fourth setting. the test driver supplies pack-referenced control highs. check the actual driver's logic levels across battery voltage. `choose()` is a rule for the caller, not sensing hardware. the next design question is how to make the draw signal control enable while preserving the setting and accounting for loaded voltage. the parts list excludes the sensor, controller, charger and game electronics.

parked for the combined review after phase 4: unintended activation, interruption, thermal limits, battery and charging protection. no layout, purchasing or physical tests. leave the cell and heater disconnected.

run `bash verify.sh` here with Python 3.10+ and `libngspice.so.0` (tested with ngspice 47). the script checks hashes and regenerates the seven reports in memory without a network connection.

## sources

[1] https://www.ilevavape.com/product/full-ceramic-510-cartridge/ · ileva · FCC01 1 ml specifications

[2] https://www.ti.com/lit/ds/symlink/tps62827a.pdf · texas instruments · SLVSEF9I

[3] https://www.ti.com/lit/ds/symlink/sn74lvc2g66.pdf · texas instruments · SCES325N

[4] https://www.lipoly-battery.com/wp-content/uploads/2024/05/LPHD7430085-2000mAh-5A-with-Molex-43645-0300.pdf · lipol · LPHD7430085 drawing

[5] https://datasheet.octopart.com/TC164-FR-0710KL-Yageo-datasheet-182189746.pdf · yageo · YC/TC v9

[6] https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/503/CL21A106KAYNNNE_Char.pdf · samsung · CL21A106KAYNNNE typical characteristics

[7] https://www1.futureelectronics.com/doc/TDK/TFM201610ALC-R47MTAA.pdf · tdk · TFM201610ALC series, 20180730
