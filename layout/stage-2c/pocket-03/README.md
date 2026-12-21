# pocket 2c.03 · the screen sets the width

[print at 100%](scale.pdf) · [open in KiCad](Pocket.kicad_pro) · [board](Pocket.kicad_pcb) · [STEP](Pocket-2c03-review.step) · [find a part](locator.svg) · [control coordinates](access.csv)

**the 34.50 × 56.73 mm board fits the parts on two faces.** the 37.50 × 61.67 mm face is a size guide, not a case design. both use the original 90:148 proportions.[5]

check the 50 mm bar on the print. try a diagonal, both action buttons and both menu keys together. keep the battery and heater disconnected. no routes, order files or build approval.

[![front controls and rear access](fit.png)](fit.svg)

## controls

measure from the top left of the board, not the case. y increases downward. the [table](access.csv) gives x from each face. the rear drawing mirrors x only.

- front: 14.4 mm cross, 5.2 mm arms and 4.65 mm from pivot to switch. the two 6.6 mm caps sit 8.88 mm apart on center.
- left: select above start, 8.25 mm apart. both press inward. the lower cap space clears a 17 mm wide usb plug guide by 3.45 mm.
- rear: boot above reset. from behind, both centers sit 3.55 mm from the left. measure 11.05 and 18.15 mm from the top. use two separate 1.2 mm case openings, no caps or board holes. a 0.8 mm tool has 0.20 mm radial play. check access to both at once with the rear carrier in place.
- right: the card and game slide guides have 0.65 mm between them. check card removal with the slide at each stop. the slide controls the game only.

[![two board faces and left edge](boards.png)](boards.svg)

`SW2–7` and `SW10–11` use top actuators. `SW8–9` use side actuators. the two [local footprints](Button_Switch_SMD.pretty/) adapt KiCad’s B3U patterns under the [library license](LICENSE.md). they follow the bossless drawings on pages 2–3: terminal 1 on the right, 0.8 × 1.7 mm lands, 3.4 mm pitch. the side legend omits the tip beyond the edge.[1]

[parts](parts.csv) · [assembly catalog checks](switches.json) for `B3U-1000P` and `B3U-3000P`. check the two-face process separately.[2][3]

allow 0.35 mm top and 0.40 mm side pretravel for this check.[1]

the side tips start 0.30 mm outside the board. a full pretravel can put them 0.10 mm inside. the access check extends to 0.40 mm inside for a further 0.30 mm shift. check return, stops and plunger guidance. for diagonal presses the model assumes a fixed pivot, 4.3 mm rim height and 0.12 mm play per axis. the 0.49 mm allowance leaves 0.215 mm to the clearance box of `RN1`. with 0.20 mm radial play the action pair clears `RN103` by 0.305 mm. test feel, yaw and simultaneous presses separately.

## panel and rear space

