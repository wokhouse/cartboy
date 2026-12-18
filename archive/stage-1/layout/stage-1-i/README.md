# stage 1i · timed disarm · 18 dec 2026 pt

**review only. no operating battery, charger enable, draw sensor or heater path. do not order.** the timing circuit rejected the short split pulses that restarted 1h. a gap missed by both timers can still permit a restart. [timing evidence and physical acceptance test](electrical.md)

[editable board](review/cart.kicad_pcb) · [tscircuit](cart.board.tsx) · [bench population](review/bench-population.csv) · [probe map](review/probes.csv) · [omissions](review/omit.csv)

![stage 1i fixture with two timer completion probes and empty socket reserve](review/preview.png)

## design delta

the two timers check for a quiet, disarmed interval. each channel requires both timers to complete. an idle rearm edge is still necessary. the original run inputs do not wait on the timers to stop a command. [numbered board](board.json) · [netlist generator](netlist.py) · [boundary check](boundary.py)

| additions relative to 1h | function | assembly code |
|---|---|---|
| `U32/U33` | arm and completion inverters | `C37361` |
| `U34/U35` | separate timed resets | `C43698` |
| `U36/U37` | check both completions and qualify rearm | `C5217079` |
| `U38` | dual storage for completed intervals | `C2919014` |
| `C46–C52` | seven local bypass capacitors | `C1525` |
| `R57/R58` | 100 kΩ completion pull-ups | `C25803` |
| `R59/R60` | 18.7 kΩ manual reset pull-downs | `C22893` |
| `TP29/TP30` | bare completion contacts | not fitted parts |

154 placements, up from 136, on the same 130 × 84 mm board. all 42 catalog codes were already used. [inventory](inventory.json) is the inherited screening snapshot, not a stock refresh. [timing parts](timing-sources.json) reuse existing exact part drawings. the r1 `core-bom.csv` is a historical allocation. it is not the fitted list.

## verified on the isolated design

| check | result |
|---|---|
| [short interruptions](review/separated.csv) | on the 225 paired masks without a complete low sample, repeat starts after rearm fell from 104 to zero. [both timers miss a gap](review/missed.csv) is a separate failure case |
| [connectivity](review/connectivity.json) | four layers, 738 terminals, 139 nets, 575 of 575 connections routed, 600 vias |
| [KiCad all severities](review/all.json) | no reported violations or unconnected items on refill and reopen. five check classes ignored. no matched schematic or electrical-rule approval |
| [drilled copper](review/copper.json) | 604 plated features including four slots. deliberate `U2.16` open and `CC1`–`CC2` short both detected |
| [arm paths](review/arm-opens.txt) | no shared observer split in 10 barrel removals or 64 sampled cuts. 32 planar runs had no qualifying sample. independent routing corridors checked on actual films |
| [assembly](review/readback.json) | 691 paste openings matched. no paste for `J2 F1 Q2 Q3 U5 U6 U8 L2`. positions of the original parts retained |
| [two clean builds](review/rebuild.txt) | identical routes. 7,911 native records matched. 308 supplier warnings matched excluding IDs and ordering. all nine decoded artwork layers and both drill files matched |

[offline lint](lint.txt) reports zero errors and 308 warnings. the parts engine was offline. native warnings include incomplete schematic and courtyard data. the drill reader flagged `G90` positioning and recovered the expected geometry. confirm the manufacturer's interpretation. [build log](review/rebuild.log) · [post-build audit](review/audit.txt) · [assembly view](review/assembly.png)

## release holds

- measure cancellation during an incomplete delay. check the actual rail, reset defaults, asynchronous timing, pressure release and output interruption. individual commands can persist under faults. neither a correct model nor a clean board check proves the load is off.
- add a maintained short-circuit stop and cable detection without bus voltage. `TP24` is not a detector. do not power `TP9`; it bypasses the fuse position. check the 0.22 mm necks on `BAT` and `BUCK_IN`.
- resolve [common charger failures](review/charge-blind.csv) including an enable pin short, independently of the two switches. verify the protected pouch harness, temperature limits, usb power and suspend behavior. [6,528 inherited fault cases](review/charge-faults.csv) remain unchanged. [conditional margins](review/bounds.txt)
- verify socket force, return and pressure transfer without power. confirm the YTL reel, pin, bore, stencil, placement and reflow process before ordering. qualify stack, mask, drilling, vias and usb shell joints. no factory submission, purchase or powered test.

## reproduce

run from this directory with the offline tools in [verify.sh](verify.sh). copy exactly [these inputs](rebuild-inputs.txt) before compilation. extra files change native metadata. the adapter handles inner copper, special pad geometry and selective paste. use [compare.py](compare.py) on two scratch builds before removing machine-upload lists. those lists are excluded from this review package.

```sh
set -e
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
while IFS= read -r f; do cp --parents -- "$f" "$work/"; done < rebuild-inputs.txt
(cd "$work" && bash verify.sh --reroute)
cp audit.py bounds.py missed.py arm-copper.py "$work/"
cp review/bench-population.csv "$work/review/"
(cd "$work" && python3 -B bounds.py && python3 -B missed.py && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B audit.py && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B arm-copper.py)
```
