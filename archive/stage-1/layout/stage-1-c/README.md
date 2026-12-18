# stage 1c · routed bench board · 18 dec 2026

**review only. no order, battery, charging test or heater.** the board does not implement a qualified cutoff for an output short. the input circuit still lacks a physical plug interlock. a clean layout check cannot approve either function.

[editable board](review/cart.kicad_pcb) · [tscircuit](cart.board.tsx) · [full assembly view](review/assembly.png) · [bench parts](review/bench-bom.csv) · [placements](review/bench-cpl.csv) · [omissions](review/omit.csv) · [terminal map](review/terminals.csv)

![1c preview from plotted copper, mask and ink with nominal fitted bodies](review/preview.png)

## what changed after the 1b review

- **usb protection.** the 1b board left `U2.16` and `U2.17` open. the [TPD6S300 data sheet](https://www.ti.com/lit/ds/symlink/tpd6s300.pdf), `SLVSDK3C` p. 4, labels them `N.C.` but says “Unused pin. Connect to Ground” for both. 1c connects them to ground. the [drilled copper check](review/copper.json) places both in the same connected group as `U2.13`. the two system-side signal contacts `U2.14` and `U2.15` stay separate and open. the board has no sideband multiplexer. confirm this unused-port treatment before release.
- **activation fault.** in 1b a single false high at `U12.4` could clock both latches without starting the timer. 1c has two separate signal conditioners and timers. each timer can clear its own latch directly and the other through `U20`. the [comparison](review/before-after.csv) reproduces the old failure. in 1c the same event still asserts **one** enable, not both. that is not proof that the physical output stays off. see [the electrical notes](electrical.md).
- **bench readback.** `R19` and `R45` now pull the two absent devices’ status lines low, not high. they are bench-only 1 kΩ parts. `R40` now has tolerance margin above the supervisor’s external pull-up minimum. the reset timing remains open.
- **service.** `TP25` through `TP27` expose the second path. `TP9` connects to the battery node on the charger side of the open fuse location. never inject power there. `TP16` follows the system rail through `R8`, not a 3.3 V logic reference. `TP24` does not sense a physical plug. see [probe positions](review/probes.csv).

## what was checked

| check | result | evidence |
|---|---|---|
| board and routing | 130 × 84 mm, four layers, 91 nets, 386 of 386 port pairs routed, 332 through vias | [build](build.log) · [connectivity](review/connectivity.json) |
| board rules | no errors, warnings, exclusions or opens reported on reopening; five ignored rule classes in profile | [all severities](review/all.json) · [project](review/cart.kicad_pro) |
| physical connectivity | 491 numbered terminals, including 14 isolated contacts; 336 plated barrels including four slots; no unexpected net joins or splits | [geometry](copper.py) · [results and fault controls](review/rebuild.log) |
| plotted geometry | nine gerber layers, two drill files, 441 top paste apertures, no rear placements | [readback](review/readback.json) |
| bench assembly | 111 placements, 41 different catalog codes, seven excluded sites, 27 test pads and two wiring lands | [assembly check](assembly.py) · [dated inventory](inventory.json) |
| digital behavior | 30 sampled histories and 16 charge input combinations; includes known unsafe responses | [replay](review/logic.csv) · [limits](electrical.md) |
| repeat build | same board data, routes, placement lists, native design records and decoded films | [comparison](review/rebuild.txt) |

`copper.py` reconstructs the four flat metal layers, subtracts drill profiles, and joins surviving collars only at plated tools. it checks contacts against the resulting connected pieces without reading gerber net names. it uses polygonal approximations to circular features and resolves bridged plane holes with an area check. this is a nominal connectivity test, not a minimum-finished-width or plating test. it rejected the old floating ground pin, a simulated cut around `U2.16` and a bridge between `CC1` and `CC2`. the fault controls never change the files.

`J2`, `F1`, `Q2`, `U5`, `U6`, `U8`, `L2` have no placement or paste. keep all seven out. the [r1 allocation](core-bom.csv) and [original holds](holds.csv) are historical inputs, not placement authority. adding the seven parts would not create a working design. `F1` still has no approved fuse. the nominal 10.5 mm cutout and 32 mm reserve do not establish fit, contact force or a working pressure path for the MM510 V2. use only a disconnected fixture for initial fit checks.

## what prevents release

1. **power faults.** design and independently check a retained output-short stop, including a short present before startup. verify both final interrupters, retry behavior and residual energy. `U6` can retry; `U8` alone cannot guarantee a latched stop. see `U6` p. 10 and `U8` pp. 34, 38 in [the source index](sources.json). first electrical load tests require an inert fixture, not a cartridge. check dropout, the three regulated levels, the 0.22 mm `BAT` and `BUCK_IN` sections, return paths and thermal rise.
2. **power sources.** qualify the single protected pouch, keyed harness, temperature limits, independent interruption and fuse. the bare thermistor check failed previously. prove charge authorization and usb current at startup, reset, update, suspend and recovery. `R6` selects 500 mA; a setting is not permission. `Q2` is absent and `CE_N` has a system-rail pull-up. do not assume zero battery-pin current. no firmware or power tests here.
3. **false starts.** the plug detector is missing. `R44` defaults to inhibited. prove physical containment of an unpowered plug and withdrawal before reauthorization. settle the stale-arm, repeated false event, single-path drive, shared sensor, reset and logic-power cases in [the notes](electrical.md).
4. **assembly.** retain the original YTL `C49230424` allocation. confirm the `TM` pin, bore, stencil, nozzle, moisture handling and factory process at order preparation. no factory request sent. check stack, thickness, holes, minimum copper, rails, registration, part drawings, reel rotations and the usb shell joint process. no factory acceptance, independent schematic check or physical tests.

## reproduction

start with `sha256sum --strict --quiet -c SHA256SUMS`. in **a new scratch directory**, copy only `*.py`, `*.sh`, `*.tsx`, `*.c`, `*.csv`, `bun.lock`, `.gitignore` and these inputs: `lands.json inventory.json sources.json package.json tsconfig.json`. run `bash verify.sh --reroute` there. it requires the offline bun and uv caches, `bwrap`, KiCad 10 with `pcbnew` and the packages in [verify.sh](verify.sh). run `compare.py <fresh-copy>` with the gerbonara environment from the checked directory. `python3 -B baseline.py <path-to-1b-board.json>` writes the comparison in a disposable 1c copy only. it authenticates the previous board. never run generators in a frozen copy.

use `review.py` for the planes, annular pressure port, special corner lands, mask and stencil. never substitute native plots or the raw `placement-kicad.csv`. the pick list uses provisional body centers, negative y down and rotation relative to the local pattern, not a verified reel zero. the [preview](review/assembly.png) uses nominal body boxes. the drill reader flags `G90` after the header in each file; the decoded geometry passed. check the factory preview before relying on it.

[lint](lint.txt) reports zero errors and 222 offline part lookup warnings. these are not supplier approvals. it counts both source and routed traces and no named-net objects. `review.py` uses numbered port groups instead. the [native warning list](review/connectivity.json) includes generic chip metadata, an absent schematic sheet and no native `J1` courtyard. the saved rules omit five classes listed in [the full report](review/all.json). no claim of schematic parity or physical qualification follows from these checks.