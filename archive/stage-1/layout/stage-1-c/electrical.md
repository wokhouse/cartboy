# 1c electrical changes · review only

**the two enables are logic signals. their conjunction is not a measurement of current.** `STOP_A` high would request the breaker on; `STOP_B` high would request the converter on. despite the net names, high means enable. neither device is fitted. no bench, battery or production approval.

## before and after

the independent 1b reviewer checked `board.json` with digest `dae0d9e8ffd84dcd8f649f181bc7c4651497f9cee32b804070cfedaa050115d2`. the 1c input is `c97db1e603be8399e276f70d33a7ac897a0b868e29c559528dcfa9b2eb62003f`. [baseline.py](baseline.py) runs one physical-pin model on each. [pincheck.py](pincheck.py) rejects the original design. see [both traces](review/before-after.csv) and the [1c tests](review/logic.csv).

1. 1b used one draw clock from `U12.4`. old `U9.3` observed the earlier stage `U12.6`. force only `U12.4` high after a valid rearm at idle. the timer input never goes low. both requests stay high in 1b (`001111`).
2. in 1c, `U12.4` clocks `U10.3` and gates `U13.12`. `U21.4` separately clocks `U11.3` and gates `U14.12`. a false high from `U12.4` leaves A high (`001111`), B low (`000000`) and both together low (`000000`). the mirror fault leaves B high instead. **one-sided assertion remains possible without a running timer.** do not equate a logic conjunction with a safe output stage. the off-state behavior of each power device and energy stored between them still matter.
3. timer `U9` watches `IDLE` from `U12.6`, and `U22` watches `IDLE_B` from `U21.6`. each `TPS3422EGDRYR` has pins 5 and 6 grounded. pin 1 is an active-low, open-drain pulse on `OK` or `OK_B`. the time limits in `SBVS211B` p. 5 are 6–9 s for the low interval and 320–480 ms for the pulse. pp. 3 and 11 distinguish the pulse from a maintained stop. these are chip limits under data-sheet conditions, not measured system times.
4. `U13.1` takes `OK` directly. `U14.1` takes `OK_B` directly. `U20.8` supplies `ACCESS AND OK_B` to `U13.2`. `U20.11` supplies `ACCESS AND OK` to `U14.2`. a low on either timer should clear both ready and edge memories. replay a missed pulse on each timer separately. the other timer still clears both at the elapsed sample, and the held request does not restart. sample `!` requires a low timer input in the current and prior samples and represents a full interval between them. the model does not simulate real time, glitches, capture or setup and hold.
5. `U20.6` reports the two veto nodes together through `R48` to `U1.21`. `R49` feeds the A draw signal to `U1.20`. both are 4.7 kΩ. the controller must observe both as inputs. the resistors limit contention; they do not isolate power domains. neither signal proves that the output is active. `TP13` observes only `OK`; `TP27` observes `OK_B`.

### remaining fault cases

- `RAW`, `V33`, ground and controller requests remain shared. a stuck or noisy sensor, contamination, a short driving `RAW`, or two genuine-looking false edges can still affect both paths. the two-edge replay yields `00101`. no timeout distinguishes false intent from a real draw. the input is a model assumption, not confirmation of YTL polarity.
- withdrawing `ARM` clears the edge but not the ready memory. after release and an arm return, a fresh draw can pass without another `REARM` pulse (`001001`). do not credit withdrawal as a full reset. check internal controller resets, update and debug states separately. a missing physical cable detector is an open design item, not a test fixture setting.
- `U19` and `U20` remain shared packages. loss of an upstream veto or the shared `ACCESS` function can defeat both sides. a pulse cannot substitute for a retained load fault. neither `BUCK_PG` nor `BRK_PG` performs hardware interruption. before a powered revision, compare short-at-start and running-short currents with both final switches, missing commands, single drive and shared faults. require independent physical interruption and no uncontrolled restart, not merely deassertion of a logic output.
- model tokens: `A` arm, `K` rearm clock, `D` raw request, `F` common monitor veto, `H` hot, `C` cold, `U` plug present, `R` external reset, `Q` charge request, `X` forced node listed in the case name. unless `U` appears, the model grants a plug-free indication for fault analysis. **this is not the as-fitted default.** `R44` pulls the unconnected detector input low. both enables stay low in the default-denied replay.

