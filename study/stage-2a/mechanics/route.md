# route 03c · dry access check

[board](../../../layout/stage-2a/route-03/README.md) · [drawing and trial assumptions](README.md) · [overlay checker](board_fit.py)

**no fit approval.** the board is a separate fixture zone. distances in mm from its upper left, x right, y down, as viewed from the component side. the board spans 46 × 40 with a 1.6 thickness setting. the header at (5.25, 4.15) exits left. the USB footprint origin is (13, 36.85), not the plug face. reserve the approach outside the y=40 edge. `P1/P2` are at (35.40, 2.15) and (39.55, 2.15). keep the external socket on its own panel, not on the PCB. do not assume a common enclosure height.

| trial envelope | route 03 at `93fb58a` | route 03b and 03c |
|---|---:|---:|
| 12 × 12 vertical JST tool to `L2` courtyard | −1.225 | +0.225 |
| 9 × 8 installed plug projection to `L2` courtyard | +0.275 | +1.725 |
| 5 × 5 lid tool to `C9` courtyard | −0.865 | +0.235 |
| lid tool to closest front legend | −0.401 | +1.368 |
| rear 5 × 5 tool to via lands | −1.490 | +0.100 |
| rear tool to back trace bounding boxes | −0.100 | +0.150 |

these are signed separations of conservative rectangular projections along the best separating axis. a negative value flags overlapping boxes, not measured penetration. the model assumes a lid opening at (33.2, 12.44) and reads the non-plated Ø0.50 board bore at (33.2, 11.26). a different lid offset invalidates the trial. the rear land still needs drilling, registration and leak qualification. even one 0.10 mm shift consumes the via clearance. vertical wire insertion, tool sweep, mating grip, force and tip alignment remain unmeasured.

the screwless fixture needs independent support. a simultaneous row of Ø2 probe tools on 2.00 pitch has **zero** nominal gap. use sequential probing in the study. a trial Ø1.6 body would allow 0.40 between barrels and 0.535 to other component courtyards; neither result guarantees tip contact on the smaller pads. no paired housing or lead has been qualified.

```sh
cd study/stage-2a/mechanics
python3 -B check.py --repo ../../.. --board 46 40 1.6 3.3 0.5
env -u PYTHONPATH /usr/bin/python3 -B board_fit.py
```

the first calculation uses a **trial** 3.3 front, 0.5 rear, and nominal outline. its 48 × 42 × 14.9 core excludes projections and cable sweep. replace all five inputs with toleranced maxima before relying on the result. the second command uses the actual native board for the horizontal projections. the earlier `audit/parts.csv` in [captures](captures.md) predates the `R18` value change. the J2, leads, sensor and package dimensions are unchanged.