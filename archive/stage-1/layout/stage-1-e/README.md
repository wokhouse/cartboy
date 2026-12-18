# stage 1e · charge inhibition · 18 dec 2026 pt

**review only. do not order, connect a battery, or attach a heater.** this board adds a second temperature sensor and routes two series switches at the charger command input. neither switch is fitted. the circuit still cannot override a short directly on that input or guarantee a stop when a shared sensor indication is missing. [electrical review](electrical.md)

[editable pcb](review/cart.kicad_pcb) · [tscircuit source](cart.board.tsx) · [assembly drawing](review/assembly.png) · [combined bench list](review/bench-population.csv) · [omissions](review/omit.csv) · [test points](review/probes.csv)

![nominal fitted bodies over plotted copper, mask and legend](review/preview.png)

## what changed

- `U25` adds decision logic and `U26` monitors the charger area. `Q2` and `Q3` are now two separate `AO3400A` positions, not one bipolar switch. this is not a retrofit for 1d. both charge decisions require both temperature windows, the request and reset release. `TP28` now shows `REQUEST_A`, not readiness. `TP16` moved to (20.5, 6.5) mm from the top left. it observes `CE_N` with a `SYS` pull-up, not a 3.3 V signal.
- the proposed circuit rejected all three previous false permissions. [64 healthy input states](review/charge-control.csv) include one intended enable and 63 stops. [6,528 fault/state pairs](review/charge-faults.csv) yielded no enable against an asserted veto. the [shared-line counterexamples](review/charge-blind.csv) remain outside that result. none of the calculations establishes cell current.
- the [load tests](review/veto.csv) still show 304 one-sided commands among 987 cases. no case in that screen left both commands active after a stop. [33 histories](review/logic.csv) and [28 comparisons](review/before-after.csv) include the 1c failures. the physical interlock and short detector are still missing. a low command alone is not a measured interruption.

## layout and assembly evidence

| item | result |
|---|---|
| [rebuild](review/rebuild.log) and [connectivity](review/connectivity.json) | 130 × 84 mm, 4 layers, 109 nets, 442/442 routed connections, 404 vias |
| [KiCad 10 checks](review/all.json) | 0 reported violations and 0 opens after refill and reopen. 5 ignored rule classes. no schematic comparison |
| [drilled metal](review/copper.json) | 565 numbered terminals, 14 isolated lands, 408 plated barrels including four slots. the controls detected the `U2.16` cut and `CC1` to `CC2` short |
| [stencil and drill readback](review/readback.json) | 511 paste openings. all 6 proposed switch lands are paste-free. [audit](review/audit.txt) |
| [repeat export](review/rebuild.txt) | the fresh reroute matched an earlier route run. the repeat build matched 6,186 native design records, 9 decoded gerber layers and 2 drill files. lookup warning order and IDs excluded |
| [bench population](review/bench-population.csv) | 126 top-side placements, 42 codes and 8 deliberately empty sites. the historical core allocation is not assembly authority |

`J2 F1 Q2 Q3 U5 U6 U8 L2` must stay absent. no stencil deposit or placement for these positions. the combined bench list replaces factory upload files in this review. [inventory](inventory.json) includes the new exact-code checks for [C20917](https://jlcpcb.com/partdetail/C20917) and [C22961](https://jlcpcb.com/partdetail/C22961); the other rows are inherited snapshots. a catalog listing is not factory approval. [offline lint](lint.txt) reports zero errors and 252 part lookup warnings. the exporter checks numbered trace pairs, not named-net counts. native warnings include missing schematic and courtyard information. the drill reader reports `G90` header placement warnings. confirm holes and stencil in the eventual factory preview.

## release holds

1. provide a charge stop independent of `U3.4`, prove usb permission, suspend and restart, and qualify the pack’s temperature sensor and harness. verify actual voltage levels, battery current, cold startup, brownout, timer restart and component tolerances. [conditional bounds](review/bounds.txt) are not measurements.
2. implement output-short detection and a stop that stays off through retries. test stored energy, independent interruption, one-sided commands, regulator dropout and temperature on inert equipment. verify the 0.22 mm sections of `BAT` and `BUCK_IN`. do not use `TP9` as a power input; it bypasses the fuse site.
3. implement a physical unpowered-plug interlock. `TP24` is a test point; `R44` defaults to denied. reject false sensor events. confirm the original YTL pin, pressure port, stencil and factory process, and use a disconnected fixture for socket fit and pressure transfer. confirm stack, copper, drill tolerances, shell joints, reel rotations and production tests. no factory submission, procurement or physical test.

## reproduce in new scratch only

use the existing offline bun and uv caches, `bwrap`, KiCad 10, `pcbnew` and dependencies in [verify.sh](verify.sh). the compiler hashes the input tree. start with exactly [these inputs](rebuild-inputs.txt). the two control json files are intentional previous failures. the optional audit and limits scripts run *after* the design build. do not substitute native plots for the adapter that handles planes, special lands and selective paste.

```sh
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
while IFS= read -r f; do cp --parents -- "$f" "$work/"; done < rebuild-inputs.txt
(cd "$work" && bash verify.sh --reroute)
cp bounds.py audit.py "$work/"
(cd "$work" && python3 -B bounds.py && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B audit.py)
```

[compare.py](compare.py) compares two scratch builds before removal of machine lists. [charge.py](charge.py) tests the actual pin graph, including reversed switches and a common driver as negative controls. only a powered, instrumented test can establish interruption.
