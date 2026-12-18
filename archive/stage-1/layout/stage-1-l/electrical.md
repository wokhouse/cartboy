# stage 1l trial · disarm timing from 1i

**bench review only.** after a completed draw, the modeled board now needs both timing channels to finish together before the next grant. a short pulse at one set of receivers cannot combine with a later short pulse at the other set under perfect cancellation. the actual time limits and the ability to detect a gap remain unverified.

## what changed on the board

[1h control](control/board-1h.json) · [1i control](control/board-1i.json) · [1l numbered nets](board.json) · [terminal list](review/terminals.csv) · [source identities](timing-sources.json)

`STOP_A` and `STOP_B` are active-high commands. `11` requests both stages, `10` or `01` leaves one commanded, and `00` commands neither. none of these states measures current. the fixture omits both power stages, the sensor, the charge-enable switches and the pack connection.

1. `U20.13` and `U23.13` retain the direct arm input. timing does not delay a stop. `U32.1` and `U33.1` are the two new arm observers. the first inverter in each package drives `NOT_ARM_A/B` from pin 6.
2. `U36` and `U37` require the local idle indication and released reset at pins 1 and 2. pin 3 drives `QUIET_A/B`. pins 4 and 5 combine quiet and inverted arm. pin 6 drives `WAIT_A/B` to the active-low manual reset inputs `U34.3` and `U35.3`. a recognized low cancels a timer. both supplies and sense pins use `V33`. both timing pins 4 stay open.
3. `R57/R58` pull the open-drain timer outputs up to `V33`. each of `U36` and `U37` observes **both** outputs at pins 9 and 10. pin 8 rises when both are high. the second inverter in each `U32/U33` drives `KEEP_A/B` low to clear the primary spent memories at `U27.1/U28.1`. the second release guards at `U27.13/U28.13` still clear from real readiness.
4. each local completion also clocks one half of `U38`. quiet loss clears that half, so a draw consumes its stored permission. `U36.11/U37.11` supply idle plus stored permission to `U10.12/U11.12`. the existing readiness registers sample these inputs on a rising `REARM`. a held `REARM` is not a new grant. permission to arm is not a request for energy.

[boundary.py](boundary.py) checks the four changes to existing pins, unchanged positions, exact added lands and omissions. `U38` is one physical package. the timer lines, arm origin, supply and pressure source remain shared causes. a reset before the first grant is an assumption, not a finding about power-up.

## repeatable comparison

[interval.py](interval.py) checks the failed control first. [timed.py](timed.py) derives the inverters, gates, storage elements and timer connections from physical part and pin numbers. [windows.py](windows.py) drives the event sequences. one mask bit means that receiver observed a low. mask order is `U20.13`, `U23.13`, then the two renewal inputs: `U27.1/U28.1` in 1h and `U32.1/U33.1` in 1i. `K` indicates rearm. `A` indicates arm high, `D` draw and `R` reset asserted.

| after a completed draw | result |
|---|---|
| `0011` for 6 ms, 1 ms interruption, `1100` for 6 ms, new idle rearm and draw | `11` on 1h, `00` on 1i |
| [all 256 mask pairs](review/separated.csv), same timing | neither command returned on 1i. of the 225 pairs without a full low sample, 1h returned both after rearm in 104 cases |
| [108 timing cases](review/delay.csv) | independent 12, 20 and 28 ms settings. both commands returned after the slower timer completed and a fresh idle rearm. neither returned with no rearm or held rearm |
| [48 cancellation cases](review/cancel.csv) | a recognized high gap on at least one observer prevented renewal between two individually short lows |
| [startup](review/rebuild.log) | 3,072 cases from 1,024 initial flip-flop patterns with valid reset, three low durations and initially unexpired timers |
| [event graph](review/graph.csv) | 48 states, 30,848 edges, three start edges, no start without a completion since reset or the preceding start |

[graph.py](graph.py) tries all nine binary inputs and permits eligible timers to finish separately or together. it checks logical ordering, **not elapsed time**. it assumes the same arm level at all receivers, immediate cancellation and no intermediate gate hazards. the time sweep processes completion before a transition at exact equality. equality has no physical margin. 40 ms is a positive test stimulus, not an approved delay.

