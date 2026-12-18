# 1o · both readers can still miss a fault at the source

**review only. do not order. keep the battery and heater disconnected.** the charge stop and heater cutoff still need physical tests. no physical tests took place.

[editable board](review/cart.kicad_pcb) · [source](cart.board.tsx) · [assembly view](review/assembly.png) · [bench list](review/bench-population.csv) · [omissions](review/omit.csv) · [probe map](review/probes.csv)

## what changes the result

`TP11` and `TP12` carry `STOP_A` and `STOP_B`. despite their names, a high command requests the corresponding stage. `11` requests both. `00` requests neither. these signals do not measure current. the bench list omits `J2 F1 Q2 Q3 U5 U6 U8 L2`.

1. the model starts with a valid reset, full disarm, idle grant and draw. the commands go from `11` to `00` at release.
2. for 40 ms, `U20.13` stays high while `U23.13` sees low. the test forces `U32.4` high. this simulates a disagreement plus a false report, not one proven fault.
3. both inputs return high. the test applies a new idle `REARM` edge and another draw.

| command test | 1n | 1o |
|---|---|---|
| both timer inputs during the interval | `11` | `00` |
| next draw after the new grant | `11` | `00` |
| unexpected starts in 176 negative cases | 8 | 0 |
| recoveries in 16 positive cases | 16 | 16 |

[matched tests](review/renewal.csv) · [results](review/crosscheck.txt) · [pin assignments](review/terminals.csv) · [logic sources](timing-sources.json)

`U32.1` now reads `RUN_B`. `U33.1` reads `RUN_A`. pins 3 still read the local run outputs. each chip now checks both outputs. the direct stop paths stay in place. the [change check](local.py) permits two input changes and two net name changes. the [bench list](review/bench-population.csv) still has 160 placements at the same positions.

[2,592 two-interval cases](review/raw-history.csv) test one inverter package at a time. all 2,574 cases without a valid interval and fresh grant kept both commands low. among the 18 eligible cases, eight allowed both commands. ten failed closed because an inverter output stayed low. the [two-pulse comparison](review/double.txt) tests 13,824 histories per revision with ideal cancellation. these tests overlap. the counts are not failure rates.

## what a break can disconnect

![two simulated cuts on each copper pattern](review/split.png)

both panels show the same 1o logic. the left panel shows a rejected route. one break near `U23.11` could disconnect both readers from the driver. with the other run input low, the model accepted a new grant after the connection returned. a permanent break left one command high in that test.

on the right, the two branches leave the pad separately. the tests repeat each cut at its original coordinates. both readers stay connected in both replays. at x = 61.25 mm, the nominal opening between branches measures 0.08 mm. the branches share one electrical connection. a factory could merge them without creating a short between different nets. do not assume that the separation survives fabrication.

- [copper checks](review/arm-opens.txt) cover 44 via connections and 222 transverse cuts on `ARM`, `RUN_A` and `RUN_B`. none disconnects both readers. 90 track sections lack an eligible sample. the model excludes arbitrary cracks, missing pads and timing effects.
- [760 histories](review/open-duration.csv) for sampled cuts all end at `00`. the test assumes disconnected groups resolve low. it distinguishes a group with a pull-down from a floating input. it does not establish actual pin voltage.
- [rejected route](control/shared-cuts.csv) · [rejected histories](control/shared-duration.csv) · [final cuts](review/arm-opens.csv) · [replay results](review/split-test.txt)

## why the board stays on hold

1. [a break at the driver](review/source-joints.csv) can still look like a valid disarm. if `U1.16` loses contact, `R30` can pull both inputs low. the model assumes that happens for 40 ms. contact returns before a fresh grant and draw. both commands return. if the contact stays open, both stay low. the test does not show a restart without a new grant. `U1.20` and `U1.21` report draw and health, not actual commands.
2. with one run input low, an intermittent open at the other run output can also fool both readers. see `U20.11` and `U23.11` in the same table. check a separate source of permission before adding more copies of the same signal.
3. the [forced pin tests](review/failed-gate.txt) still find 48 paired returns. the four bits mean low at `U20.13 U23.13 U32.1 U33.1`, in that order. only the first two pins now read `ARM`. the last two read `RUN_B` and `RUN_A`. for example, `0111` now forces `U33.1` low despite a high `RUN_A`. this adds a feedback error to the original fault. see the [actual receiver tests](review/receiver-gate.txt) and [forced feedback](review/feedback.csv). eight of 1,134 negative cases with fixed chip outputs returned `11`. all eight require a fault on `U20` or `U23` that clears before a new grant. the earlier `1101` case has no direct four-input equivalent on `ARM` alone.
4. [timer cancellation](review/missed.csv), [one-sided commands](review/veto.csv), [release clocks](review/clocks.csv) and [charge faults](review/charge-blind.csv) remain open. the model assumes stable power and settled gates. it processes expiry first at equality. it cannot establish pulse capture, real reset timing or energy interruption.

## what the layout checks cover

[the two builds](review/replay.txt) compare decoded artwork and drills. [the router](route.py) checks the exact intermediate grid before applying the explicit final paths. the grid alone contains two conflicting paths. the two preview images differ at some edge pixels. compare the decoded layers rather than image hashes. use only the final routes. [the reopened board](review/all.json) and [the drilled copper](review/copper.json) check connectivity. [the build log](review/rebuild.log) includes a deliberate open and short. no separate schematic parity check took place.

[process checks](review/process.json) flag 30 narrow lands at `U2/U3`. the solder mask, stencil, via plugging, connector and sensor still need factory checks. the drill reader warns about `G90`. check the factory interpretation before release. [320 offline warnings](lint.txt) do not show current supplier stock. the pack, socket fit, pressure path and output stages still need qualification.

## reproduce in scratch

use the pinned inputs only. the post-build checks require the exact failure messages from the three release tests. a successful run reproduces these faults.

```sh
set -e
sha256sum --quiet --strict -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-check.XXXXXXXX")
for name in a b; do
  mkdir "$work/$name"
  while IFS= read -r f; do cp --parents -- "$f" "$work/$name/"; done <rebuild-inputs.txt
done
cp routes.json unrouted.json "$work/b/"
(cd "$work/a" && bash verify.sh --reroute)
(cd "$work/b" && bash verify.sh)
(cd "$work/a" && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B compare.py ../b)
cmp "$work/a/review/renewal.csv" "$work/b/review/renewal.csv"
while IFS= read -r f; do cp --parents -- "$f" "$work/a/"; done <post-inputs.txt
(cd "$work/a" && bash post.sh)
```
