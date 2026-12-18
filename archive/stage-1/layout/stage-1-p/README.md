# 1p · a break can leave an input without a defined voltage

**review only. do not order. keep the battery and heater disconnected.** the bench variant omits the pack connector, charge switches, draw sensor and heater stages. no physical tests took place.

[board](review/cart.kicad_pcb) · [assembly preview](review/assembly.png) · [source](cart.board.tsx) · [bench parts](review/bench-population.csv) · [omissions](review/omit.csv) · [probes](review/probes.csv)

## one open no longer looks like a full disarm after use

1o connected both inputs to `U1.16`. 1p uses two outputs on the same controller. each has its own 10 kΩ resistor to ground. the added resistor `R61` uses the same part as `R30`, `0603WAF1002T5E` (`C25804`). `TP31` is a bare pad. the [change check](local.py) preserves all previous positions and omissions.

![controller outputs on the drilled artwork](review/arm-map.png)

| signal | controller | input | pull | probe |
|---|---|---|---|---|
| `ARM_A` | `U1.16 PA5` | `U20.13` | `R61` | `TP31` |
| `ARM_B` | `U1.27 PB12` | `U23.13` | `R30` | `TP18` |
| `REARM` | `U1.15 PA4` | `U10.11 U11.11` | `R31` | `TP17` |

use the lower `CH32X035G8R6` drawing on [wch v2.3](https://file.wch.cn/download/file?id=443), pdf page 13, printed page 11. the upper drawing shows `G8U6`. [source hashes](sources.json) · [numbered terminals](review/terminals.csv) · [gate references](timing-sources.json). the pin selection does not prove boot states, firmware behavior or independence from controller faults.

`TP11` and `TP12` carry `STOP_A` and `STOP_B`, in that order. high requests operation. `11` requests both stages. `00` requests neither. these are commands, not current readings. `U1.20` and `U1.21` still report draw and health, not the commands.

1. the model completes one draw and releases it. both arm outputs remain high.
2. the test opens one output contact. the model assumes its pull makes the input low. on 1o, that contact feeds both inputs.
3. the test varies the interval, timer delays, contact recovery and the grant signal. it checks both commands on the next draw.

| after use | trials | next draw `11` |
|---|---:|---:|
| 1o, open `U1.16` | 144 | 10 |
| 1p, open `U1.16` | 144 | 0 |
| 1p, open `U1.27` | 144 | 0 |
| 1p, both inputs low together | 144 | 10 |

all ten returns on 1o required recovery, a long enough interval and a fresh idle `REARM` edge. the 1p single opens produced `01` or `10` at the run outputs and `00` at both timer inputs. the last row shows why a shared controller failure still matters. this test does not estimate failure rates.

[matched cases](review/source-joints.csv) · [test summary](review/phase-gate.txt) · [timing model](timed.py). `test` means 1p. compare only `U1.16` across revisions. 1o has no separate a and b inputs. the compound rows on 1o force its shared input low.

## what still fails

1. **a broken trace can disconnect the pull.** [11 of 62 arm cuts](review/phase-gate.txt) leave an input without its driver or pull. nine affect a and two affect b. loss of plating at (48.6, 49.5) mm disconnects `U20.13`. `TP31` still sees `U1.16` and `R61`. the probe can therefore hide the break. the next routing test should give each pull a separate path to its input pad. repeat the cuts and check both voltages. a broken input solder joint needs a separate test.
2. **unused permission survives.** the [phase tests](review/phases.csv) open each contact before, during and after a draw. either open clears readiness. before the first draw, the circuit retains timer credit. a fresh grant can then restore both commands without another full wait. holding the grant high does not do this. during a draw, loss of either contact stops both commands in the model. recovery with the draw held leaves them off. all 36 cases allow a later full disarm, fresh grant and new draw.
3. **the two inputs still share a controller.** simultaneous low outputs can imitate disarm. a low input on one side plus a temporary false low at the opposite run output also passes the timer test. [eight of 1,134 negative cases](review/receiver-gate.txt) return both commands. the [forced feedback cases](review/failed-gate.txt) also include extra faults. these suites overlap. [one-sided commands](review/veto.csv), [timer cancellation](review/missed.csv) and [missed clocks](review/clocks.csv) remain open.
4. **the actual energy paths still need proof.** the bench list excludes `J2 F1 Q2 Q3 U5 U6 U8 L2`. check [charge stop failures](review/charge-blind.csv), thermal limits, short interruption, retry, stored energy, connector fit and the pressure path before release. the model assumes stable power and ideal transitions. it cannot prove timing or physical interruption.

## what the builds prove

- [the event search](review/graph.csv) covers 49,936 transitions with independent arm input levels. no start reused a spent interval under the model. this does not require cancellation of an unused interval.
- [the reopened board](review/all.json) has no violations, unconnected items, ignored classes or exclusions. [drilled copper](review/copper.json) matches the terminal list: 781 numbered pads, 150 connected nets and 23 isolated pads. the [build log](review/rebuild.log) includes deliberate open and short controls. no separate schematic parity test or independent engineering sign-off took place.
- [both builds](review/replay.txt) match on decoded artwork and drills. one regenerates the route changes from frozen 1o copper. the other uses the saved 1p routes. the first paired run timed out. the rerouted build restarted in a clean directory. the saved-route build resumed at the route digest check. the preview image bytes differ. compare geometry, not image hashes.
- [the cut test](review/arm-opens.txt) covers 226 track cuts and 48 plated connections on the arm and run signals. it omits 97 track sections without an eligible sample. [768 histories](review/crosscheck.txt) end at `00` **if** disconnected inputs settle low. that assumption fails as a guarantee for the 11 cases above. [the two earlier cuts](review/split-test.txt) still leave both readers connected. the nominal gap between branches of the same net is 0.08 mm. [the closest front gap between the two arm nets](review/arm-map.txt) is 0.47 mm.
- [the bench list](review/bench-population.csv) contains 161 placements and 42 catalog codes. [the offline check](lint.txt) reports 322 supplier warnings. [inventory](inventory.json) is historical. [the process checks](review/process.json) flag 30 narrow lands on `U2/U3`. check mask, stencil, via plugging, sensor and connector assembly with the factory. resolve the drill reader warning about `G90`. [the spacing screen](review/spacing.txt) covers 150 fitted sites, not every package.

## repeat in scratch

`post.sh` requires four specific release denials. a successful run reproduces the blockers. do not use the temporary placement files for ordering.

```sh
set -e
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-1p-check.XXXXXXXX")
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
