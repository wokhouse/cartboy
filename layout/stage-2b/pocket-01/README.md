# Pocket · 2b.01 · standalone game board

[KiCad project](Pocket.kicad_pro) · [Board](Pocket.kicad_pcb) · [Schematic](Pocket.pdf) · [Front](face.png) · [Back](back.png) · [Parts](parts.csv) · [Pins](pins.csv) · [Display cable](display.csv)

**Review only.** Do not order, assemble or power the board. Leave the serial pads open. This board has no charger, cell protection or connection to the other board.

[![Pocket with an illustrative external screen and ribbon](preview.png)](preview.png)

The angled view adds the external display and an illustrative ribbon to a temporary copy. The [front](face.png) and [back](back.png) show the editable board itself. All 54 fitted sites have local 3D models. Keep `Shapes/`, both library tables, the `.pretty` folders, `Pocket.kicad_sym` and the four sheets with the project.

## Layout

- 96 × 136 mm, 6 mm corner radius. The four outer holes take the board supports. The four upper inner holes follow the `Adafruit 3787` EYESPI mounting pattern in [sources.csv](sources.csv). Check card access, hardware height, connector direction and the 50 mm flex on a physical mock-up. The rendering does not check those fits.
- All parts face the player. The display plugs into `J2`. `J1` is the protected supply input, pin 1 positive. `SW1` switches regulator enable. `J3` takes the floating speaker pair. Neither speaker lead is ground. The speaker, supply and harness are external and not shown.
- `SW2–5` are up, down, left and right. `SW6/7` are A and B. `SW8/9` are Select and Start. Along the lower row, left to right: ground, 3.3 V sense, clock, data, reset, boot. Do not feed the sense pad. The separate pair on the left reserves TX and RX.
- The outer layers carry tracks. The project uses the same 0.25 mm hole clearance as the saved fills. `In1.Cu` is ground and `In2.Cu` is 3.3 V. See [measurements](measurements.json) and the [schematic handoff](../../../schematic/stage-2b/pocket-01/README.md) for electrical limits and open checks. The local switch footprint moves five strokes off the edge to the fabrication drawing. It retains the original lands.

## Replay

Run `bash layout/stage-2b/pocket-01/verify.sh` from the checkout. Use KiCad 10.0.6 with standard footprint libraries, `/usr/bin/python3` with `pcbnew`, and `uv` with `shapely==2.2.0` cached. No hardware or network access is necessary.

The replay checks the schematic, the saved board and a new fill in scratch. It compares 237 numbered terminals with 264 physical lands, checks the placement list and joins the four copper plots through the plated holes. It also checks the 256 key combinations and rejects a cut and a bridge in memory. These checks do not prove assembly tolerances, power integrity, firmware operation or game compatibility.

To repeat the board render in a disposable copy, run:

```sh
kicad-cli pcb render --side top --width 1680 --height 2352 --zoom 0.92 --quality high \
    --light-top 0.56 --light-side 0.38 --light-camera 0.15 --light-side-elevation 43 \
    --background transparent -o front.png Pocket.kicad_pcb
```

## Model sources

`Shapes/` includes unmodified [KiCad 10.0.5 library models](https://gitlab.com/kicad/libraries/kicad-packages3D/-/tree/10.0.5) for the slide switch, capacitors, resistors, crystal, flex header and speaker connector. See the [library license](Shapes/LICENSE.md). The button and array use this project's existing `XKB_TS1187A` and `Array_TC164` previews. The chips, inductors and supply connector use simplified package bodies. These shapes illustrate locations. Do not use them as production dimensions.
