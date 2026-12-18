# 1n · partial disarm can still permit a restart

**isolated bench review only. do not order. no battery or heater.**

[board](review/cart.kicad_pcb) · [source](cart.board.tsx) · [assembly view](review/assembly.png) · [bench list](review/bench-population.csv) · [omissions](review/omit.csv) · [probe map](review/probes.csv)

1n blocks the original restart. after a completed draw, a held grant did not start the next draw in this test. a broader test found a different failure that needs a new grant and a false disarm signal. the electrical tests below simulate logic. no physical interruption test took place. the active board has no release approval.

## when the timer inputs disagree with the run inputs

`STOP_A/B` are active-high commands. `11` requests both stages. `10` or `01` requests one. `00` requests neither. read the command pair at `TP11/TP12`. the controller sees draw and health, not both commands. the bench list omits `J2 F1 Q2 Q3 U5 U6 U8 L2`. do not infer current from a command.

1. the model starts with reset, a full disarm and a new idle `REARM` edge. the first draw yields `11`. release returns `00`.
2. the model applies a 40 ms low only at the two timer inputs. `0011` identifies this input pattern. the bit order is `U20.13 U23.13 U32.1 U33.1`. each `1` means the pin sees low.
3. the model restores all four inputs high. it tests the next draw with and without a new idle grant.

| next draw under `0011` | 1k | 1m | 1n |
|---|---|---|---|
| both `QUAL` outputs high by fault, no new grant | `11` | `00` | `00` |
| healthy gates, new grant | `00` | `11` | `00` |
| both `QUAL` outputs high by fault, new grant | `11` | `11` | `00` |

[comparison](review/differences.csv) · [internal states](review/pin-history.csv) · [1k restart cases](control/restart.csv) · [1n replay](review/restart.csv)

with `0011`, both run inputs remain high. 1n keeps `WAIT`, `DONE` and `CREDIT` at `00`. `READY` can stay `11`, but `FRESH` and `GUARD` stay `00` after use. `EDGE` cannot start the next draw. a complete low at all four inputs and a new idle grant restore normal use.

## how the board checks disarm

[pin map](review/terminals.csv) · [changes from 1m](local.py) · [pin tests](pincheck.py) · [component references](timing-sources.json)

- `U31` and `U39` each check one release guard and the other channel’s permission. when both timers finish, `U40` clears both grants.
- `U32` and `U33` invert the arm inputs and run votes. `U31`, `U39` and `U41` check both pairs before the timers can start. `U40` now shares both `KEEP` outputs. a package fault can affect both.
- `U36.2` and `U37.2` require local safety permission. a cable or temperature stop alone cannot stand in for a run input going low. compare the `trial` and `1n` rows in the [veto comparison](review/differences.csv).
- the direct stop path does not wait for the timers. [the logic model](timed.py) assumes a valid supply, settled gates and recognized inputs. it processes completion first at exact equality. this gives no physical timing margin.

[two-interval comparison](review/double.txt) · [13,824 histories per circuit](review/double.csv). 13,076 histories lack a continuous full disarm. 1m returned both commands in 1,034 of them. 1n returned neither in all 13,076. after a full disarm, 1n accepted all 374 fresh grants and refused all 374 attempts without a grant. these tests assume healthy gates and immediate timer cancellation.

## remaining faults

1. one false inverter signal can hide a missing low. after release, let only `U20.13` stay high for the 40 ms interval (`0111`). force `U32.4` high. both timers complete. after recovery, a new idle grant and draw return `11`. with the same input pattern and a healthy inverter the result is `00`. [pin tests](review/partials.csv) distinguish a false run return on pin 4 from a false arm return on pin 6. the two characters in `pins4/6` identify the outputs that the test forces high. `-` leaves a pin alone.
2. the [package sweep](review/extended.txt) also tests fixed output pairs. [48 cases](review/vectors.csv) returned both commands after a partial disarm, a new grant and a draw. all 4,416 cases without a new grant after both first commands returned `00`. these counts describe test inputs, not field rates. [the rejection test](review/failed-gate.txt) must fail. the result needs both a receiver discrepancy and a fault. this does not establish a single physical cause.
3. if both timers miss a cancellation, the model accepts two short intervals in [21 of 27 cases](review/missed.csv) with that fault. the normal logic tests assume perfect cancellation. the actual pulse recognition limits, asynchronous timing, reset and startup still need measurement.
4. the [veto screen](review/veto.csv) leaves one command active in 252 cases. missing both release clocks on each side can also allow another start. see [clock faults](review/clocks.csv). a shared signal fault or a short at the charger enable input can defeat the proposed charging stop. see [charge cases](review/charge-blind.csv).

