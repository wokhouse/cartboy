# 08E / standalone controller / routed checkpoint

Use this layout for review and further edits. Do not order, build or power it. Keep the battery and heater disconnected.

[KiCad project](Minimum.kicad_pro) · [board](Minimum.kicad_pcb) · [schematic](Minimum.kicad_sch) · [drawing](Minimum.pdf) · [site index](locator.csv) · [drawing sources](sources.md) · [measurements](measurements.json)

[![component side, USB at the bottom](face.png)](face.png)

## Floor plan

The board measures 50 × 44 × 1.6 mm with 1.6 mm corner radii. One assembly face does not mean one copper layer. All 65 fitted sites face up. The nine bare contacts have no paste. The component models illustrate orientation, not mechanical tolerances.

[![floor plan by function](floorplan.png)](floorplan.png)

- The top edge carries the pack feed, the regulated output and the two bare wire pads. The current path stays on the front. The feedback pickup also stays on the front, away from the logic inductor.
- `P2` returns through `R32`, not directly to ground. The sense branches leave the inner edges of the two shunt lands. The ground side has four plated connections to the planes. The board still needs a ground-offset and current-sharing check.
- `U4` sits below the output contacts. The shunt and sensor bodies have 8.28 mm between them. This distance does not qualify thermal isolation, the seal or the pressure path.
- The left edge holds the logic supply and charger. The button and indicator sit below the controller. The seven service pads run beside it. `TP02` monitors the rail. It is not an input supply.
- The right side holds the stop and temperature circuits. The lower right has space for changes, not an installed cold cutoff.

## Copper and separation

[![outer routes and two internal ground fills](layers.png)](layers.png)

The two inner layers each have one connected ground surface. Each covers 90.316% of the outline area after drilling. Both cover the projected bodies of `U1`, `U5`, `U6`, `U7`, `L1` and `L2`. The 213 through vias include 73 on ground. These planes do not make every ground connection redundant. The [return counts](measurements.json) include 58 lands with one local plated connection.

The closest nominal bodies are `C11/U13` at 0.825 mm. Including the copper pads gives a minimum of 0.690 mm at `C5/U2`. The closest placement boundaries are `J1/R9` at 0.050 mm. These boundaries include extra space around the parts. They are not the body gap.

The [assembly spacing guide](https://jlcpcb.com/help/article/minimum-spacing-for-smd-components) gives 1 mm or 40 mil for many QFN pairs. The check uses 1.016 mm as a conservative proxy around four leadless packages. It measures body and pad boxes together. The minimum is 1.045 mm at `U5/C11` and `U5/C12`. This is a nominal screen, not a tolerance analysis.

## Economic assembly is the target, not an approval

The intended job uses the [standard four-layer option](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), green mask and a lead-free finish. The board has no rear placements or rear paste. Front paste has 337 openings. The front-to-back shell slots on `J1` need a solder process decision. Front paste covers the twelve tails, not the four slots.

The [lean 08 study](../../../bom/stage-2a/lean-08/DESIGN_SPEC.md) remains the model input. The [contract](contract.py) applies one part substitution to its 65 sites. Do not use the old switch footprint, pin numbers or pricing for this board.

- `U14`: [TPS22917DBVR / C2681320](https://jlcpcb.com/partdetail/C2681320) replaces the Standard-only `TPS22916CYFPR`. The DBV package has six leads instead of four balls. Pin 1 takes USB power. Pin 2 goes to ground. Pin 3 takes `feed`. Pin 4 stays open. Pins 5 and 6 connect to `vinchg` for output discharge. The active-high switch retains separate feed interruption. Recheck voltage drop, reverse current, startup surge, decay and actual cell current. The original model does not qualify this part.
- `U4`: the [archived listing](../../../bom/stage-2a/lean-08/pricing.csv) says wave soldering. The board assumes surface mount. Check the reel, process, ring stencil and test pin before ordering. The bore-to-ring distance is 0.225 mm, below the earlier 0.25 mm project screen. The hole is not an electrical lead.
- `U1.4–6` and `U5.1–10`: the maker examples use 0.20 mm copper. This trial uses 0.25 mm copper and separate 0.20 mm paste openings. The [fabrication table](https://jlcpcb.com/capabilities/pcb-capabilities) gives a 0.25 mm minimum pad and a 0.15 mm gap. `U5` has exactly 0.15 mm at 0.40 mm pitch. There is no nominal margin. Keep the [local rule](Minimum.kicad_dru) with the project. It applies only between `U5` pads. Other nets retain 0.16 mm clearance. Obtain process acceptance for the copper, mask and stencil together.

The [35-code price screen](../../../bom/stage-2a/lean-08/pricing.csv) dates from December 18–19, 2026. Only `U14` has a new lookup. At 13:59 PT on December 19, both stock readings gave 25,925. Search and detail agreed on all [price tiers](u14-tiers.csv). The part page listed Economic and Standard. Five placements require five pieces in this model, with zero recorded loss. Replacing the old $2.7685 line with five at $0.3652 gives $11.22332 per board for electronics. This is not a quote, stock reservation or recheck of the other codes. It excludes board, assembly, inspection, freight and tax.

## Check the saved project

Run `bash layout/stage-2a/lean-08/verify.sh` from the repository root. It needs KiCad 10 with system Python bindings and `uv` with cached `shapely==2.2.0`. The checks use disposable copies. They compare the saved board with a new fill, including copper after drilling. The [plot reader](films.py) adapts the 03c reader to this revision. The [surface check](surface.py) measures the trial lands and spacing.

The schematic and board match at 343 numbered terminals. There are 69 routed nets and 14 isolated pins. Two additional unnumbered anchors on `J2` stay separate. A simulated cut at `P2` produces an open. A copper bridge across `R32` produces a short. The checks distinguish both from the saved board.

The [original risk register](../../../bom/stage-2a/lean-08/risks.csv) still applies by function. First check cold shutdown after normal charge starts, with `CE_N` grounded or the cold detector open. Also bound short-circuit energy through decay and the independent timeout with a stalled controller. Thin package exits, harness polarity, protection, inlet limits and sensor operation still need evidence. The schematic and layout do not implement preheat, game hardware or a cover switch. No order files or release accompany this checkpoint.