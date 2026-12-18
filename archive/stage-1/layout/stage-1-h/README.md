# stage 1h · isolated bench board · 18 dec 2026 pt

**not a manufacturing release. do not order, attach a cell or connect a heater.** the active layout adds a second release check to both channels. this closes the 1g repeat-start case in the settled model. [electrical review and remaining faults](electrical.md)

[editable board](review/cart.kicad_pcb) · [tscircuit source](cart.board.tsx) · [populated parts](review/bench-population.csv) · [omissions](review/omit.csv) · [probe map](review/probes.csv)

![stage 1h bench fixture. controller left, lockout channels at right, socket reserve upper right](review/preview.png)

## what changed

- the two unused flip-flop sections at `U27` and `U28` now remember a release until readiness actually falls. the first layout lost a stop check. `U31` (`SN74HCS08DYYR`, `C5217079`) and `C45` (`CL05B104KO5NNNC`, `C1525`) restore it. [compound stop tests](review/compound.csv)
- `R9`, `R30`, `R31` and `R44` change from 100 kΩ to 10 kΩ (`C25804`). [bias screen](review/bias.csv). placement is unchanged for the original 134 parts. both added parts reuse existing catalog codes. [inventory](inventory.json) is historical, not a new stock check.
- `J2 F1 Q2 Q3 U5 U6 U8 L2` remain absent. no changes to the controller, battery selection, socket allocation or gaming scope. `core-bom.csv` is the original allocation. use the review population for this fixture. `control/` contains earlier and rejected designs only.

## checks

| evidence | result |
|---|---|
| [receiver combinations](review/capture.csv) | after release, 1g restarted both commands in 7 of 64 cases without rearm. 1h kept both off in all 64 |
| [additional faults](review/shared.csv) | the common guard package forced high plus a partial arm pulse can still bypass both checks. [separated disturbances](review/separated.csv) can also accumulate before a new rearm |
| [stop sweep](review/veto.csv) | 1,309 cases. no paired commands after a stop. 252 retained one. all 1,267 inherited results matched 1g |
| [charger](review/charge-faults.csv) | 6,528 inherited cases unchanged. [shared-line and enable-pin failures](review/charge-blind.csv) still block release |
| [board connectivity](review/connectivity.json) | four layers, 123 nets, 647 numbered terminals, all 504 connections routed, 470 vias |
| [KiCad 10.0.6](review/all.json) | zero reported violations or opens after refill and reopen. five check classes ignored. no independent schematic comparison or electrical-rule approval |
| [drilled copper](review/copper.json) | 474 plated features including four slots. deliberate `U2.16` open and `CC1`–`CC2` bridge both detected |
| [arm paths](review/arm-opens.txt) | none of 8 single barrel removals or 52 sampled cuts separated both memory clears from the run inputs. 21 runs lacked a qualifying sample. both disjoint route corridors checked |
| [assembly readback](review/readback.json) | 599 paste apertures, 136 placements, 42 codes. no upload lists in this archive |
| [two builds](review/rebuild.txt) | identical route data. 6,988 native records matched. 272 offline supplier warnings matched apart from IDs and order. decoded artwork on nine layers and both drill files matched |

[offline lint](lint.txt) · [build log](review/rebuild.log) · [post-build checks](review/audit.txt) · [conditional power margins](review/bounds.txt). the native file also warns about incomplete schematic and courtyard data. the drill reader flags `G90` header placement. check the factory interpretation; the local reader recovered the expected geometry.

## still required

1. qualify disarm timing and startup under disturbances. verify independent interruption under short, reset, false draw and single-channel faults. `TP24` does not detect an unpowered cable. do not use `TP9` as a supply; it bypasses the fuse allocation.
2. resolve a charger cutoff independent of `U3.4`, usb source and suspend behavior, the protected harness and pouch temperature limits. check fault energy and the 0.22 mm necks on `BAT` and `BUCK_IN`.
3. verify physical socket fit, force, return and pressure transfer with heater power disconnected. confirm YTL sensor pin, reel, bore, paste and assembly process with the factory at order preparation. qualify stack, vias, mask, assembly rotations and usb shell soldering. no supplier contact or powered tests performed.

## reproduce outside the frozen directory

use the local offline caches and the tools in [verify.sh](verify.sh). copy only [compiler inputs](rebuild-inputs.txt) before building. adding files changes compiler metadata. the adapter supplies inner fills, special lands and selective paste. do not substitute a raw export. run [compare.py](compare.py) between two scratch builds before removing scratch-only placement lists.

```sh
set -e
sha256sum --strict --quiet -c SHA256SUMS
work=$(mktemp -d "$TMPDIR/cart-replay.XXXXXXXX")
while IFS= read -r f; do cp --parents -- "$f" "$work/"; done < rebuild-inputs.txt
(cd "$work" && bash verify.sh --reroute)
cp audit.py bounds.py shared.py arm-copper.py "$work/"
cp review/bench-population.csv "$work/review/"
(cd "$work" && python3 -B bounds.py && python3 -B shared.py && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B audit.py && uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B arm-copper.py)
```
