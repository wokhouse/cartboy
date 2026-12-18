# stage 1s · regulator decision · 18 dec 2026

**credit zero savings.** `TPSM82864AA0SRDJR` is the leading conditional alternative, not a drop-in. it saves 2–3 positions but still needs the selector. no screened digital replacement preserves startup, independent shutdown, status and factory assembly together. research only; no approved settings or hardware tests.

## present loop

`TPS62827ADMQR` / `C3189972` (4,237) plus `SN74LVC2G66DCTR` / `C2651913` (6,026). both extended SMT. for n closed branches, V = 0.600 × (1 + 30/10 + n × 30/45.3), resistances in kΩ. initial 1.3–1.5 Ω load only. corners include ±1% resistors and 0.594–0.606 V reference, not leakage, switch resistance, heating or transients. [1](https://www.ti.com/lit/ds/symlink/tps62827a.pdf) §§6.3–6.5, 7.3, 8.2; [2](https://www.ti.com/lit/ds/symlink/sn74lvc2g66.pdf) §§5–6.

| SELECT1,2 | nominal V | reference + resistor only V | nominal load A, 1.5→1.3 Ω | calculated feed-forward nF | nominal V required at U6, 1.3 Ω, illustrative |
|---|---:|---:|---:|---:|---:|
| 00 | 2.400 | 2.341–2.461 | 1.600–1.846 | 1.200 | 2.500 (input floor) |
| 01 or 10 | 2.797 | 2.726–2.870 | 1.865–2.152 | 1.465 | 2.907 |
| 11 | 3.195 | 3.112–3.280 | 2.130–2.457 | 1.730 | 3.320 |

`C17` matches only low by the maker’s 12 µs / effective lower resistance rule; verify stability at all codes. input column uses the 2.5 V floor and 26 mΩ typical high-side plus 25 mΩ maximum inductor resistance [39](https://xonstorage.z8.web.core.windows.net/pdf/tdk_tfm201610alcr47mtaa_apr22_xonlink.pdf) p.1 (mirror). adding 45 mΩ for `U8` puts high at 3.431 V loaded BAT, **131 mV short at 3.30 V** before wiring. illustrative, not a hot guarantee. full duty loses regulation. refuse and indicate unavailable levels, never step down.

- `00` selects low, not off. a stuck second switch turns middle into high (+30.4% resistive power). feedback power-good can still pass. `U15` watches BAT falling at 3.260 V and OUT rising at 3.548 V nominal, not the requested level or loaded buck input [3](https://www.ti.com/lit/ds/symlink/tps3701.pdf) §6.5. `R13` open or feedback grounded can demand maximum drive. preserve external defaults and independent source interruption; a shorted power switch can defeat enable.
- `STOP_A` powers `U8`; `STOP_B` enables `U6`. A/B `01` leaves enable high during input collapse; `10` leaves input powered; `00` does not prove discharge. `U8` rise to 3.3 V ≈1.98 ms excluding overhead; `U6` enable to 95% typically 1.25 ms, not guaranteed sequential. after 32 limited cycles it pauses ~100 µs and retries; thermal recovery also restarts. discharge needs input. `U8` nominal 3.334 A input trip is not output protection by level; power or enable cycling can clear its latch [32](https://www.ti.com/lit/ds/symlink/tps25947.pdf) §§7.3.5, 7.3.9. bench `R19/R45` pull open-drain status **down**; reserve replacement biases. existing receiver test still allows eight prohibited restarts. retain draw-only permission, idle-only selection, USB veto and independent stops; no game authority or firmware safety credit.

## mutually exclusive counts

161 bench fits + 8 omitted = 169 positions, 49 over stretch before additions. lane: `U6 L2 C14 C15 C16 U7 C20 C17 R13–R19` = 15 (13 fitted; `U6 L2` omitted). count `C20` once; exclude `RN2 C30 C31`, breaker and safety support. see stage 1s `review/{bench-population,omit,terminals}.csv`, `core-bom.csv` G6/G7 and [checks](results.txt).

| option | lane / delta | physical accounting and decision |
|---|---:|---|
| retain `TPS62827ADMQR` | 14 / −1 | `C15` → one 22 µF [20](https://jlcpcb.com/partdetail/C1517827), omit `C16` only after bias, tolerance and stability proof. lowest disruption, same failure modes. [1](https://www.ti.com/lit/ds/symlink/tps62827a.pdf) |
| `TPSM82823ASILR` | 13 / −2 | 3 A module at `U6`; no `L2`, one 22 µF instead of `C15/C16`. retain `C14 C17 U7 C20 R13–R19`. same 0.6 V feedback, same wrong-high hazards. [14](https://www.ti.com/lit/ds/symlink/tpsm82823.pdf)[17](https://jlcpcb.com/partdetail/C5219332) |
| `TPSM82864AA0SRDJR` | 12–13 / −3 to −2 | 4 A module at `U6`; no `L2` or `C17` in fig. 8-1; replace `C14` by 22 µF [20](https://jlcpcb.com/partdetail/C1517827), `C15/C16` by one 47 µF [21](https://jlcpcb.com/partdetail/C7282452) or two 22 µF [20](https://jlcpcb.com/partdetail/C1517827). keep `U7 C20 R13–R19`. **166–167 positions** on the 169-position model. [13](https://www.ti.com/lit/ds/symlink/tpsm82864a.pdf)[16](https://jlcpcb.com/partdetail/C5219321) |
| `TMUX1511PWR` instead of `U7` | same / 0 | replace one switch, keep one 100 nF `C20` and external defaults. worthwhile for powered-off isolation, not a verified count saving. [33](https://www.ti.com/lit/ds/symlink/tmux1511.pdf)[34](https://jlcpcb.com/partdetail/C2866750) |
| one extra `4D03WGF1003T5E` | incremental −1 | package `R17/R18` only, two spare elements. **not** spare `RN2` channels. 4 A/one-output-cap option becomes 11 / −4, or 165 positions, conditional on correlated open/bridge review. keep PG and independent stop pulls separate. not additive with any removal of these defaults elsewhere. [35](https://jlcpcb.com/partdetail/C173315)[38](https://www.uni-royal.cn/en/images/userfile/file/1780022352ca80ea886141ad5e.pdf) |

4 A: strap adjustable, not three fixed settings. soft start ~1 ms after decoding; retries after 256 limit hits. high needs ~3.281 V at module using 35 mΩ at 3.3 V/25 °C. require effective ≥10/22 µF input/output after derating. **VIN must fall slower than 10 mV/µs below undervoltage lockout** [13](https://www.ti.com/lit/ds/symlink/tpsm82864a.pdf) §§6.3, 7.3–7.4, 8.2–8.3. 2 A from 22 µF gives 90.9 mV/µs if sustained, not a measured crossing. verify collapse with enable stuck high and residual output; do not delay shutdown. grounded FB.17 forces unregulated full duty [31](https://www.ti.com/lit/fs/sffs361/sffs361.pdf) tables 2-2–2-5.

3 A: ~3.428 V input at high using 95 mΩ proxy; 1.25 ms typical startup, retries after 32 limit events. retain feed-forward; effective ≥3/5 µF input/output [14](https://www.ti.com/lit/ds/symlink/tpsm82823.pdf) §§7.5–9.2. neither module boosts.

## why digital counts do not qualify

remove `U7 C20 C17 R13–R18` and add two bus pulls in each example. no guaranteed preload with both stops low. no independent check against wrong writes.

- [5](https://www.ti.com/lit/ds/symlink/tps62868.pdf) §§8–9 `TPS6286920CRQYR` / `TPS6286820CRQYR`: 9 (−6), IC, inductor, four caps, pulls and PG bias. both start at 1.2 V first, reset settings on disable and retry by default. 4 A version out of stock. `TPS628682ARQYR` has two register choices, not three presets.
- [15](https://www.ti.com/lit/ds/symlink/tpsm82866c.pdf) §§7–9 `TPSM82866CB3PRCFR` / `TPSM82866CA3PRCFR`: 6 (−9), module, two caps, strap resistor and pulls, no physical PG. B3 software-disabled first, A3 strap startup; both listed wave despite QFN.
- [4](https://www.ti.com/lit/ds/symlink/tps63820.pdf) §§7–9 `TPS638201YBGR` / `TPS63820YBGR`: 8 (−7), buck-boost, inductor, four caps and pulls, no physical PG. 201 defaults disabled but wave/manual conflicts with ball package. SMT 20 starts enabled at 3.3 V; automatic retry. boost also requires fresh pack and breaker qualification.

[factory snapshot](catalog.csv): exact codes, packages, search/detail stocks, PT timestamps and public links; economic and standard, JLCPCB source. [table](catalog.md) uses minimum observed stock. not reserved. offline `proof.py` validated 25 rows (22 SMT); `check.py` reproduced [results and hashes](results.txt). [detailed notes and source index](draft.md).
