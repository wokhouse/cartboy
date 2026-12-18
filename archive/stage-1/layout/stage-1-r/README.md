# 1r · the controller and safety circuits can still lose ground

**bench review only. do not order. keep the battery and heater disconnected.** the bench list omits the pack connector, charging switches, draw sensor and heater stages. no physical tests took place.

[editable board](review/cart.kicad_pcb) · [assembly preview](review/assembly.png) · [source](cart.board.tsx) · [bench parts](review/bench-population.csv) · [omissions](review/omit.csv) · [probes](review/probes.csv)

## both pull-downs kept their ground paths in the single-break tests

`R61` and `R30` give the two activation inputs a path to ground when the controller does not drive them. each resistor now has two tracks at its ground pad. `R61.2` exits north and east. `R30.2` exits west and south. [the change](route.py) keeps all 610 earlier routes, all positions and all holes. no parts changed.

![original and added paths with single-cut locations](review/ground-map.png)

the orange marks show the four cuts. each test starts with intact copper. on 1q the original cut at either resistor separated its ground pad from the board. on 1r either track can break while the other maintains continuity. cutting both tracks at one resistor isolates just that pad. this last test checks that the model can detect the failure.

| ground test on 1r | cases | cases that isolate either resistor pad from the planes |
|---|---:|---:|
| original and new exit cuts | 4 | 0 |
| other sampled cross sections | 599 | 0 |
| single plated connections | 174 | 0 |

[the 777 tests](review/ground-cuts.csv) include all [769 earlier tests](control/1q/ground.csv). five earlier cases disconnected a pull-down. some cuts sample the same short track at different points. [the comparison](review/delta.txt) found no new ground disconnections in the matched cases. the eight additional tests did not disconnect any ground pad.

[the test](ground.py) reconstructs four copper layers from the plots and subtracts the holes. it checks continuity to both inner ground planes. removing plating breaks the connection between layers but retains each ring. track tests remove a 0.05 mm strip from one face. they exclude pads and holes. [292 of 904 segments](review/ground-skipped.json) lack a clean sample. the test does not cover cracks across several tracks, internal plane damage or real voltages.

## what still prevents release

[127 tests](review/ground-holds.txt) disconnect at least one other ground pad. 110 affect a part on the bench list. the totals count test locations, not the probability of failure. [the exposure list](review/ground-exposure.csv) separates populated parts, bare contacts and omissions. positions below use mm from the upper left, with y increasing downwards.

| failure | location | lost connection |
|---|---|---|
| controller track | 19.3, 46.2 | `U1.7` |
| activation gate via | 54.2, 46.0 | `U20.7` |
| temperature switch via | 92.0, 13.8 | all ground connections at `U16`, `C28.2` and fixture pad `X1.2` |
| timer via | 96.0, 64.3 | all ground connections at `U22` and `C36.2` |

`U16.3` connects to `OK`. `U22.1` connects to `OK_B`. both command paths use both signals. the model cannot tell what either device drives after ground loss. check those shared connections before any powered trial. a disconnected pin does not prove an unwanted start or a safe stop.

[one open solder joint](review/contacts.csv) at `U20.13` or `U23.13` can leave the input pin without its external pull. the corresponding board pad still has a path to ground. a probe on the pad cannot rule out that failure. neither track can bypass an open resistor.

[the signal checks](review/bias.txt) still pass all 70 sample breaks on `ARM_A` and `ARM_B`. [the two activation paths](review/arm-map.png) share the controller. `TP11` and `TP12` show `STOP_A` and `STOP_B`. `11` requests both stages. `00` requests neither. these are commands, not current measurements.

- [the restart test](review/phase-gate.txt) gave `00` after a single controller contact opened in all 288 post-use trials. a common low on both outputs still allowed `11` in 10 of 144 trials after recovery and a fresh grant.
- [the feedback test](review/receiver-gate.txt) still gave `11` in eight of 1,134 negative cases. unused permission, [timer cancellation](review/missed.csv), [charge faults](review/charge-blind.csv) and actual energy interruption remain open.
- [the bench list](review/omit.csv) excludes `J2 F1 Q2 Q3 U5 U6 U8 L2`. the pack, socket fit, sensing path and assembly process still need qualification.

## what the builds establish

[the reopened board](review/all.json) has no violations, unconnected items, ignored classes or exclusions. [the intact copper](review/copper.json) matches 781 numbered terminals across 150 connected nets and 23 isolated pads. [the builds](review/replay.txt) match on decoded artwork and drills. one uses the 1q control and the other uses saved 1r routes. [the via check](barrels.py) maps 678 route references to 671 holes. no separate schematic comparison or independent engineering sign-off took place.

[the comparison](review/delta.txt) limits the front copper change to the two branches. the front legend also changes. the comparison permits less than 0.000001 mm² of difference outside the two review windows. the other seven artwork layers and both drill sets match 1q. [the offline check](lint.txt) reports 322 supplier warnings. it does not check stock. [the process check](review/process.json) flags 30 narrow lands on `U2/U3`. resolve mask, stencil, via treatment and the `G90` drill warning before release.

## repeat in scratch

`post.sh` requires the ground and signal tests to pass. it also requires five specific release denials. a successful run reproduces those blockers. [the original test result](review/prior-ground.txt) uses the same ground test on a scratch copy of 1q. do not use temporary placement files for ordering.

```sh
set -e
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-1r-check.XXXXXXXX")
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