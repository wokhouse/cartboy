# stage 1d · dual shutdown logic · 18 dec 2026 pt

**bench review only. do not order, connect a cell or attach a heater.** in the four cases that defeated both shutdown commands on 1c, both commands now go low. the tests evaluate logic levels, not current. the prototype still lacks a retained short-circuit stop. a thermal fault can still leave the charge request high. [electrical findings](electrical.md)

[editable pcb](review/cart.kicad_pcb) · [tscircuit](cart.board.tsx) · [assembly view](review/assembly.png) · [bench parts](review/bench-bom.csv) · [placement](review/bench-cpl.csv) · [do not fit](review/omit.csv) · [test points](review/probes.csv)

![1d review: nominal fitted bodies on plotted copper, mask and silkscreen](review/preview.png)

## changes

- `U20` and `U23` each check reset, plug status, temperature and arm. `U19` and `U24` separately require both results. `U13` and `U14` each receive both timeout signals. dropping `ARM` now clears permission. a fresh draw alone cannot rearm the healthy design. [old vs new](review/before-after.csv)
- `TP28` reports whether both ready bits are high. `U1.20` now observes agreement of the draw signals through `R49`, not just path A. `U1.21` still observes both timer lines through `R48`. none measures output current.
- added two `SN74HCS08DYYR` packages (`U23`, `U24`), two 100 nF bypass capacitors (`C37`, `C38`) and one 100 kΩ pull-down (`R50`). all use existing codes `C5217079`, `C1525`, `C25803`. the [inventory](inventory.json) is a dated assembly catalog snapshot, not reserved stock. the historical [parts allocation](core-bom.csv) is an input only. do not use it as a placement list.

## verification

| check | result | evidence |
|---|---|---|
| typecheck, build and route | 130 × 84 mm, four layers, 99 nets, 413/413 port pairs, 368 through vias | [run](review/rebuild.log) · [connectivity](review/connectivity.json) |
| reopened board | zero reported violations or unconnected items under the supplied rules | [all severities and five ignored checks](review/all.json) · [rules](review/cart.kicad_pro) |
| plotted metal | 526 numbered contacts, including 14 isolated contacts; 372 plated holes including four slots | [copper check](review/copper.json) · [terminals](review/terminals.csv) |
| assembly | 116 top placements, 41 codes, seven omitted positions; 475 paste apertures | [film readback](review/readback.json) · [bench list](review/bench-bom.csv) |
| repeat build | both clean builds produced the same routes, placements, native design records and decoded geometry for nine gerber layers and two drill files | [comparison](review/rebuild.txt) |
| shutdown | 33 histories plus a separate 847-case fault screen. no paired command after a stop in that screen. 304 cases showed one command active at some point after the stop | [histories](review/logic.csv) · [screen](review/veto.csv) |

the [drilled copper test](copper.py) reconstructs connectivity without gerber net names. its negative controls cut the `U2.16` ground tie and bridge the two configuration pins in memory. the test rejected both. it checks nominal shapes and complete collars, not plated thickness or production tolerances. the drill reader warns about `G90` header placement in both files. check the factory preview. [lint](lint.txt) reports zero errors and 232 offline catalog warnings. it counts both trace record types and no named-net records. the translation checks numbered port pairs instead. native warnings include an absent schematic sheet and a missing courtyard. no schematic parity or factory approval.

## release holds

1. keep `J2 F1 Q2 U5 U6 U8 L2` out. the bench stencil and placement list exclude them. fitting them does not complete the design. `TP9` bypasses the missing fuse; never inject power there. `TP16` can reach `SYS`. `TP24` is not a plug detector. `R44` defaults to inhibited. `R19` and `R45` are bench-only pull-downs.
2. independently detect and retain an output short before startup and during operation. verify both switches, one-sided commands, stored energy, current decay, retry behavior and recovery using an inert fixture. `U6` may retry. `U8` does not guarantee a retained stop. `BAT` and `BUCK_IN` still have 0.22 mm segments. verify current, heating, regulator limits and returns before any load test.
3. resolve thermal and charge permission, the single protected flat pouch, keyed harness, fuse and thermistor limits. validate usb startup, host permission, update, reset and suspend behavior. a configured 500 mA limit is not permission. prove reset timing with the actual `C3` load and the controller’s internal pull. no firmware, physical interlock or powered tests here.
4. keep the YTL `C49230424` footprint provisional. obtain factory confirmation of `TM`, port, stencil, reel, nozzle and process before order. check the `MM510 V2` against a disconnected fixture for retention, contact and pressure transfer. the 10.5 mm cutout and 32 mm reserve are trial geometry. the `ILEVA FCC01` reference does not prove fit. qualify stack, copper, hole tolerances, panel handling, shell joints and reel rotation. no supplier contact or submission.

## reproduce from this directory

use the matching bun/uv caches, `bwrap`, KiCad 10 with `pcbnew` and the packages in [verify.sh](verify.sh). the scratch tree must start with **only** the files in [rebuild-inputs.txt](rebuild-inputs.txt). the compiler hashes its input tree. keep the local library and project beside the editable board. use the reviewed adapter for planes, special lands and selective paste. never substitute native plots or the raw kicad placement export.

```sh
sha256sum --strict --quiet -c SHA256SUMS
scratch=$(mktemp -d "$TMPDIR/cart-rebuild.XXXXXXXX")
while IFS= read -r f; do cp --parents -- "$f" "$scratch/"; done < rebuild-inputs.txt
(cd "$scratch" && bash verify.sh --reroute)
uv run --offline --no-project --with gerbonara --with cairosvg --with pillow --with shapely python -B compare.py "$scratch"
```

`control/board-1c.json` is a deliberate failing input for regression tests, not the board for this revision. the checker requires its failures and the known charge permission failure to reproduce. a green rebuild does **not** clear those holds.
