# route 02 · usb power sense

**review only. do not build or power this board.** keep the battery and heater disconnected. the circuit has no independent load cutoff.

[editable project](Minimum.kicad_pro) · [schematic](Minimum.pdf) · [board](Minimum.kicad_pcb) · [component index](parts.png) · [front view](face.png) · [parts](../../../bom/stage-2a/minimum-03/parts.csv)

[![component map with the usb sense resistors and bare output pads](map.png)](map.png)

## where to look

`R7` and `R8` above the usb-c inlet feed the bus voltage to `U3`. the two configuration pins also go to `U3`. the [controller simulation](../../../bom/stage-2a/minimum-03/DESIGN_SPEC.md) stops an active draw before permitting charge. it also blocks heating when a powered cable stays connected after charging ends. a passive cable with no electrical indication can look like an empty port.

`SW1` selects the level at idle. `P1` (`OUT+`) and `P2` (`OUT-`) are bare solder pads, not fitted loads. the middle row contains seven service pads. `3V3` monitors the rail. it is not a power input. `PACK` identifies the connector, not its pin order.

## change from the [labeled baseline](../route-01-labels/README.md)

this revision omits `SW2`, its mounting lands, the `PORT` label, its two nets and their 34 segments and six vias. the [comparison](delta.py) checks the surviving tracks, vias, pad positions and front labels. the board keeps the 36 × 40 mm outline and four layers. it has 44 parts and nine bare contacts. `Base45` is the inherited library name, not the part count. the 3d bodies show placement only. the project has no paste or machine placement output.

## repeat the review

keep the local libraries and `Shapes/` with the project. from the repository root use KiCad 10, system `pcbnew`, `uv` with cached `shapely==2.2.0` and the model dependencies.

```sh
bash bom/stage-2a/minimum-03/verify.sh
env -u PYTHONPATH /usr/bin/python3 -B layout/stage-2a/route-02/verify.py
```

[verification](verify.py) checks the saved project and a temporary copy with the skipped rule categories enabled. it compares the plots before and after a plane refill. the [copper check](check_films.py) matches the numbered schematic pins to [199 terminals](../../../bom/stage-2a/minimum-03/terminals.csv) in 56 groups, including 17 singletons. two unnumbered mechanical lands stay isolated. [measurements](measurements.json) describe this trial geometry only.

## what still blocks a build

[the fault checks](controls.py) reproduce problems. they do not certify the hardware. `U3.17` still drives `U1.1` directly. a stalled controller can hold enable high despite usb power. an independent cutoff must stop the output and prevent a held request from restarting it. `U5.10` connects directly to the inlet. a short to ground on `U5.4` defeats the charge disable command.

measure actual load current and cell current separately before claiming there is no overlap. the [earlier review](../route-01/README.md) still applies to thermal limits, shorts, wrong output levels, restart, unpowered inputs, pack wiring and pressure sensing. no physical tests or production firmware form part of this revision.