## bias and unused terminals

| terminals | disposition |
|---|---|
| `U1.22/.23` | 1 kΩ to ground at `R19/R45` for the bench variant. at 3.3 V, assuming 1% resistance tolerance and the ordinary input limits of 65 µA pull-up plus 2 µA leakage, the calculated drop is 67.67 mV vs 0.7 V low limit. no output drive, rail sequencing or alternate function included. these pulls cannot serve the future open-drain status outputs. |
| `U17.1`, `U1.8`, `C3`, `R40` | `SBVS050N` p. 12 requires an external pull-up of at least 10 kΩ. 10 kΩ ±1% can reach 9.9 kΩ. 18.7 kΩ ±1% gives 18.513–18.887 kΩ. this checks only `R40`. WCH fig. 3-3 shows 0.1 µF and internal bias. the new external-only nominal time constant is 1.87 ms. the supervisor timing table uses 100 kΩ and 50 pF. do not transfer its timing to this node. measure loaded reset assertion, release and brownout, including the controller’s pin option and internal pull. |
| `U17.4` | open selects the fixed reset delay, `SBVS050N` pp. 4, 7. |
| `U2.14/.15` | unused protected system-side SBU signals. separate open lands. not the two mandatory ground ties. |
| `U1.25–27` | unused `PB10`, `PB11`, `PB12`. check firmware states and bonded aliases, especially `PB1/PB5` at pin 20 and `PC10/PC11` with usb. |
| `U10.6/.8`, `U11.6/.8` | unused complementary outputs, not inputs. |
| `U8.10` | open timer option, `SLVSFC9C` p. 6. unpopulated. not evidence of short protection. |
| `J2.4/.5`, `U5.1` | unpopulated mounting features and disputed `TM` contact respectively. do not authorize either footprint from this net check. |

## evidence

[the drawing registry](sources.json) binds the exact files by SHA-256. page numbers refer to pdf pages. `U21` uses `U12` data, `U22` uses `U9`, `U11` uses `U10` and `U14/U19/U20` use `U13`. [the terminal list](review/terminals.csv) includes held positions for connectivity, not placement.

- [WCH CH32X035 V2.3](https://file.wch.cn/download/file?id=443), pp. 13, 19, 26, 28: `G8R6` pin view, shared leads, input limits and reset circuit.
- [TPD6S300](https://www.ti.com/lit/ds/symlink/tpd6s300.pdf) pp. 3–4; [TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf) pp. 4, 6–7, 12; [BQ25185](https://www.ti.com/lit/ds/symlink/bq25185.pdf) pp. 4, 15–16: pin requirements and the 130 kΩ input-current setting.
- [SN74LVC2G14](https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf) `SCES200P` p. 3: figure 4-1 and the name, number and type columns agree on pin 2 ground and pin 3 second input. the prose descriptions are swapped and the caption says five pins under a six-pin drawing. use the six-pad `DCK` mapping for this study; confirm the exact package with another manufacturer reference before release.
- [TPS3422](https://www.ti.com/lit/ds/symlink/tps3422.pdf) pp. 3, 5, 11; [SN74HCS74](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf) pp. 3, 10; [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) pp. 3, 9: clock, direct clear and gate functions.
- [TPS62827A](https://www.ti.com/lit/ds/symlink/tps62827a.pdf) p. 10; [TPS25947](https://www.ti.com/lit/ds/symlink/tps25947.pdf) pp. 4–6, 34, 38: converter retry and breaker response. retained short interruption remains open.
