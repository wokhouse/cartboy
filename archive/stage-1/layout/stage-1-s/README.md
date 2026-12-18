# 1s · narrow gaps remain on the front copper

**bench review only. do not order. keep the battery and heater disconnected.** the [bench list](review/bench-population.csv) omits [eight parts](review/omit.csv), including the draw sensor and output stages. no physical tests took place.

[editable board](review/cart.kicad_pcb) · [assembly preview](review/assembly.png) · [source](cart.board.tsx) · [openings by track and position](review/channels.csv) · [probe list](review/probes.csv)

## the supply tracks now meet at `U12.5`

![1r has a slit between the supply tracks. 1s joins them.](review/junction.png)

[the two routes](route.py) share copper instead of leaving a 0.03355 mm gap. `C24.1` now connects directly to `U12.5`. [all five sections](review/delta.txt) show continuous copper between the tracks. [three tests](review/junction.txt) remove metal from the junction. the test rejects each damaged copy.

| path | 1r length, mm | 1s length, mm |
|---|---:|---:|
| `U12.5` to `C24.1` | 2.180 | 1.634 |
| `U12.5` to `C21.1` | 10.202 | 10.056 |
| incoming supply, route 284 | 16.609 | 16.609 |
| ground return, route 342 | 8.740 | 8.740 |

[these lengths](review/channels.txt) follow the compiled tracks in the board plane. they exclude the depth of holes. the [plot comparison](review/delta.txt) confines the changes to the supply junction and the front revision mark. the other seven artwork layers and both drill sets match 1r. no parts moved.

[the local check](review/local-gap.txt) gives 0.192 mm from the supply to other copper, as on 1r. the mask and paste openings did not change. the new exit changes the exposed copper just outside the `C24.1` pad. neither pad lost copper inside its rectangle.

[the damage test](review/supply-breaks.txt) compares all 114 supply pads with `U4` on the four drilled layers. each test starts with intact copper. a short cut west of the junction disconnects 55 pads on the rejected tee and none on 1r or 1s. a taller cut east of the junction still isolates `U12.5` on both boards. these tests check continuity, not voltage or fault current.

## what still prevents release

- [the restart test](review/receiver-gate.txt) still asserts both commands in eight of 1,134 cases that should block a restart. the model does not measure heater current.
- [all 777 ground tests](review/ground-cuts.csv) match 1r. [110 cases](review/ground-holds.txt) disconnect a ground pad on a fitted part. the [joint test](review/contacts.csv) also distinguishes an isolated device pin from its grounded board pad.
- [the outer-layer scan](review/channels.txt) found 71 track pairs on 14 nets below the [0.25 mm same-net spacing rule](https://jlcpcb.com/capabilities/pcb-capabilities). 1r had 72. all 71 remaining observations match 1r. none are new.
- [the process check](review/process.json) still flags 30 pads on `U2` and `U3` below 0.25 mm. check the pad, stencil and via process with the factory before release. resolve the `G90` drill warning. the pack, socket and pressure path also need tests.

[the scan](channels.py) measures openings between separated tracks on the same electrical net. it checks the copper artwork before drilling. it samples the closest points and common spans of parallel tracks. several pairs can describe the same opening. the scan does not count every notch, pad gap or hole. the [coordinates](review/channels.csv) use mm from the upper left, with y increasing downwards.

## what the two builds establish

[the builds](review/replay.txt) match on decoded artwork and drills. one rebuilds the routes from 1r. the other uses the saved 1s routes. [the reopened board](review/all.json) has no violations, unconnected items or ignored classes. the default checks do not clear the spacing or electrical faults above.

[the copper check](review/copper.json) covers 781 terminals, 150 connected nets and 23 isolated pads. [the route check](review/connectivity.json) covers 612 traces. [the offline check](lint.txt) reports 322 supplier warnings. it does not check stock. no separate schematic comparison or independent engineering sign-off took place.

## repeat in scratch

`post.sh` requires six specific release denials. a successful run reproduces those blockers. do not use temporary placement files for ordering.

```sh
set -e
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-1s-check.XXXXXXXX")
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