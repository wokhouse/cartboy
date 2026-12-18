# 1d · shutdown fault review

**result: the four prior stuck-output failures no longer leave the two load commands high. charging is a separate unresolved issue.** a single high command is not proof of zero energy. all tests below use digital levels. they do not exercise a charger or a switch.

## pins and authority

[board](board.json) · [terminal map](review/terminals.csv) · [pin checks](pincheck.py) · [data sheet index with hashes](sources.json)

| stage | channel a | channel b | condition for high |
|---|---|---|---|
| input checks | `U20.3`, `U20.6` | `U23.3`, `U23.6` | reset released and plug absent; hot and cold inputs both good |
| run | `U20.8`, `U20.11` | `U23.8`, `U23.11` | both checks pass, then `ARM` high |
| permission | `U19.8` | `U24.8` | `RUN_A` and `RUN_B` high |
| release ready clear | `U13.3`, `U13.6` | `U14.3`, `U14.6` | both timer lines high and this channel has permission |
| release draw clear | `U13.8` | `U14.8` | local run and local ready high |
| final command | `U13.11` → `U8.1` | `U14.11` → `U6.1` | local conditioned draw and captured draw edge high |

`STOP_A` and `STOP_B` are active-high **enable** requests despite their names. `U8` and `U6` are absent. `U10` and `U11` each sample idle on the rising edge of `REARM`. each then captures a new local draw edge. a healthy path needs arm and stable inputs before rearm. release of a fault alone must not rearm it. [SN74HCS08](https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf) pp. 3, 9, [SN74HCS74](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf) pp. 3, 10. the two timer signals are pulses, not persistent stops. [TPS3422](https://www.ti.com/lit/ds/symlink/tps3422.pdf) pp. 3, 5, 11.

`U19.3` still serves charging. it does not supply the load-temperature decisions. `U20.3` now supplies only the first input path. the second path can withdraw both permissions. both packages still receive the same physical signals. this arrangement does not duplicate a thermistor, a plug switch, a common pressure input, power or ground.

## tests

[regression.py](regression.py) pins the exact [1c counterexample](control/board-1c.json) and 1d board. it checks both the old pins and the new temperature and access gates. [comparison](review/before-after.csv): arm and rearm, idle, draw, apply the stop during draw, recover while held, release, draw again without rearm, release, rearm at idle, idle, fresh draw. `U`, `R`, `H`, `C` mean plug present, reset asserted, hot and cold. `11` in column `commands AB` means both commands high. the previous fault rows retain `11` at the stop. the new rows show `00` until a new rearm and draw. the other rows verify normal shutdown. [timed-event samples](review/logic.csv) include loss of one timer pulse, raw false edges and removal of arm. `!` represents an elapsed interval on a continuously active timer input, not a measured deadline.

[veto.py](veto.py) separately evaluates the wired AND gates and latch inputs. it forces **one** demand input low at a time: cable, reset, hot, cold, arm, `OK` or `OK_B`. it assumes a functioning detector and initially grants cable absence. this is not the bench default. a valid pre-stop `11` is mandatory. the eight samples are idle, rearm, idle, draw, demand during draw, recovery while held, release and a new draw without rearm. the last four samples determine the outcome. it tests one persistent high output or one package whose four outputs take a fixed pattern for the demand sample only. the screen does not simulate an internal short or an input bridge.

| [screen](review/veto.csv) | neither command | one command at least once | both together |
|---|---:|---:|---:|
| healthy controls | 7 | 0 | 0 |
| one gate high throughout | 112 | 56 | 0 |
| one package forced for one sample | 424 | 248 | 0 |
| total | 543 | 304 | 0 |

in 148 cases one command was already high at the stop. in 156 more both went low but one later came back. for example, `U19.8` stuck high can preserve a ready bit across plug detection. a later edge can assert A alone. these counts are test coverage, not failure probabilities. there is no propagation, supply transient, asynchronous race, analog input, stored-energy or latch timing model. a common false input can still start both paths. no output-current detector or retained load fault follows from this check. see [TPS62827A](https://www.ti.com/lit/ds/symlink/tps62827a.pdf) p. 10 and [TPS25947](https://www.ti.com/lit/ds/symlink/tps25947.pdf) pp. 34, 38.

**charge hold:** [charge-control.csv](review/charge-control.csv) covers the 16 normal combinations of `HOT_OK`, `COLD_OK`, `RESET_N`, `CHG_REQ` and the same inputs with `U19.3` stuck high. in that fault, a high request with reset released allows `ALLOW_CHG` high for all three bad thermal combinations. no `Q2` is fitted. this is a permission failure, not evidence that current flowed. do not credit the charger’s own thermistor until the actual pack limits and failure cases pass. [BQ25185](https://www.ti.com/lit/ds/symlink/bq25185.pdf) pp. 4, 15–16.

## revision boundary

- 1c control: `c97db1e603be8399e276f70d33a7ac897a0b868e29c559528dcfa9b2eb62003f`.
- the pre-route copy sent for independent review was `7857395354ca60ae99a0f0c847f5332a6fc1af8011b1b69c611d009d71eb5413`. to resolve trace crossings, the routed design exchanged inputs 9 and 10 of the same AND gate on `U13`, `U14`, `U20` and `U23`. the two copies produced identical [history](review/logic.csv) and [fault](review/veto.csv) rows. this is not independent approval of the final artwork.
- final 1d `board.json`: `8776d96f15755134b103802ca3233c387ae2e2ba36cd5b2b2ce07176c77936b8`. the manifest covers this revision. [release holds](README.md).