## failures still possible

- **both timers miss cancellation.** [missed.py](missed.py) applies two individually short low periods separated by an interruption. [21 of 27 cases](review/missed.csv) restarted after a new rearm when both timers ignored the gap. zero did so when either timer recognized the gap. the ignored input models a continuing timer rather than a measured internal circuit. these are chosen cases, not probabilities.
- **false prolonged low.** if only the two timer observers see a 40 ms low, a later low at both run inputs can still complete the sequence. this detects time at the observer inputs, not physical disconnection. an already earned credit can also survive a brief arm-only interruption before any draw. [exception traces](review/limits.csv)
- **missed release.** losing both release clocks per side still permits reuse without another rearm. [clock masks](review/clocks.csv). the timers do not establish a valid pressure edge. they cannot reject a first false activation after a valid grant.
- **single command retained.** the [312 fixed timing-package tests](review/timing-faults.csv) include 12 final `10` and 12 final `01` outcomes. [1,589 stop tests](review/veto.csv) include 252 one-sided outcomes. [persistent package patterns](review/held.csv) and [combined missed-clear tests](review/compound.csv) also retain individual commands. `U36.8` or `U37.8` high from power-up can prevent one credit from clocking. the new gate high faults in the active-stop sweep therefore also start after a valid draw. do not count an unavailable branch as successful interruption.
- [48 inherited histories](review/histories.csv) matched the old command samples. [stops.py](stops.py) checks both bits against 1,309 inherited stop tests and 1,092 combined cases. a marked old timeout injects the timer output on an eligible channel. it does not model the timeout duration. [audit](review/audit.txt)

## timing and interface limits

[TI TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf), SBVS050N, pp. 3–4, 6–7 and 11–12. `TPS3808G33DBVR` uses the DBV pinout. table 6.6 gives **12/20/28 ms min/typ/max** at open `CT` with 100 kΩ and 50 pF on the reset output. the manual reset pulse width of 0.001 µs and assertion delay of 150 ns are in the **typical** column. neither is a guaranteed maximum gap that the circuit ignores, nor a guaranteed minimum gap that it detects. the table does not bound every interruption during an unfinished delay.

[conditional calculations](review/sensitivity.txt) · [equations](sensitivity.py)

- the pull-up range is 99–101 kΩ at initial tolerance. the board and probe capacitance are unknown. the highest screened rising supply threshold is 3.194 V, leaving about 0.106 V at nominal 3.3 V before ripple or rail tolerance. this is not a supply-margin pass.
- `R59/R60` are 18.7 kΩ pull-downs on the manual reset inputs. at nominal rail, the high-state load can approach 178 µA before internal pull assistance. the [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf), SCLS778D p. 5, specifies the rail-relative high level at 20 µA. the heavier tests use other supply voltages. this comparison does not establish a guaranteed high at 3.3 V. check low and high margins and open-driver behavior separately.
- [SN74LVC2G14](https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf), SCES200P p. 5. the two new arm inputs raise the illustrative leakage sum to 14 µA, or 0.1414 V at 10.1 kΩ. rail test points, internal pulls, contamination and probe loading limit this estimate. [controller](https://file.wch.cn/download/file?id=443) pp. 26–27.
- [SN74HCS74](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf), SCLS782D pp. 3, 6 and 10. check clear duration, recovery, clock timing and a slow or bouncing completion edge at the actual loads. the 2, 4.5 and 6 V timing rows are not a system timing guarantee at 3.3 V.

## first physical check, not yet performed

keep every [omission](review/omit.csv) in place. no battery or heater. [probe positions](review/probes.csv) are in millimetres from top left. `TP29` at (56, 23.4) and `TP30` at (45, 62.4) expose `DONE_A/B`. compare `TP18` arm with each manual reset at the package, not just the controller. record reset, idle, `TP17` rearm and both command probes `TP11/TP12`. measure the loading of the probes. record the actual output rise times and rail droop.

the decisive test is a gap just before the slower timer completes. measure whether it cancels the old completion and prevents **each** output on the next request. repeat around both timer boundaries, supply corners and reset. reject a premature command, ambiguous capture, or a failure to accept a valid clean sequence. an external trace must demonstrate that the previous energy path is off before any physical restart claim.