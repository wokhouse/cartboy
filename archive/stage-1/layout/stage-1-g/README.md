# stage 1g · disarm interlock · 18 dec 2026 pt

**isolated bench review only. do not order, attach a cell or connect a heater.** the modeled controller must now drop `ARM` between commands. unequal pulse capture can still defeat this rule. [circuit and fault evidence](electrical.md)

[editable board](review/cart.kicad_pcb) · [tscircuit source](cart.board.tsx) · [component positions](review/bench-population.csv) · [omissions](review/omit.csv) · [probe map](review/probes.csv)

![130 × 84 mm isolated fixture with usb at left and empty socket reserve at upper right](review/preview.png)

## verified changes

- changed only `U27.1` and `U28.1` in the numbered netlist. the [new control](review/disarm.csv) blocked the 1f busy-then-idle restart. full disarm and fresh authorization still worked. [all modeled transitions](review/reach.csv) · [unequal capture counterexample](review/pulse.csv)
- rerouted the control paths after a common break defeated both channels on the first layout. the [selected copper](review/arm-opens.txt) passed the shared-clear check on all 10 arm barrels and 51 sampled cuts. [electrical limits](review/arm-bias.txt) remain open.
- [1,267 stop cases](review/veto.csv) match 1f exactly. 252 still retained one command. [6,528 charge cases](review/charge-faults.csv) also match. [shared charge faults](review/charge-blind.csv) remain. a logic result is not measured interruption.

## manufacturing checks, not approval

| evidence | result |
|---|---|
| [compiled connectivity](review/connectivity.json) | four layers, 119 nets, 631 numbered terminals, 492 of 492 connections routed, 468 vias |
| [KiCad 10.0.6](review/all.json) | no reported violations or opens after refill, reopen or all severities. five ignored check classes. no schematic parity or electrical-rule check |
| [drilled copper](review/copper.json) | 472 plated features including four slots, 20 isolated lands. deliberate `U2.16` open and `CC1`–`CC2` bridge detected |
| [paste and placement](review/readback.json) | 583 apertures, 134 top placements, 42 catalog codes. unchanged parts and positions. no order or placement uploads |
| [two builds](review/rebuild.txt) | identical route data from two router runs. 6,840 native records matched, plus 268 lookup warnings ignoring their IDs and order. all 9 decoded artwork layers and both drill files matched |

`J2 F1 Q2 Q3 U5 U6 U8 L2` stay absent. the controller remains `CH32X035G8R6`. no game hardware or firmware. [inventory](inventory.json) is inherited and not a fresh stock check. [offline lint](lint.txt) reported 268 supplier warnings; its combined trace count includes source and pcb records. native warnings also include incomplete schematic and courtyard data. the drill reader flags `G90` header placement. [run evidence](review/rebuild.log) · [post-build audit](review/audit.txt)

## open before release

1. establish low defaults and minimum disarm time at the receivers. test unequal pulse capture, short gaps, the first false trigger, held requests, reset loading and command visibility. implement an independent latched output-short stop and an interlock for a cable without power. `TP24` is not a physical detector.
2. resolve a charger stop independent of `U3.4`, usb permission and suspend, pouch temperature limits, protected harness and fault energy. check the 0.22 mm necks on `BAT` and `BUCK_IN`. do not power `TP9`; it bypasses the fuse position.
3. verify the 510 socket fit and pressure transfer with power disconnected. confirm the YTL pin, pressure port, reel, stencil and factory process. qualify stack, vias, drill and mask tolerances, usb shell joints and assembly rotations. no factory submission, order or physical test.

## reproduce in fresh scratch

use the existing offline tool caches, `bwrap`, `kicad-cli`, system `pcbnew` and packages in [verify.sh](verify.sh). the [input list](rebuild-inputs.txt) excludes post-build checks because other files change compiler metadata. use [compare.py](compare.py) on two scratch builds before removing factory lists. the films use the board-specific adapter for ground planes, special pads and selective paste.

```sh
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
while IFS= read -r f; do cp --parents -- "$f" "$work/"; done < rebuild-inputs.txt
(cd "$work" && bash verify.sh --reroute)
cp audit.py bounds.py arm-bias.py arm-copper.py pulse.py "$work/"
cp review/bench-population.csv "$work/review/"
(cd "$work" && python3 -B bounds.py && python3 -B arm-bias.py && python3 -B pulse.py && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B audit.py && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B arm-copper.py)
```
