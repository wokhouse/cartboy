# phase 6: host reference for controls and status

run these commands here with python 3.10 or later. the two screens use only the standard library. `test_fixture.py` additionally needs the local `minimum-04` tree and libngspice.

```sh
python3 -B -m unittest -v
python3 -B screen.py
python3 -B screen.py --virtual
```

- `validation` (default) models the standalone board. it has no game processor, peer session or preheat path. the keyboard supplies local actions. `preheat` returns `unsupported`.
- `virtual` simulates a trusted game menu and the controller. the menu sends checked records and reads acknowledgments in memory. it cannot request a draw, set power, or clear a fault.

both profiles use [the same policy](product.py). there is no device, serial or network connection. this is not firmware, an electrical test, or a release decision.

## replay the integrated host study

`python3 -B fixture.py` checks all 24,576 combinations of preset, battery code and start/run eligibility against [the electrical model](../../../bom/stage-2a/minimum-04/DESIGN_SPEC.md). the validation profile alone drives an **in-memory** pin-ordered simulation. the host sees battery, pressure and port inputs, not the secret state of the cutoff. the fixture observer records model voltages and currents separately from the displayed status.

the bridge lets a healthy locked unit accept charging only with a valid advertisement and enable already off. the circuit sample goes from 2.478 V at the inert load to off on attach, then about 441 mA into the simulated cell on the next sample. a simulated severe fault still blocks both requests after reset. this does not test analog timing or welds. the board has no secure, verified persistent service lock or implemented monitoring of these fault inputs. never route the virtual preheat profile into this bridge.

## use the keyboard

enter one action per line. time stops between lines. each action advances one 10 ms sample unless the table says otherwise.

| input | effect |
| --- | --- |
| `unlock`, `lock` | request a lock change. use an empty line after `unlock` to reach idle. |
| `1`, `2`, `3` | request low, middle (medium), high. read `accepted` for the actual choice. |
| `preheat`, `x` | request one virtual cycle, or cancel the current request. |
| empty line, `+`, `++` | advance 1, 25 or 100 samples with the same sensor inputs. |
| `d` | toggle the simulated pressure switch. this is a sensor input, not a menu command. |
| `b`, `c` | cycle battery codes or port inputs (clear, first configuration pin, second pin, bus voltage). |
| `g` | disconnect or reconnect the virtual game. the host monitor stays visible. |
| `fault`, `hard`, `service` | inject a severe trip, independent timeout or local service action for one sample. |
| `r`, `q` | reboot the same unit, or leave the simulator. |

try `unlock`, empty line, `2`, `d`, empty line. the display changes from `select` to `draw`. use `c` to interrupt it. in a fresh virtual session, try `unlock`, empty line, `preheat`, `x`, empty line, `g`, `d`, empty line. the last draw works without the game.

## map the samples to the board study

`Controller.step(Sample(...), local=...)` takes one deliberate local action in validation mode. `frame=` replaces `local=` for the virtual peer. the actions represent distinct presses after recognition, not raw switch levels. the model does not assign gestures to the temporary `SW1` or drive the `D1` indicator.

- in the `parts.csv` snapshot, `gate` samples `U4.2` at `U3.20`. this is a switch, not pressure in pascals. `pack` is the 12-bit `bat_s` code at `U3.9`. `cc1`, `cc2` and `vbus` sample `U3.10`, `U3.11` and `U3.13` (`usb_s`).
- `U3.15/16` select `A/B`. `U3.17` requests enable after pressure. the study reserves `U3.25/26` for `tx/rx`. it requires a pressure edge before enable. virtual preheat cannot map to that sequence. the model cannot observe the `U7` switch state or load current.
- either configuration pin at 186 or above, or bus sense at 620 or above, locks immediately. invalid port samples also lock. require 25 consecutive quiet samples before another unlock. there is no cover or insertion input. a silent cable looks like an empty port.
- `healthy`, `hard_timeout`, `severe` and `service` are scenario inputs, not claims about fitted sensors or paths. unknown permission inputs deny operation. there is no charge-control model here.

these are study counts from `control.py`, not setpoints. each minimum is the first battery code that passes `allowed` for that preset. `selection` reports the `U2` feedback switch states in `A/B` order only for `select` and `draw`.

| preset | `A/B` | start minimum | running minimum |
| --- | --- | ---: | ---: |
| low | `11` | 2215 | 2045 |
| middle | `01` | 2287 | 2045 |
| high | `00` | 2423 | 2108 |

boot locks and selects low. unlock requires a previous clean rest sample and a fresh request at rest. `wait` requires another idle sample without a button or pressure. only idle accepts a preset. refusal keeps the previous setting. a fresh pressure edge enters `select`. the next held sample checks the start minimum again before `draw`. the running minimum applies thereafter. release, cancel or normal expiry returns to `wait`. the limit is 300 draw samples. a hard timeout locks instead.

only the virtual menu can request preheat at idle. the host exercises one fixed window of 100 samples per unlock, with the low battery checks, independent of the accepted draw preset. it has no power value or board mapping. cancel, pressure, expiry or link loss consumes the cycle and returns to `wait`. no extension, repeat or direct transition to draw. lock, invalid inputs, loss of permission and severe faults interrupt both modes.

`Retained(False)` provisions a new simulated unit. reboot and a replacement controller using the same record retain a severe trip. an unknown record (`Retained()`) or unknown severe input requires local service. after the fault clears, observe the service input low at healthy rest. a fresh local rising edge at rest then returns to locked, never unlocked. the `service` key injects that input outside the menu. a held input cannot clear the fault. the record lives in memory, not across separate simulator processes. physical fault retention and clearance remain open.

## simulated uart grammar

[the codec](cartlink.py) accepts one complete `bytes` record per sample. integers use big-endian order. `uN` and `iN` mean unsigned and signed integers of `N` bits. the last two bytes contain `binascii.crc_hqx(body, 0xffff)` over all prior bytes.

```text
17 bytes  "Q1" session:u64 slot:u32 op:u8 check:u16
30 bytes  "S1" session:u64 slot:u32 mode:u8 level:u8 cable:u8 cause:u8 result:u8
          battery:i16 draws:u32 left:u16 observed:u8 check:u16
op        0 status | 1 lock | 2 unlock | 3 low | 4 middle | 5 high | 6 preheat | 7 cancel
```

`connect()` starts a new random nonzero session and returns status at slot zero. the next command must use that session and the next sample number. every sample consumes its slot, even on silence, corruption or refusal. read `reply` for the current slot and match both numbers. a future slot in the current session ends it. slots never wrap. never queue or resend an action.

`status` serves as a heartbeat. 25 consecutive samples without a valid current record end the session. explicit disconnect, replacement or reboot drops the old session. link loss does not unlock or change the accepted preset. without a session `reply` is `None`. the host can still inspect `status`.

`MODES`, `LEVELS`, `CABLE`, `CAUSES` and `RESULTS` define the zero-based status codes. `result` acknowledges the command, not delivery of power. `cause` records the controller's reason. `locked` includes service mode. `battery` is `-1` when unknown. `draws` counts draw starts since boot and saturates. `left` counts additional active samples. only `draw` and `preheat` indicate a request. observed power is always `0` (unknown), even when the request is off.

the check detects transmission errors, not intent or identity. the study assumes a trusted menu, explicit session setup and complete records. it does not test a byte stream, timing on a real link, independent interruption, output agreement, or physical recovery.