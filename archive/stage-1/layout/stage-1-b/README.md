# stage 1b · release review

**do not order, fit a cell or connect a heater.** this revision tests the layout and the logic design. it does not deliver a functioning cartridge power unit. the copper includes engineering allocations that the assembly files deliberately leave empty. the bench package does not include a live configuration.

[board view](review/assembly.png) · [top copper and mask](review/top.png) · [tscircuit](cart.board.tsx) · [editable board](review/cart.kicad_pcb) · [test points](review/probes.csv)

![film-based bench assembly preview](review/preview.png)

## what the checks establish

- the board measures 130 × 84 mm. the mechanical study retains a 10.5 mm cutout at (111, 20) mm and a nominal 32 mm clear diameter around it. the four-layer stack uses two internal ground planes. the board thickness in the drawing is 1.6 mm. the holes and planes are not electrical connections to the socket.
- the [native build](build.log) and type check passed. [connectivity](review/connectivity.json) records 362 routed connections across 83 nets and 464 named terminals. no native error elements remain. the [compiled board](dist/cart/circuit.json) uses direct port pairs. count distinct connectivity keys, not just named net objects.
- the [independent layout check](review/drc.json) and [reopened check](review/reopen.json) found no violations or unconnected items under the saved rules. these are physical checks on a board translated from the same design. there is no independent schematic parity check.
- [readback](review/readback.json) parsed nine gerber layers and both drill files. it checked 294 through vias, four plated slots and three unplated holes. it matched all 417 paste apertures to the bench placements. the drill reader warns about the position of the `G90` statement. it recovered the expected drill locations and diameters. check the factory preview before relying on this interpretation.
- the [assembly drawing](review/assembly.png) overlays nominal bodies on the plotted top side. it shows omissions in coral. it does not show a physical prototype. dimensions in [the envelope check](envelopes.py) are nominal and exclude tolerance, tool access, solder and cable insertion studies.

## assembly boundary

use [bench-bom.csv](review/bench-bom.csv) and [bench-cpl.csv](review/bench-cpl.csv) together for review only. the pair covers 103 placements and 41 catalog codes. [omit.csv](review/omit.csv) lists the seven sites without paste or placement:

| site | why it stays open |
|---|---|
| `J2`, `F1` | no pack connection. `F1` is an open allocation, not a selected or qualified fuse. |
| `Q2` | no active charge permission. `U3` remains on the board for power-path evaluation. |
| `U5` | selected YTL switch. no factory approval of pin 1, the pressure port or reflow. |
| `U6`, `U8`, `L2` | omit the converter, electronic breaker and power inductor. no cartridge power. |

24 test sites and the two `X1` wiring lands are bare copper features, not machine placements. [terminals.csv](review/terminals.csv) includes both fitted and omitted sites. the archived [r1 allocation](core-bom.csv) is not an order file. [inventory.json](inventory.json) contains dated observations, not reservations. the full source still includes the original YTL `C49230424`.

### design checks still open

1. **battery and charging.** check the exact pack, harness, temperature curve, current rating, cutoff and fuse coordination. the bare thermistor path failed the earlier temperature-limit check. `U18` on the board is not proof of cell temperature. check independent charge and discharge interruption, sensor detachment and the hot/cold limits before revising this hold.
2. **load faults.** `U6` can retry. upstream protection does not guarantee output-short detection. the storage logic cannot capture a fault which never reaches it. `BUCK_PG` and `BRK_PG` are diagnostic inputs. the design needs an independently tested output fault detector and a retained stop before any heater release. check regulator compensation and dropout, narrow trace sections, vias, heating, decay, contact faults and current limits with inert loads only. do not assume that installing the omitted parts finishes the circuit.
3. **unintended operation.** the external plug-absence contact is absent. `CABLE_FREE` defaults low. neither the VBUS veto nor a probe contact detects an unpowered plug on its own. the two stop chains share inputs. their clock, timing, supply failures and common faults still require verification. even the ideal logic accepts two distinct false edges.
4. **usb and controller.** check port current authorization, startup, suspend, boot recovery, programming, pin aliases, firmware states and signal quality. this revision includes no firmware, enumeration, impedance or live tests. the `CH32X035G8R6` follows the current r1 decision, not the archived game-controller concept.
5. **factory and fit.** compare actual bodies, especially `J1`, and pin 1 orientations to the reels and drawings. check the board stack, hole tolerances, slots, assembly rails, process and stencil. the connector shell intentionally overhangs the edge. qualify the 510 spring force, insulation and pressure seal without power. leave the YTL factory inquiry until order preparation. no supplier contact or orders.

## design and process notes

`netlist.py` sets positions, pins, test points and omissions. `lands.json` holds local pad geometries. `sources.json` identifies the library and maker inputs. `route.py` and `route.c` route the exterior layers and reserve the socket. `cart.board.tsx` emits the physical components and paths. its native view is **not** a manufacturing export. `review.py` checks each compiled electrical group and adds manufacturing geometry, including the ground planes, U5 annulus and port, U8 corner lands, paste windows, courtyards and silk. use the reviewed transformation, not a default native gerber export. the local footprint library supports inspection, not independent manufacturer approval.

`review/placement-kicad.csv` contains raw footprint datums, not the pick list. `assembly.py` uses body centers for the [placement convention](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) and groups parts for the [bom convention](https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly). the origin is the top left of the board. y is negative down in the placement file and positive down in `board.json`. angles are counterclockwise relative to the stored package, not calibrated to jlcpcb reel zero. the `J1` pickup center is provisional.

### logic tests

[logic.py](logic.py) reads the gate connections and runs [16 sequences](review/logic.csv) with normal outputs and each final enable stuck high. tokens: `A` arm, `K` rearm, `D` draw, `F` shared stop, `H` hot, `C` cold, `U` cable, `R` reset, `Q` charge request. this checks ideal logic states only. it assumes fault detection. it does not model comparator timing, startup, metastability, output power, charge or analog behavior.

### warnings and rebuild

`review/connectivity.json` lists native warnings. they include generic component metadata, no standalone schematic sheet, one native courtyard omission for the usb shell, and offline supplier lookup warnings. the [separate linter](lint.txt) reports its own subset. neither check establishes electrical safety. review the [hold register](holds.csv) before drawing any release conclusion.

run `bash verify.sh --reroute` in a disposable copy to regenerate routes and checks. omit `--reroute` to use the saved paths. use the pinned bun lock, a populated offline cache, `bwrap`, `uv`, the KiCad 10 CLI, system `pcbnew`, and the packages in `verify.sh`. the clean rerun matched the board, route file, assembly lists, terminal table and decoded film primitives. timestamps, identifiers, draw order and antialiasing may differ. run `sha256sum -c SHA256SUMS` **before** regenerating anything.
