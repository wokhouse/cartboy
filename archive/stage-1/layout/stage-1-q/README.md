# 1q · a break in the ground trace can leave an input without a default voltage

**bench review only. do not order. keep the battery and heater disconnected.** no physical tests took place.

[board](review/cart.kicad_pcb) · [assembly preview](review/assembly.png) · [source](cart.board.tsx) · [bench parts](review/bench-population.csv) · [omissions](review/omit.csv) · [probes](review/probes.csv)

## the input keeps its resistor after a signal break

`R61` and `R30` set the two inputs low when the controller does not drive them. both use `0603WAF1002T5E`, a 10 kΩ resistor (`C25804`). [the placement check](local.py) permits only these two moves and rotations. the parts, pin connections and omissions stay the same. each input pad now has two exits to its resistor.

![receiver connections on the drilled artwork](review/arm-map.png)

| signal | controller | input | pull | probe |
|---|---|---|---|---|
| `ARM_A` | `U1.16 PA5` | `U20.13` | `R61` | `TP31` |
| `ARM_B` | `U1.27 PB12` | `U23.13` | `R30` | `TP18` |
| `REARM` | `U1.15 PA4` | `U10.11 U11.11` | `R31` | `TP17` |

use the lower `CH32X035G8R6` drawing on [wch v2.3](https://file.wch.cn/download/file?id=443), pdf page 13, printed page 11. the upper drawing shows `G8U6`. [source hashes](sources.json) · [numbered terminals](review/terminals.csv) · [gate references](timing-sources.json). the pin selection does not prove boot states, firmware behavior or independence from controller faults.

`TP11` and `TP12` carry `STOP_A` and `STOP_B`, in that order. high requests operation. `11` requests both stages. `00` requests neither. these are commands, not current readings. `U1.20` and `U1.21` still report draw and health, not the commands.

[the replay](review/replay-1p.csv) uses the same layer, location and angle for each previous cut. it counts a missing trace or via on that signal as a miss. a via connects layers through a plated hole. the via test removes that connection but keeps the copper on each layer.

| simulated signal breaks | sites | hits | inputs without their resistor |
|---|---:|---:|---:|
| 1p activation signals, original | 62 | 62 | 35 |
| 1q at the same locations | 62 | 49 | 0 |
| 1q, new sample | 70 | 70 | 0 |

on 1p, 11 cuts left the input without the controller or the resistor. the other 24 left the controller connected but took away the resistor. all 11 former failures hit metal or plating on 1q. each input kept its resistor. the replay and the new sample overlap. do not add them.

at (48.6, 49.5) mm, loss of plating separates `U20.13` and `R61` from `U1.16` and `TP31`. the probe can still read high while the resistor holds the input low. check the input and the probe separately. see the [old partitions](control/cuts-1p.csv), [new partitions](review/arm-opens.csv) and [resistor test](review/bias.txt).

[the new sample](review/arm-opens.txt) covers 59 track cuts and all 11 vias on the two activation signals. the test skips 37 route segments that lack a clean cut site. shared segments can occur in more than one route. the test counts each cut location once per signal and layer. it does not cover broken solder joints, pad damage or simultaneous breaks.

## what prevents release

1. [two separate ground cuts](review/return-gate.txt) each isolate the ground pad of one resistor. the input can lose its default low when the controller releases it. the test does not demonstrate an unwanted start. provide a second ground path at each pad. check individual paths and shared connections. test the input with the controller output inactive.
2. [the controller test](review/phase-gate.txt) checks the next draw after a completed draw. one open output contact gave `00` in all 288 cases. when both outputs went low together, 10 of 144 cases gave `11` after recovery and a fresh grant. both signals share one controller. the [phase tests](review/phases.csv) also show that an unused permission can survive a brief interruption. all 36 cases allowed a later full disarm and recovery.
3. [the feedback test](review/receiver-gate.txt) still gives `11` in eight of 1,134 negative cases. these include a false run signal with a partial input. [the cut histories](review/crosscheck.txt) all end at `00` for the 724 track and via cases under the low-input assumption. the [separate output contact test](review/open-duration.csv) still shows a restart with the other channel low. the model does not prove real timing or interruption of current.
4. [the bench list](review/omit.csv) excludes `J2 F1 Q2 Q3 U5 U6 U8 L2`. charging, independent thermal shutdown, short interruption and stored energy still need tests. the pressure path, sensor assembly, socket fit and pack remain open. [charge faults](review/charge-blind.csv) include the shared input and a short at the enable pin.

## what the builds prove

- [the board check](review/all.json) reports no violations, unconnected items, exclusions or ignored checks. [the copper test](review/copper.json) covers 781 terminals, 150 nets and 23 isolated pads. no separate schematic comparison or independent sign-off took place.
- [the builds](review/replay.txt) agree on all decoded artwork and drills. one reconstructs the route changes from 1p. the other uses saved 1q routes. [the drill check](barrels.py) checks 676 route references against 671 physical vias. five same-signal branches share vias. it rejects missing or extra references, a different net or an incorrect bore.
- [the bench list](review/bench-population.csv) has 161 placements and 42 catalog codes. [the offline check](lint.txt) reports 322 supplier warnings. it does not check stock. [the process checks](review/process.json) flag 30 narrow lands on `U2/U3`. resolve mask, stencil, via treatment and the drill reader warning about `G90` before release. [the spacing check](review/spacing.txt) covers selected package pairs.

## repeat in scratch

`post.sh` requires the signal test to pass and four other checks to deny release. a successful run reproduces those blockers. do not use the temporary placement files for ordering.

```sh
set -e
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-1q-check.XXXXXXXX")
for name in a b; do
  mkdir "$work/$name"
  while IFS= read -r f; do cp --parents -- "$f" "$work/$name/"; done <rebuild-inputs.txt
done
cp routes.json unrouted.json "$work/b/"
(cd "$work/a" && bash verify.sh --reroute)
(cd "$work/b" && bash verify.sh)
(cd "$work/a" && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B compare.py ../b)
for name in source-joints.csv renewal.csv bench-population.csv; do
  cmp "$work/a/review/$name" "$work/b/review/$name"
done
while IFS= read -r f; do cp --parents -- "$f" "$work/a/"; done <post-inputs.txt
(cd "$work/a" && bash post.sh)
```