[10,800 cases](review/consensus.csv) cover clean logic, both `QUAL` outputs high, and high outputs on `U31`, `U39` or `U41`. this narrower screen excludes individual inverter faults. [the state search](review/graph.csv) assumes all four arm inputs agree. the wider tests do not make that assumption. the sweeps overlap. do not sum them.

## which breaks could produce that pattern?

[arm trace checks](review/arm-opens.txt) remove each of 14 plated connections and sample 78 track cuts on the plotted copper. 48 track sections lack an eligible sample. none of these cuts alone permits `0011`. [the combined test](review/joint.txt) keeps the controller high and assumes the pull-down works. 17 cuts permit `0101` at one instant. one example is the plated connection at x 53.4, y 55.0 mm from the top left.

[the duration test](review/open-duration.csv) compares a permanent open with a connection that returns after the interval. all 136 permanent cases keep both commands low. 17 cases return `11` after recovery. each needs restored continuity, both `U32` outputs high by fault and a fresh grant. the model does not estimate how often these conditions occur together.

## layout and assembly

- [two builds](review/replay.txt) compare the full reroute with a replay of the saved routes. the comparison checks nine artwork layers, two drill files and the bench lists. it ignores only the identifiers and order of two supplier warning classes in the native records. the [offline lint](lint.txt) reports 320 warnings. the offline build does not check current stock.
- [copper check](review/copper.json) · [all rule classes](review/all.json) · [reopen check](review/reopen.json) · [drill and stencil checks](review/readback.json). the [build log](review/rebuild.log) includes deliberate faults at `U2.16` and the two connector configuration pins. the layout checks report zero violations and zero unconnected items. the drill reader warns about the position of `G90`. check the factory interpretation before release.
- [the spacing test](review/movement.txt) compares the `U28` to `U41` gap before and after a 0.20 mm move of `U41`. the nominal gap increased from 0.95 to 1.15 mm. the stricter target is 1.016 mm. [package spacing](review/family-spacing.csv) covers 149 of 160 fitted sites. it checks nominal gaps only. [the other 11](review/spacing.txt) need separate checks.
- [process checks](review/process.json) still flag 30 narrow lands at `U2` and `U3`. keep the maker examples separate from the wider 1l trial. check the actual stencil, plugging process and factory acceptance. do not apply the old assembly list to this revision.
- [the post-build tests](review/post.log) check known failures. a successful run means the failures still reproduce. the review archive omits upload lists. the cutout, sensor process, charge path, pack and output stages still need qualification. neither routing nor software establishes a safe output.

## reproduce in scratch

use the offline tools in [the build script](verify.sh). copy only the listed inputs before each build. extra files can change the native records. the last script checks that the unsafe cases still reproduce.

```sh
set -e
sha256sum --quiet --strict -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
for name in a b; do
  mkdir "$work/$name"
  while IFS= read -r f; do cp --parents -- "$f" "$work/$name/"; done <rebuild-inputs.txt
done
cp routes.json unrouted.json "$work/b/"
(cd "$work/a" && bash verify.sh --reroute)
(cd "$work/b" && bash verify.sh)
(cd "$work/a" && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B compare.py ../b)
cp --parents -- arm-copper.py audit.py bounds.py c5.py control/board-1n-trial.json control/family-1n-gap.csv double.py extended.py joint.py missed.py movement.py partial.py post.sh process-sources.json rebuild-inputs.txt spacing.py test_process.py timing-sources.json "$work/a/"
(cd "$work/a" && bash post.sh)
```
