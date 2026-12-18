# stage 1f · one draw per grant · 18 dec 2026 pt

**bench review only. do not order, connect a battery, or attach a heater.** repeated draw pulses no longer start a second command on the same grant in the settled logic model. the first false trigger, controller renewal and missed release edges are still risks. [circuit review and limits](electrical.md)

[editable pcb](review/cart.kicad_pcb) · [tscircuit source](cart.board.tsx) · [assembly](review/assembly.png) · [bench parts and positions](review/bench-population.csv) · [omissions](review/omit.csv) · [probe list](review/probes.csv)

![1f isolated bench population and routing](review/preview.png)

## what changed

- added `U27/U28` to remember release independently, `U29/U30` to clear each path, and `C41–C44` to bypass the four supplies. the [pin map](review/terminals.csv) and [1e control](control/board-1e.json) are included. this is not a retrofit. `U1` is the existing `CH32X035G8R6`. no game subsystem or firmware is included.
- [release test](review/release.csv): three pulses after one grant used to request three activations. now only the first does. the [1,024-pattern sweep](review/rebuild.log) went from 756 histories with repeated starts to zero. [missed clocks](review/release-faults.csv) and [fresh grant counterexamples](review/grant-boundary.csv) bound the finding. `ARM` being held is not a guarantee against an electrical renewal.
- [stop tests](review/veto.csv): 252 of 1,267 settled cases retained a single command; none retained both after a tested stop. [charging tests](review/charge-faults.csv): 6,528 combinations unchanged from 1e. a [direct short at the charge-enable pin or lost common indication](review/charge-blind.csv) still defeats the proposed stop. [conditional electrical margins](review/bounds.txt) are not qualification.

## layout checks

| evidence | measured result |
|---|---|
| [connectivity](review/connectivity.json) | 130 × 84 mm, four layers, 119 nets, 492/492 connections, 442 vias |
| [design rules](review/all.json) | KiCad 10.0.6: 0 violations, 0 opens at refill, reopen and all reported severities. five ignored check classes. no schematic comparison |
| [drilled copper](review/copper.json) | 631 numbered terminals, 20 isolated lands, 446 plated barrels. the artificial `U2.16` open and `CC1`–`CC2` short were detected |
| [stencil](review/readback.json) | 583 paste openings. 134 bench placements and 42 component codes. [post-build checks](review/audit.txt) |
| [repeat build](review/rebuild.txt) | 6,814 native records agree. both builds used the same route data. 9 decoded gerber layers and 2 drill files matched; not a byte-for-byte claim for renderings or board metadata |

`J2 F1 Q2 Q3 U5 U6 U8 L2` remain empty. no machine placement or order archive is supplied. [component snapshots](inventory.json) refresh [C2919014](https://jlcpcb.com/partdetail/C2919014), [C5217079](https://jlcpcb.com/partdetail/C5217079) and [C1525](https://jlcpcb.com/partdetail/C1525); other lines are inherited. these are not reservations. the [offline lint](lint.txt) reports 268 supplier warnings and zero errors. its zero named nets and doubled trace count reflect its reporting of this format. use the numbered endpoint check and copper readback. the native export also flags incomplete schematic and courtyard data. the drill reader warns about the location of `G90` in each drill header.

## release holds

1. test recovery, short gaps, first false events, spurious controller renewal, reset loading, timing and independent physical interruption. implement a latched output short stop and an interlock for an unpowered cable. `TP24` alone is not an interlock.
2. resolve charger permission and suspend, a charge stop independent of `U3.4`, pack temperature limits, harness faults, overcurrent coordination and fault energy. recheck 0.22 mm segments of `BAT` and `BUCK_IN`. `TP9` bypasses the fuse position; it is not a power input.
3. confirm the 510 mechanical fit, pressure path, sensor process, footprint, handling and contamination resistance on an unpowered fixture. confirm stack, copper, slots, rotations, mask, stencil, component eligibility, tolerances and production checks with the factory. no physical test, upload, order or sign-off.

## reproduce in a fresh working directory

start with the [input manifest](rebuild-inputs.txt). use the existing offline bun and uv caches, `bwrap`, `kicad-cli`, system `pcbnew` and dependencies in [verify.sh](verify.sh). use the adapter for the plane, aperture and omitted-site definitions. do not overwrite the evidence copy. the combined bench list is needed by the post-build audit, not by the design generator.

```sh
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
while IFS= read -r f; do cp --parents -- "$f" "$work/"; done < rebuild-inputs.txt
(cd "$work" && bash verify.sh --reroute)
cp bounds.py audit.py grant-boundary.py "$work/"
cp review/bench-population.csv "$work/review/"
(cd "$work" && python3 -B bounds.py && python3 -B grant-boundary.py && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B audit.py)
```

[compare.py](compare.py) runs on two scratch builds before removal of machine lists. [release.py](release.py) and [grant-boundary.py](grant-boundary.py) distinguish a static request from a new electrical grant. [retention.py](retention.py) guards the prior stop behavior.
