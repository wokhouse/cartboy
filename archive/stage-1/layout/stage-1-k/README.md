# stage 1k · assembly review · 18 dec 2026 pt

**review only. do not order or connect a cell or heater.** the board still lacks the pack connection, charge-enable switches, draw sensor and load stages. the bare board and the isolated bench assembly both remain on hold.

[editable board](review/cart.kicad_pcb) · [assembly view](review/assembly.png) · [bench parts](review/bench-population.csv) · [probe map](review/probes.csv) · [manufacturing checks](process.md) · [timing](electrical.md)

![stage 1k · assembly view with empty power positions](review/preview.png)

## what changed

![before and after, from copper and drill artwork](review/clearance.png)

- the [closest gap](review/c5.txt) between the USB protector `U2` and its capacitor `C5` grew from 0.894 to 1.322 mm. only `C5` moved. three traces changed. two new ground vias connect the return to both planes and the rear copper. [comparison with 1j](review/delta.txt)
- the [assembly spacing check](review/spacing.txt) now covers 10,153 pairs across 143 fitted sites. no nominal gap fell below the comparison limits. eleven sites lack a matching package category. the smallest margin is 0.014 mm. [limits and assumptions](process.md)
- the [extra checks on the first 1k export](review/expanded-before.json) found 33 warnings. the [new export](review/final-full.json) has none. all 193 footprints have clearance outlines. the 32 new outlines cover bare copper contacts. they do not specify probe access, a fuse body or a socket mount.
- `J1` has 12 surface contacts, four plated shell slots and two locator holes. the editor now treats the mixed footprint as through-hole. the connector stays on the front placement list. the [export comparison](review/metadata.txt) shows that these editor changes did not affect the artwork, drill geometry or placement list.

## release holds

1. resolve the 0.20 mm pads on `U2` and `U3` against the factory's 0.25 mm minimum. check placement tolerances, the stencil, via covering, shell joints and panel tooling. [evidence](process.md)
2. check startup, reset and timer cancellation on an isolated fixture. both timers can miss the same gap. the [fault model](review/missed.csv) still allows repeat commands. a command does not measure the output current.
3. resolve the [common charger failures](review/charge-blind.csv). check the harness, pack limits, temperature window, supply budget, suspend and reverse paths. add a maintained short-circuit stop and a physical cable interlock. `TP24` cannot detect a plug by itself. check the 0.22 mm necks on `BAT` and `BUCK_IN`.
4. check socket retention, return, contact force and pressure transfer without power. check the YTL reel, test pin, bore, stencil and reflow process before any order. the [omission list](review/omit.csv) is mandatory. no physical qualification, factory submission or purchase took place.

## verification

| check | result |
|---|---|
| [numbered terminals](review/terminals.csv) | 738 terminals, 139 nets, 575 of 575 connections, 602 vias |
| [assembly](review/readback.json) | 154 front placements, 42 catalog codes, 8 omissions. no inventory refresh |
| [copper after drilling](review/copper.json) | 606 plated features. the defect tests detected an injected open at `U2.16` and a bridge between `CC1` and `CC2` |
| [KiCad](review/all.json) | no violations or opens after refill and reopen. no ignored check classes. no matching schematic or electrical-rule approval |
| [two builds](review/rebuild.txt) | all nine plot layers and both drill sets matched. 7,913 native records matched. 308 lookup warnings matched apart from order and ids |
| [fault checks](review/audit.txt) | 6,528 charge cases and 1,589 veto cases. 252 veto cases kept one command high |
| [arm continuity](review/arm-opens.txt) | no shared break in 10 barrel and 64 strip removals. 32 runs lacked a sample |
| [injected defects](review/test-process.txt) | old pad geometry, wrong charger stencil and ink under a mask opening all failed |

[offline lint](lint.txt) reports zero errors and 308 supplier warnings. the [build](review/rebuild.log) used no live parts lookup. native warnings include missing schematic and courtyard data. the editor and the native build use different footprint data. the drill reader warned about `G90` after the header. check how the factory reads the drills. the `1i` headings in the logic comparisons identify the unchanged circuit. use the [1k bench list](review/bench-population.csv), not the historical `core-bom.csv`.

[first build](review/rebuild.log) · [second build](review/repeat.log) · [post-build log](review/post.log) · [error-only pass](review/errors-only.json) · [all rule classes](review/final-full.json)

the [comparison](compare.py) checks decoded geometry, not raw file hashes across builds. generated identifiers and timestamps can differ. the initial warning report and metadata comparison describe the development export, not a third release target.

## reproduce in scratch

use the offline dependencies in [the build script](verify.sh). the second build uses the checked routes. extra files before compilation can change the native metadata. run the post-build comparison with the original 1j directory available. the review archive omits the factory upload lists.

```sh
set -e
sha256sum --quiet --strict -c SHA256SUMS
base=$(realpath ../stage-1-j)
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
for name in a b; do
  mkdir "$work/$name"
  while IFS= read -r f; do cp --parents -- "$f" "$work/$name/"; done <rebuild-inputs.txt
done
cp routes.json unrouted.json "$work/b/"
(cd "$work/a" && bash verify.sh --reroute)
(cd "$work/b" && bash verify.sh)
(cd "$work/a" && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B compare.py ../b)
cp arm-copper.py audit.py bounds.py c5.py contract.txt delta.py detail.py missed.py post.sh spacing.py test_process.py "$work/a/"
(cd "$work/a" && bash post.sh "$base")
```