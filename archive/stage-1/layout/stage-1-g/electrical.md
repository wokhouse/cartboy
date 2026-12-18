# stage 1g · electrical review · 18 dec 2026 pt

**an idle rearm no longer clears the release memories.** the change closes a repeat-start path under settled electrical inputs. a low `ARM` signal does not prove actual current interruption, human intent or a minimum off time. both hardware outputs here are test points on an isolated board.

## change and intended behavior

[1f control](control/board-1f.json) · [1g pin data](board.json) · [terminal table](review/terminals.csv) · [test points](review/probes.csv)

`U27.1` and `U28.1` were connected to `READY_A` and `READY_B`. both now connect to `ARM` (`U1.16`, `TP18`, `R30.1`, `U20.13`, `U23.13`). [reach.py](reach.py) asserts that these two pin assignments and their corresponding land nets explain the entire change in `board.json`. the physical routing changed elsewhere too. the component list, positions, and omission set are unchanged.

- `U12.6` and `U21.6` supply independent idle edges from shared `RAW`. a rising edge on `U27.3` or `U28.3` while armed clocks a high into the respective memory. inverted output 6 then drops. `U29` and `U30` clear the draw records at `U10.1` and `U11.1`. only low `ARM` clears the new stored state under valid power. see [SN74HCS74](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf), SCLS782D, pp. 3 and 10, table 8-1, and [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf), SCLS778D, pp. 3 and 9. [source digests](sources.json)
- a normal new request requires an idle disarm, healthy arm, fresh rising `REARM` at idle and a new draw. a continuously high `REARM` does not work. after timeout, thermal inhibition, cable entry or reset, mere recovery is not authorization. **a release with arm high consumes the window even if the draw was refused.** restoring arm before release can thus require another cycle. this affects controller recovery behavior; no operating firmware is included.
- output bits are `STOP_A` then `STOP_B`; high means a command to operate. `TP11` and `TP12` expose these commands. `U1.20/.21` see combined draw and timer indications through `R49/R48`, not the commands. `10` or `01` is a fault, not proof that power was removed.

## tests and what they exclude

[examples](review/disarm.csv) use `A` for arm, `K` for rearm, `D` for draw, `U/H/C/R/F` for cable, hot, cold, reset or timer veto, and `!` for timeout. `-` is idle with arm and rearm low. each token is a settled sample, not a time interval.

1. in `- A AK A AD A ADK A AK A AD`, 1f accepted the final draw. 1g asserted `11` only on the first draw. restoring each former terminal separately returned a one-sided command. restoring both returned `11`. [negative controls](review/disarm-faults.csv)
2. [disarm.py](disarm.py) tried all six-sample sequences of draw and rearm with arm held after release. repeat commands dropped from 344 of 4,096 sequences to zero. the separate 1,024-history sweep in [release.py](release.py) still passed. three intentional cycles produced three requests. [run log](review/rebuild.log)
3. [reach.py](reach.py) independently builds the gate and storage equations by package pin. from a valid disarmed idle state it explores every reachable state with every combination of nine external binary inputs, including both timer outputs. it checks both commands separately. [state graph](review/reach.csv): 1g had 26 reachable states and 13,312 transitions. none started another command without an intervening disarm. 1f had three violating transitions. those are graph edges, not failure probabilities. the graph idealizes clock capture and settled clears. it does not model boot without valid reset, analog behavior, or propagation delay.
4. the independent desk review of the same `board.json` confirmed the invariant, the early-release lockout and the missed-clock cases. with only one release clock lost, `10` or `01` can recur. missing both allows `11`. [clock tests](review/release-faults.csv)
5. [pulse.py](pulse.py) injected a low at each possible subset of the four arm receivers after a release. **if both clear pins see the low but neither run input sees it, the next draw can produce `11` without a rearm.** [receiver table](review/pulse.csv). this is a logical counterexample conditional on pulse capture, not a measured glitch. all four receivers seeing low produced `00` without rearm and `11` with a fresh idle rearm and new draw.

## a routing failure that passed design rules

the discarded layout used the same pin data. opening the plated connection at (61.7, 57.1) mm or (68.0, 52.5) mm isolated `R30` and both memory clears from the controller and both run inputs. the pull-down could then hold both memories reset while both run inputs stayed high. [rejected route results](control/rejected-opens.csv) · [summary](control/rejected-opens.txt). discarded route digest: `8c9229e7d9ae222c5b5fc8b06253fcd64ad0dd9c1cfafe7ef28bf0a02ac2934d`. the rejected films are not part of this handoff.

[route.py](route.py) now pairs `U27.1` with `U20.13` and [route.c](route.c) separates the two paths. [arm-copper.py](arm-copper.py) reconstructs metal from the four final copper films after drilling. for each simulated removal, it asks whether both run inputs can remain high while both memory clears are low. it allows floating islands either value, but assumes one static value across an intact island. it checks the proposed high-drive case, not every consequence of an open.

| geometry | loss of one plated connection | one sampled strip cut |
|---|---:|---:|
| discarded | 2 of 8 allowed that split | 8 of 41 |
| selected | 0 of 10 | 0 of 51 |

[final cuts](review/arm-opens.csv) · [cut and corridor results](review/arm-opens.txt). samples are not the same locations on different routings. 33 of 84 final planar runs had no eligible sample clear of pads and drills. the checker also confirms continuity of `U20.13 → U27.1` using only copper at y ≤ 49.5 mm, and `U23.13 → U28.1` using only y ≥ 50.5 mm. y increases down from the board top. these separate routes do not eliminate the common electrical signal, a short, ground shift, fractured package, multi-site damage or unequal pulse capture.

## electrical holds

- [bias sensitivity](review/arm-bias.txt) · [calculation](arm-bias.py). `R30` remains 100 kΩ. two more inputs raise the typical logic input capacitance estimate from 10 to 20 pF before routing, controller and fixture. using 1 µA per input and 2 µA from a high-impedance `PA5` gives 0.606 V across 101 kΩ. the logic limits are specified at 6 V with the input at a rail, not as a guaranteed bound at 3.3 V. see both logic sheets p. 5 and [CH32X035](https://file.wch.cn/download/file?id=443) v2.3, pdf pp. 13 and 26, QSOP28 and table 3-13. do not enable internal pull-ups on these safety outputs. verify startup, high-impedance bias and transition timing on both receivers before any live use.
- `R9` is also 100 kΩ. two 5 µA input contributions give 1.0 V nominal as a sensitivity check. [SN74LVC2G14](https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf) SCES200P p. 5 specifies leakage at ground or 5.5 V. the calculation excludes the sensor. neither default-low state is qualified.
- the flip-flop timing table (p. 6) gives 11 ns minimum low clear duration at the listed 2, 4.5 and 6 V points, with a 50 pF test load. this is **not** a minimum safe disarm duration for the assembled system. bench work must resolve receiver skew, clear recovery, brief release gaps, brownout and reset loading. the independent review did not evaluate the final copper or certify current interruption.
