# pocket 2c.02 · placement review

[Open the project](Pocket.kicad_pro) · [Board](Pocket.kicad_pcb) · [Group map](placement.svg) · [Find a part](locator.svg) · [Front and rear](fit.png) · [Angled view](angle.png)

**The 94 × 132 mm rectangle is a work area, not a case size.** Choose the controls and the cartridge position before shrinking it. Keep the battery and heater disconnected. No routes, order files or power approval.

[![13 groups on the front](placement.png)](placement.svg)

## What to move

Open `Pocket.kicad_pro` in KiCad 10. Hide the connection lines for a clear view. Use `Blocks` for names, `Face-study` for clearance sketches and `Rear-study` for the battery and vent. Enter a group to move a smaller group. The rear sketch on the board uses front coordinates. The [paired view](fit.png) flips the rear around the vertical axis.

The board has 13 movable groups and 13 nested groups. The [positions](groups.csv) give each reference once, in mm from the upper left. Positive y points down. The [group sizes](dimensions.csv) span model bodies and pads, including gaps. The [smaller spans](cells.csv) separate the switch, ribbon, card, keys, sensor, indicator and service rows. Do not add the rectangles together.

- Start with `04`. The key field spans 78.50 × 28.60 mm in this trial. Move the cross, action pair and menu pair separately. The cap circles mark trial space, not travel or thumb reach.
- Keep `01` near the ribbon in `02`. The game core spans 20.25 × 12.14 mm. `J2` faces the panel. `J5` needs right-edge access. The two shared signals pass through `R6/R7`. Shorten the card branch before tightening the core. The straight lines from `U1` to five panel data pins meet `R7`, `C10` or `C17`. Leave space for those signals to exit.
- Keep `06` at the left edge. `D1` sits by `J4`. Keep the data path to `U1` clear and the charger near the port. `RN111` also serves the pack measurement. Do not move it on the strength of the port connections alone.
- Move `SW1` with the game supply, not the keys. This is the only change to the initial group assignments. Moving it up the left edge cut the `SW1.2` to `U2.12` span from 78.13 to 24.69 mm. The straight line now meets `J102`. Leave a path around the connector. The switch controls the game only.
- Keep the battery input between the converters. Preserve the local banks in `03`, `08` and `12`. Keep `12` near the external lead exit. The straight pressure line crosses `C20`, `C22` and `R17` in projection. Give it a path away from switching nodes. `RN109` shares the feedback and pressure functions. `RN103` serves the light and the pulse clamp.
- Keep `10` between the processors. Both sets of service pads sit together for access. The `CLK` span is 47.07 mm. Try moving `13c` closer to `U103` if the fixture permits. Keep both rows, boot and reset accessible. This placement does not implement the usb updater.
- Rotate the audio group with the speaker. Avoid the sensor and battery when choosing the speaker cavity. Keep the rear clear for the tray and pressure opening. Try rear service pads only outside those areas. This study places all parts on the front.

[![Mechanical spaces on the front and rear](fit.png)](fit.png)

## What the dashed spaces mean

The models mark trial positions, not installed clearances. The board has no socket hole. The circles above it represent a separate panel in plan view. The `16 / 26 / 32 mm` diameters mark the flange, rear allowance and tool approach.[3]

The cartridge reference measures 10.5 × 61.9 mm across and along its axis.[4]

Check the seal, nut, separate air paths, lead bends and withdrawal before fixing the panel. The board bore sits at `(18, 5.41)` mm. The front rectangle covers both the nominal sensor center and the bore projection. It leaves 0.865 mm to the clearance box of `C109`. Check the actual lid opening. Keep the path above `D101` free for a light pipe.

The panel outline measures 31.52 × 33.72 mm. The ribbon width is 15.5 mm.[2]

The panel projection leaves 1.145 mm to the clearance box of `P102`. Moving the panel left would use that gap. The ribbon rectangle reaches the connector mouth. It does not prove the bend, latch clearance, exposed contact face or engagement. Check the panel supply limit, ribbon and backlight polarity before routing.[2]

The speaker reference measures 30 × 20 mm in plan. It has about 10 mm of cable.[1]

The speaker box leaves 2.455 mm to the `J3` clearance box. Check the exit, plug height and cable bend together. The rear tray uses a 33 × 90 × 12 mm trial volume and a 30.5 × 87 mm reference pack projection.[3]

The tray clears the holes in projection. It overlaps the game processor on the other face. Check heat transfer, insulation, growth, grip and harness reach. The reference plug does not match `J102`.[3]

## What the checks establish

- The [eight sheets](Pocket.kicad_sch), project settings, libraries, [parts](parts.csv) and [pins](pins.csv) match [2c.01](../../../schematic/stage-2c/pocket-01/README.md). The [test](test_board.py) moves and restores each top-level group in memory. It checks 135 sites, 544 terminals and 577 numbered lands, including repeats. KiCad reports zero schematic mismatches and zero placement violations. All 441 missing connections remain intentional at this stage. The board has no tracks, vias or copper zones.
- The default clearance remains 0.16 mm. The [rules](Pocket.kicad_dru) carry two local exceptions from the standalone projects. Eight adjacent pad pairs inside `U105` have 0.15 mm gaps. The two outer `J4` ground pads have 0.2301 mm clearance to their locating holes. The general hole rule is 0.25 mm. The [negative checks](rule_controls.py) remove each exception separately and require those exact failures. They do not establish factory acceptance.
- [Measurements](measures.json) use the included model boxes and projected pad shapes. The nearest body or land on another part is 0.57 mm away (`C10` and `R7`). The nearest clearance boxes have a 0.10 mm gap. Those boxes cover 1,977.62 of 12,408 mm² on the work area. The remaining 10,430.38 mm² also contains the panel, access areas, wiring space and gaps. Do not subtract that area from the outline.
- [Local comparisons](pairs.csv) use 60 pad-center pairs from the [initial placement](seed.csv) and this board. Of these, 28 spans shortened, 30 stayed equal and two grew. The largest fell from 11.02 to 8.24 mm. `C13` and `C14` moved to clear the two usb data exits. Their supply spans grew from 1.37 and 1.61 mm to 1.92 and 2.59 mm. Check both return paths before routing.
- [Connection spans](spans.csv) show the farthest two pad centers on different components for each shared net. The table lists other components on that straight line. These are not trace lengths, route failures or current paths.
- The [front](face.png), [rear](back.png) and [angle](angle.png) use illustrative bodies. `J2` and `U7` use local approximations. The other bodies reuse the two standalone sets, including the `Q101` proxy. The models do not establish installed height. The electrical, assembly and shutdown holds in [2c.01](../../../schematic/stage-2c/pocket-01/review.md#review-status) still apply.[2]

## Replay

Run `bash layout/stage-2c/pocket-02/verify.sh` from the checkout. The script uses a scratch copy, KiCad 10, the local bridge interpreter, Pillow, `rsvg-convert` and the offline `uv` cache for Shapely. Set `MEASURE_STEP=1` to check [model boxes](models.csv) with CadQuery 2.8 on Python 3.12. The script rebuilds both maps from the board and the included native views. It does not redraw the circuit, route or start a device.

## Sources

[1] https://www.adafruit.com/product/4227
[2] ../../../schematic/stage-2c/pocket-01/review.md — 2c.01 · physical reservations
[3] ../../../study/stage-2a/mechanics/README.md — 2a · trial gauges
[4] ../../../references/cartridge/cartridge.md — cartridge reference
