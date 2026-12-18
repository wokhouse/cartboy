# stage 1l · wider copper trial · 18 dec 2026 pt

**bench review only. do not order, fit a cell or connect a heater.** the assembly lacks the pack connector, fuse, charger switches, draw sensor and load stages. the 1k board remains the control. this alternative changes no part, placement or safety function.

[editable board](review/cart.kicad_pcb) · [tscircuit](cart.board.tsx) · [assembly](review/assembly.png) · [parts](review/bench-population.csv) · [probe map](review/probes.csv) · [process review](process.md) · [timing](electrical.md)

![component side](review/preview.png)

## what changed

- the [30 narrow pads](review/pad-trial.png) at `U2` and `U3` now meet the general factory width and gap limits exactly. the new copper differs from the package examples. keep both options on hold. the [draft inquiry](review/inquiry-unsent.md) has not gone to the factory.
- the [initial overlay](review/escapes.txt) showed that the existing traces would miss the board clearance. the [new paths](review/terminal-routes.csv) center the local exits without moving a via. the [comparison](review/delta.txt) checks the actual change window, compiled paths and drill sets. the [capacitor check](review/c5.txt) still gives 1.322 mm to `U2`.
- [all 671 stencil openings](review/process.json) retain their geometry. the review stencil does not specify the production stencil. check print alignment and solder volume with the factory.

## release holds

1. the [process review](process.md) separates factory clearance from component qualification. resolve the width, mask, joint, via and stencil questions before fabrication. check rails, tooling and reflow for the selected service.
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
| [injected defects](review/test-process.txt) | the two old pad patterns, wrong charger stencil and ink under a mask opening all failed |

[offline lint](lint.txt) reports zero errors and 308 supplier warnings. the [build](review/rebuild.log) used no live parts lookup. native warnings include missing schematic and courtyard data. the editor and the native build use different footprint data. the drill reader warned about `G90` after the header. check how the factory reads the drills. the `1i` headings in the logic comparisons identify the unchanged circuit. use the [1l bench list](review/bench-population.csv), not the historical `core-bom.csv`.

[first build](review/rebuild.log) · [second build](review/repeat.log) · [post-build log](review/post.log) · [error-only pass](review/errors-only.json) · [all rule classes](review/final-full.json)

the [rebuild check](compare.py) compares decoded geometry and normalized native records. generated identifiers and timestamps can differ. [preflight](preflight.py) also checks the 1k and 1l measurements. no physical test, factory upload, approval or order took place.

## reproduce in scratch

start inside this review directory with the verified 1k directory beside it. use the [pinned inputs](rebuild-inputs.txt) only. extra files can change compiler metadata. the script generates machine lists in scratch. this archive omits them.

```sh
set -e
sha256sum --quiet --strict -c SHA256SUMS
base=$(realpath ../stage-1-k)
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
for name in a b; do
  mkdir "$work/$name"
  while IFS= read -r f; do cp --parents -- "$f" "$work/$name/"; done <rebuild-inputs.txt
done
cp routes.json unrouted.json "$work/b/"
(cd "$work/a" && bash verify.sh --reroute)
(cd "$work/b" && bash verify.sh)
(cd "$work/a" && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B compare.py ../b >review/rebuild.txt)
(cd "$work/a/review" && kicad-cli pcb drc --all-track-errors --severity-error --exit-code-violations --format json -o errors-only.json cart.kicad_pcb && kicad-cli pcb drc --all-track-errors --severity-all --exit-code-violations --format json -o final-full.json cart.kicad_pcb)
cp arm-copper.py audit.py bounds.py c5.py contract.txt delta.py detail.py escapes.py metrology.py missed.py post.sh preflight.py spacing.py test_process.py "$work/a/"
(cd "$work/a" && bash post.sh "$base")
```
