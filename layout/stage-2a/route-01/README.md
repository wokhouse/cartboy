# 2a · route 01

**review only. do not order, build or power this board. keep the cell and heater disconnected.** the controller can leave the output on. the charging circuit has no independent feed switch.

[open the project](Minimum.kicad_pro) · [board](Minimum.kicad_pcb) · [schematic](Minimum.kicad_sch) · [schematic pdf](Minimum.pdf) · [measurements](measurements.json) · [fault checks](controls.py)

[![component face, front and rear copper at the same scale](view.png)](view.png)

[front](F.png) · [both inner planes](In1.png) · [rear viewed from the front](B.png) · [unrouted reference](../baseline-01/README.md)

## what the copper connects

the [45 parts](../../../bom/stage-2a/minimum-02/parts.csv) and nine bare contacts retain their [original connections](../../../bom/stage-2a/minimum-02/terminals.csv). the outline is 36 × 40 mm. `C10` moves 0.70 mm right to align with the charger input and clear the current-setting traces. `RN3` turns 180° so the indicator outputs face the led. these are the only placement changes.

- the front carries the load from `J2.POS` to `U1`, then through `L1` to `P1` (`P+`). no layer change carries that positive load path. the separate battery branch on the rear connects the charger. `P2` (`P-`) has three ground vias.
- the output sense branch starts at the `C2` end of the filter bank. the switch node runs 1.722 mm from `U1.5` to `L1.1`. the nearest front copper on `/fb` is 0.444 mm away. this distance does not establish stability.
- the inner layers contain ground planes, not signal routes. both cover the full nominal rectangles of `U1`, `U5`, `U6`, `L1` and `L2`. no rear copper crosses either inductor rectangle. the charger uses lateral ground connections from its exposed pad, not holes through that pad.
- the design has 557 trace segments and 121 through vias, including 58 ground vias. each via has a 0.60 mm outer diameter and 0.30 mm drill. the four plated shell slots are separate.

the copper check removes one ground connection through the board at a time. it leaves the surface copper intact. ten additional ground vias reduce the number of surface pads dependent on one such connection from 29 to 16. the 13 improved pads include the battery and usb divider returns and both charge-setting resistors. [measurements](measurements.json) lists the individual pads. this check does not cover a broken shared trace, a joint, a failed chip or the current capacity of the remaining connection.

## what a clean route cannot fix

[the control tests](controls.py) use the [host model](../../../bom/stage-2a/minimum-02/control.py) and the actual terminal groups. they reproduce failures, not physical test results. these functions need attention before a build, in this order:

1. **stop load current without the controller.** `U3.17` drives `U1.1` directly. if the controller stalls during a draw, the last command can stay high. a separate stuck-input test still had enable high after 2,000 additional 10 ms samples. the sensor model's normal timeout cannot stop a stuck signal. the first hardware priority is a normally off series disconnect with an independent deadline and a maintained fault stop. include downstream short detection. a fuse alone cannot stop a normal-current draw that lasts too long. a switch upstream of the converter cannot isolate the charged output bank. the two nominal capacitors store about 91 µJ at the modeled high corner, before any continuing supply. this is not a safety limit.
2. **make plug occupancy a hardware veto.** a healthy `SW2` stops the modeled draw. one contact stuck closed with a dead plug leaves `EN` high. a switch that only reports to `U3` cannot interrupt a stalled output. use physical exclusion or an independent contact that removes permission before intrusion. a second input on the same jammed lever cannot cover that failure. withdrawal must not restart a draw.
3. **stop charging independently.** `J1` feeds `U5.10` directly. grounding `U5.4` defeats the normal disable command. retain the charger enable and require a separate default-off input disconnect with independent source and temperature checks. preserve startup with a depleted pack. check actual cell current with each stop defeated separately. [the thermal screen](../../../bom/stage-2a/prepcb-03/README.md) rejects the bare temperature input as the only protection for this pack family. the [normal model](../../../bom/stage-2a/minimum-02/DESIGN_SPEC.md) assumes a controlled source and one nominal temperature.
4. **limit wrong output and prevent restart.** losing selector `A` changes low `11` to middle `01`. at 1.40 Ω and 20 mΩ loop loss, modeled power rises from 3.16 W to 4.51 W. `00` selects high, not off. measure actual output independently of the selector. the host accepts a new draw after idle without an explicit unlock. lock at boot, require a fresh action, and keep a severe trip inhibited through power loss. neither a controller reset nor a retrying current limiter suffices.

the pack protector, lead fuse coordination, reverse paths, usb transients, unpowered inputs, thermal contact and local hot spots remain open. the [outcome matrix](../../../bom/stage-2a/requirements-01/matrix.csv) defines the acceptance tests. no additional parts, preheat, game interface circuit or firmware image form part of this route. there is no evidence of commercial safety parity.

## physical limits

- minimum different-net copper gap: 0.200 mm. minimum nominal copper setback from the edge: 0.5005 mm. the smallest via bore to front mask opening gap is 0.180 mm. these values exclude tolerances.
- `U4` has a 0.225 mm gap between the air bore and its own ring. this is less than the general 0.25 mm hole clearance setting despite a clean rule report. check the sensor drawing and process before accepting this pattern. do not change the ring to satisfy a generic rule. the `TM` pin, pressure path, cover travel and actual `J2` cavity polarity remain provisional.
- the [strip calculation](check_films.py) uses `R = ρL/(wt)` with 35 µm assumed copper and `ρ = 1.724e-8 Ω·m`. the three positive path sections total 13.08 mΩ in that approximation. it includes in-pad segments and omits current spreading, the return, joints and components. do not add it twice to the [existing loss budgets](../../../bom/stage-2a/minimum-01/DESIGN_SPEC.md).
- the plotted widths immediately outside `U1` are 0.739 mm at input and ground, and 0.380 mm at the switch. the 0.20 mm input centerline ends inside wider copper. at 2.323 A, the IPC-2221 external strip equation gives 46.1 K rise for a continuous 0.38 mm strip at 35 µm. at 70 µm it gives 14.7 K. neither describes the short flared exit or predicts board temperature. the stack, finished widths, plating, current waveforms and temperatures need separate evidence.

layout references: [source index](../../../bom/stage-2a/minimum-02/evidence/sources.csv), TI `SLVSEF9I` pp. 22–23, `SLVS696D` p. 17 and `SLUSF65B` p. 23. the package bodies illustrate placement only. the project suppresses paste and machine placement. no factory files or independent sign-off accompany this study.

## repeat the checks

keep the local libraries and `Shapes/` with the project. from the repository root, use KiCad 10 with `pcbnew`, `uv` with cached `shapely==2.2.0`, and the original model dependencies.

```sh
(cd layout/stage-2a/route-01 && sha256sum --strict --quiet -c SHA256SUMS)
env -u PYTHONPATH /usr/bin/python3 -B layout/stage-2a/route-01/verify.py
bash bom/stage-2a/minimum-02/verify.sh
```

the [checker](verify.py) uses a temporary copy. it checks the saved board, enables all skipped rule categories, then refills and reopens the copy. KiCad 10.0.6 reports zero rule findings, open connections or schematic differences. [the copper check](check_films.py) subtracts drill openings from the plots and joins plated layers. it matches 201 numbered pads in 55 groups, including 14 isolated pins. the four unnumbered mechanical lands stay isolated. a cut in the pack feed and a bridge across the configuration pins both fail as expected. the last command replays the original simulation without copper parasitics.