- center the 31.52 × 33.72 mm panel 4.60 mm below the top. the side strips each measure 1.49 mm. a trial 3.25 mm seat clears `C102` by 0.75 mm. rotate the panel 180° for one return over the top. the firmware must rotate the image. use page 6 for the offset of the active area.[4]
- the rear socket opens north. the fingers face the board. pin 1 sits at x = 10.00 in front coordinates. **hold `J2`:** the drawing specifies 0.30 mm fingers. the connector recommends 0.35 ± 0.03 mm for printed flex, not the flat-cable row. the nominal width misses by 0.02 mm. check a sample and the 3.5 mm exposed length before fixing the socket.[4][6]
- the tail measures 27.95 ± 0.30 mm flat.[4]
- the [trial section calculation](measure.py) uses two 1.5 mm quarter turns, a 0.25 mm tangent setback, 0.85 mm entry height and 3.5 mm insertion. it needs 27.527 mm. varying seat height by ±0.20 mm and tail length independently gives −0.077 to +0.923 mm slack. check the actual shoulder, unstressed bends, full insertion and latch access. do not force the ribbon.
- the 26 × 33 mm pack space and 30 × 20 mm speaker space sit on a separate level. both overlap `J4` in projection. a trial 5 mm lift from the rear leaves 1.79 mm above its model. check the plug at `J102`, insulation, heat, growth and wire bends. seat the ribbon before the tray. the speaker edge sits 6.65 mm from the `J3` origin. that is not a cable path. the reference speaker has about 10 mm of wire.[7]
- the former pack cannot fit. `LPHD7725030` is a size lead only: 25 × 30 × 7.7 mm, 450 mAh, 15C. that leaves 1 × 3 mm total in plan before protection and leads.[8]
- the smaller `LPHD5523024` gives 3.6 A by label, below the [3.723 A scenario](../../../schematic/stage-2c/pocket-01/review.md). neither listing qualifies a finished pack. require the [keyed three-wire assembly](../../../study/stage-2a/mechanics/README.md), protection, thermistor, polarity, charge limit and loaded voltage. no cell selection.[9]
- keep the cartridge and socket behind the board on a separate carrier. the guide for `P101/P102` clears the pressure area by only 0.15 mm. keep both leads away from the ribbon. the opposite vent at `(32.25, 2.26)` must stay open. check seal, light pipe, carrier depth and pinhole reach together. remove the screen and speaker for internal probe access as necessary.

## checks and files

[measurements](measures.json) · [positions](groups.csv) · [groups](dimensions.csv) · [subgroups](cells.csv) · [edge distances](setbacks.csv) · [local pairs](pairs.csv) · [net spans](spans.csv) · [angle](angle.png)

- 63 front and 55 rear parts, plus 17 bare contacts. enter any of the 13 groups to move its parts. `Face-study` and `Rear-study` show guides, not keepouts. the [STEP file](Pocket-2c03-review.step) contains the board and 118 illustrative models only. its origin is the upper left, with negative y down. the models span x = −0.50 to 35.18 mm. allow for the projecting switches and port.
- [game keys](Keys.kicad_sch) and [recovery keys](USB.kicad_sch) preserve all 544 terminal assignments from [2c.02](../pocket-02/README.md). ten switches now have two lands instead of four. expect 557 numbered lands and 421 missing connections. no tracks, vias or zones. the checks exercise 1,024 ideal key combinations, not firmware or switch bounce.
- the nearest component bodies or lands on one face have 0.57 mm between them. 20 model boxes enter the 2.5 mm edge band. check assembly rails and overhangs. the two inherited [local exceptions](Pocket.kicad_dru) cover only `J4` and `U105`. removing each recreates two and eight violations respectively.
- 58 of 60 local spans match the previous placement. the two card capacitor spans grew by 0.435 and 0.245 mm. review the 29.94 mm output span and 33.18 mm pressure signal near switching nodes. these gaps do not measure trace lengths. keep the [shared rail, charge and shutdown holds](../../../schematic/stage-2c/pocket-01/review.md) open before routing.

run `MEASURE_STEP=1 bash layout/stage-2c/pocket-03/verify.sh` from the checkout. it uses a scratch copy, KiCad 10, the bridge interpreter, Pillow, `rsvg-convert` and offline `uv` packages. the script checks the native views and reproduces the drawings. use `bash renders.sh` in a disposable copy only to replace the native rasters.

## Sources

[1] https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf
[2] https://jlcpcb.com/partdetail/OmronElectronics-B3U1000P/C231329
[3] https://jlcpcb.com/partdetail/B3U-3000P/C963349
[4] https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf
[5] https://www.nintendo.com/en-gb/Hardware/Nintendo-History/Game-Boy/Game-Boy-627031.html
[6] https://datasheet.lcsc.com/datasheet/pdf/b87be22e0cecc59ab77d96f3dce601d5.pdf?productCode=C597981
[7] https://www.adafruit.com/product/4227
[8] https://www.lipolbattery.com/15C-LiPo-Battery.html
[9] https://www.lipolbattery.com/20C-LiPo-Battery.html
