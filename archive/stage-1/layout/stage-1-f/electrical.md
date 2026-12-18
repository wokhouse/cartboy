# one activation per grant · 1f · review only

**a clean release now ends that grant. it does not authenticate the first draw.** the two command outputs never prove a load was disconnected. this test population omits the battery connector, both charge switches, sensor and load stages. see [omissions](review/omit.csv).

## what changed

[terminal map](review/terminals.csv) · [source](netlist.py) · [pin checks](pincheck.py) · [drawing hashes](sources.json)

| function | path a | path b |
|---|---|---|
| conditioned idle, draw | `U12.6`, `U12.4` | `U21.6`, `U21.4` |
| ready memory, captured draw | `U10.9`, `U10.5` | `U11.9`, `U11.5` |
| release clock, inverted fresh output | `U27.3`, `U27.6` | `U28.3`, `U28.6` |
| asynchronous draw clear, active low | `U29.11 → U10.1` | `U30.11 → U11.1` |
| command, **high requests operation** | `U13.11 → U8.1` | `U14.11 → U6.1` |

`U1.16` is `ARM`, `U1.15` is `REARM`. the design still uses one draw sensor. each [inverter](https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf) makes a separate pair of clock signals from `RAW`. the [dual flip-flops](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf) sample on a rising clock edge. a healthy idle rearm sets `READY`. it releases the local clear on the new memory. the first subsequent idle edge stores a one, dropping the inverted `FRESH` output. this clears the captured draw and holds it clear even if `RAW` rises again. the idle level alone also drops the command. a static high `REARM` cannot replenish the grant.

the [added logic gates](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) preserve a direct run veto and add the new release veto. the first trial replaced a direct check instead of adding one. [retention.py](retention.py) now rejects any newly high channel at any of the four post-stop samples relative to [1e](control/veto-1e.csv). the accepted revision had none across those 987 inherited cases. the two [timers](https://www.ti.com/lit/ds/symlink/tps3422.pdf) still see the idle signals, not the final output commands.

## test evidence and counterexamples

`A` = arm high, `K` = rearm high, `D` = raw draw, `U` = cable veto, `!` = simulated timeout, `-` = idle and disarmed. a sample includes all the high inputs shown together. `11` means both command pins are high, not that current flowed. all results below assume each sample settles. no time is assigned to one sample.

- [original failure](review/release.csv): `A AK A AD A AD A AD` gave `00 00 00 11 00 11 00 11` on 1e. 1f gave `00 00 00 11 00 00 00 00`. a full disarm, idle rearm and new draw still produced a new `11`. three deliberate authorizations produced three commands. an always-off circuit would fail this control.
- [bounded sweep](release.py): all 256 eight-sample draw patterns, each with four rearm settings (the preceding level and one constant level through the eight samples), repeated commands in 756 of 1,024 histories on 1e and zero on 1f. those are enumerated inputs, not estimated failure rates. [run log](review/rebuild.log)
- [rearm boundary](review/grant-boundary.csv): a rearm pulse at idle alone after a normal release does not work. the ordinary sequence must drop `ARM`, return to healthy idle, then pulse `REARM` before the next draw. **the board does not enforce an arm cycle.** a rearm edge during a draw can clear `READY`, then another edge at idle can grant again without dropping `ARM`. cable inhibition followed by idle rearm can also renew permission. [4,096 additional suffixes](review/grant-boundary.txt) varied draw and rearm independently for six samples after a completed draw, with arm held and no other faults. 344 restarted after electrical renewal, none without it. this cannot tell whether a controller or a person intended a new activation.
- [clock-loss tests](review/release-faults.csv): missing only the release clock at `U27` allowed `10` on a repeated pulse. losing only `U28` allowed `01`. missing both allowed `11`. tying both receivers to the same failed release channel also restored `11` in a deliberately mutated copy. this is why the two stores and separate connections matter.
- [stop injections](review/veto.csv): 1,267 histories including seven healthy controls. no paired command after a tested stop, but 252 cases retained one high output. these tests force logic outputs, not arbitrary shorts inside a component. [charging controls](review/charge-faults.csv) remained identical to 1e. [shared charge failures](review/charge-blind.csv) still apply. neither `U18` nor `U26` measures pouch temperature.

## independent review

the pin review used board digest `9c2bcfed0a25008bc4f94fff22ba7a0dabe59ada1ac20f4007fdd82ae57fd00f`. it confirmed the one-use behavior and the busy-then-idle counterexample. `U1.20` reads `BOTH_DRAW` through `R49` and `U1.21` reads `BOTH_OK` through `R48`. these are upstream signals from `U24.6` and `U24.3`. during an otherwise healthy draw, both can be high with any of `00`, `01`, `10`, or `11` at the command pins. the firmware cannot distinguish those states from those two inputs. the release path includes the added memory, two gates and asynchronous clear. neither an idle-only rearm policy nor a guaranteed physical stop is demonstrated.

## before any powered release

on a disconnected test fixture, check the first false edge, repeated disturbances, short gaps that never clock both stores, rearm near a transition, startup with a held draw, loss of supply, reset recovery and timer propagation. observe both command pins separately. neither clock rate nor recovery margin was established. `C3` remains on `RESET_N`; its loaded timing is unqualified. logic replay does not model delay, metastability, contact bounce, current or stored energy. keep the independent interruption, physical cable sensing, battery and factory holds in the [release notes](README.md).
