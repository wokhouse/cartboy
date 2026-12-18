# stage 1j · assembly review · 18 dec 2026 pt

**review only. do not order or connect a cell or heater.** the board still lacks the pack connection, charge-enable switches, draw sensor and load stages. the bare board and the isolated bench assembly both remain on hold.

[editable board](review/cart.kicad_pcb) · [assembly view](review/assembly.png) · [bench parts](review/bench-population.csv) · [probe map](review/probes.csv) · [manufacturing checks](process.md) · [timing](electrical.md)

![stage 1j · assembly view with empty power positions](review/preview.png)

## what changed

- `U2` and `U4` now use the pad centers and spans from the exact package examples. the [check](pattern.py) covers 118 pads on eight packages. 30 dimensions or positions differed on [1i](review/baseline.txt).
- the [stencil](review/film/cart-f_paste.gtp) uses four different center patterns instead of a common 57.76% coverage. each of the 671 openings maps to one fitted land. [measurements](review/process.json)
- the three alignment marks moved inward. the [legend](review/film/cart-F_Silkscreen.gto) clears all drills and nominal bodies. the ink identifies `CE_N`, the three pack pins and the staggered service labels. `TP9` bypasses the fuse. never power it.
- the [comparison](review/delta.txt) shows the same components, connections, routes, drill geometry and outline. the routing calculation uses the larger 1i rectangles as obstacles. [boundary.py](boundary.py) checks containment before routing. the [router](route.py) checks endpoint positions.

## release holds

1. resolve the 0.20 mm pads on `U2` and `U3` against the factory's 0.25 mm minimum. check `U2` to `C5` clearance, the stencil, via covering, shell joints and panel tooling. [evidence](process.md)
2. check startup, reset and timer cancellation on an isolated fixture. both timers can miss the same gap. the [fault model](review/missed.csv) still allows repeat commands. a command does not measure the output current.
3. resolve the [common charger failures](review/charge-blind.csv). check the harness, pack limits, temperature window, supply budget, suspend and reverse paths. add a maintained short-circuit stop and a physical cable interlock. `TP24` cannot detect a plug by itself. check the 0.22 mm necks on `BAT` and `BUCK_IN`.
4. check socket retention, return, contact force and pressure transfer without power. check the YTL reel, test pin, bore, stencil and reflow process before any order. the [omission list](review/omit.csv) is mandatory. no physical qualification, factory submission or purchase took place.

## verification

| check | result |
|---|---|
| [numbered terminals](review/terminals.csv) | 738 terminals, 139 nets, 575 of 575 connections, 600 vias |
| [assembly](review/readback.json) | 154 front placements, 42 catalog codes, 8 omissions. no inventory refresh |
| [copper after drilling](review/copper.json) | 604 plated features. the checks detected an open at `U2.16` and a bridge between `CC1` and `CC2` |
| [KiCad](review/all.json) | no violations or opens after refill and reopen. five ignored check classes. no matching schematic or electrical-rule approval |
| [two builds](review/rebuild.txt) | all nine plot layers and both drill sets matched. 7,911 native records matched. 308 lookup warnings matched apart from order and ids |
| [fault checks](review/audit.txt) | 6,528 charge cases and 1,589 veto cases. 252 veto cases kept one command high |
| [arm continuity](review/arm-opens.txt) | no shared break in 10 barrel and 64 strip removals. 32 runs lacked a sample |
| [injected defects](review/test-process.txt) | old pad geometry, wrong charger stencil and ink under a mask opening all failed |

[offline lint](lint.txt) reports zero errors and 308 supplier warnings. the [build](review/rebuild.log) used no live parts lookup. native warnings include missing schematic and courtyard data. the drill reader warned about `G90` after the header. check how the factory reads the drills. the `1i` headings in the logic comparisons identify the unchanged circuit. use the [1j bench list](review/bench-population.csv), not the historical `core-bom.csv`.

## reproduce in scratch

use the offline dependencies in [the build script](verify.sh). the second build uses the checked routes. extra files before compilation can change the native metadata. run the post-build comparison with the original 1i directory available. the review archive omits the factory upload lists.

```sh
set -e
sha256sum --quiet --strict -c SHA256SUMS
base=$(realpath ../stage-1-i)
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
for name in a b; do
  mkdir "$work/$name"
  while IFS= read -r f; do cp --parents -- "$f" "$work/$name/"; done <rebuild-inputs.txt
done
cp routes.json unrouted.json "$work/b/"
(cd "$work/a" && bash verify.sh --reroute)
(cd "$work/b" && bash verify.sh)
(cd "$work/a" && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B compare.py ../b)
cp arm-copper.py audit.py baseline.py bounds.py c5.py delta.py missed.py post.sh spacing.py test_process.py "$work/a/"
(cd "$work/a" && bash post.sh "$base")
```
