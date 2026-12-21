# Pocket 2c.07 · routing review

Open [2c.07](../pocket-07/Pocket.kicad_pro) for review. Keep [2c.06](../pocket-06/Pocket.kicad_pro) as the comparison. Both use the same four layers, rules, parts, schematic and placement. Neither is a build release. Keep the battery and heater disconnected.

[Both sides](../pocket-07/copper.png) · [inner layers](../pocket-07/inner.png) · [assembled view](../pocket-07/assembled.png) · [first view](../pocket-06/assembled.png)

[![Front copper, first pass at left](compare.png)](compare.png)

## What changed

The second pass removes small zigzags, groups long runs and keeps a local return path beside the power circuit. Both boards keep the 34.50 × 56.73 mm outline, trial slot and controls. The 4.88 mm active borders remain the target. The [positions](../pocket-07/positions.csv) give all 14 shifts from `pocket-2c.05-frozen`. Most of these shifts make room for traces near the processor and regulator. The connector shift accounts for the ribbon datum. No part moved between passes.

| Native measurement | 2c.06 | 2c.07 |
|---|---:|---:|
| Total track length, mm | 3434.54 | 3346.13 |
| Tracks | 2766 | 1984 |
| Segments under 0.15 mm | 245 | 84 |
| Segments off the 45° grid | 147 | 42 |
| Through vias | 315 | 306 |
| Track length on In1.Cu, mm | 401.33 | 277.33 |
| Local return through In1.Cu | no | yes |

The [first](../pocket-06/lengths.csv) and [second](../pocket-07/lengths.csv) tables sum track centre lines by net, including branches. They exclude planes, barrels, pads and external leads. `GATE` drops from 42.68 to 39.68 mm. `BUS_MOSI` drops from 57.17 to 50.42 mm. `REG_EN` grows from 59.61 to 66.99 mm. `LED_K` grows from 23.08 to 24.58 mm. Check pickup on those two nets and near `L2` under `U1`. The copper views use colour for contrast. Only the rear view reverses x. The 3D views show board models, not the panel, carrier, wires or shell.

## Return paths

In the [first board](../pocket-06/report.json), `C101.2` reaches the same ground net through other copper. It cannot return directly on In1.Cu. A common net name alone missed this detour. On the [second board](../pocket-07/report.json), all seven via rings at `J102.3`, `U101.4`, `C101.2` and `P102` share one piece of drilled copper. This holds even when the check excludes everything outside x 1–14.25, y 11–26 mm. Extending the window north to y 2 also connects the four game supply returns. This checks geometry, not current capacity.

- The cart feed from `C102.1` uses 2.00 mm front and 1.96 mm rear tracks to `P101`. The return from `C102.2` uses 2.00 and 1.86 mm to `P102`. Each transfer has two 0.30 mm bores, 0.60 mm lands and a 1.22 mm connecting strip. `L101.2` to `C102.1` uses a 1.15 mm track. The separate feedback branch must not count as load current capacity.
- `J102.1` uses a 1.60 mm rear feed and 1.80 mm front branch at `C101`. The 2.00 mm game feed runs 21.42 mm on In2.Cu. The converter still has short 0.26 mm pin exits. Check the full path, including vias, connector, harness and shared returns. The [122.37 mm wire study](../pocket-05/README.md#rear-space-and-access) is not a cut list.
- The USB signals keep one layer change each between `U4` and the series resistors. The B.Cu portions of `LINK_N` and `LINK_P` run 31.06 and 33.30 mm. The adjacent In2.Cu plane does **not** provide continuous ground. Their projections over `PACK` fall from 12.38/12.48 to 7.88/7.15 mm. They now overlap ground for 7.32/8.40 mm. The more distant In1.Cu does not replace this check. Review the stack and reference path before treating USB as qualified.

## Fit still depends on the real ribbon

[Hirose EDC3-150229-11](https://datasheet.lcsc.com/datasheet/pdf/6c2d055cd67c74c7a37cf55f5d6ed38e.pdf?productCode=C506793), sheets 1, 3 and 5, applies to `FH12-30S-0.5SH(55)`. The seated tip is 4.4 mm from the closed actuator face and 3.4 mm from the housing entrance. Both are reference dimensions. The [panel drawing](https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf), page 6, gives 3.50 mm of exposed contacts, not insertion travel.

- With the corrected datum at the frozen `J2` position, 22 of 64 model corners fail. Moving `J2` south 1.035 mm puts the nominal tip at y 18.585. All 64 corners clear. Minimum rim clearance is 0.354 mm. The shortest front straight is only 0.219 mm. See the [seat and stroke results](seat.json).
- With the panel in its seat, the nominal 3.4 mm stroke misses the slot by 0.946 mm. Moving the loose panel with the tip clears all 960 sampled sections, with 0.206 mm minimum at `C28`. A 4.4 mm stress case intersects `U3`. The open actuator reaches a reference height of 4.8 mm. The earlier 2.87 mm guide cannot cover that motion. Check the full untrimmed tail, shoulder profile, stiffener, bend permission, insertion and latch access before fitting leads or the tray.
- The panel fingers are 0.02 mm below the recommended minimum. The paste openings are 0.02 mm above the recommended maximum. Neither changed. Check these separately. The sensor seal, slot strength, battery growth, both recovery tools, switch travel, speaker and wire clearance still need physical evidence. `seat.json` counts **courtyards**, not body limits or factory acceptance.

## Electrical boundary

The [electrical review](../../../schematic/stage-2c/pocket-01/review.md) still applies. Treat the 3.249 V divider corner as a layout assumption only. The conflicting 3.2/3.3 V panel limits, backlight current and polarity remain open. A clean drawing cannot establish rail margin or operating temperature.

- Keep concurrent charging off. `U103.21` can request a charge pause through `Q101` and `U105.4`. Silence at `U103.26` cannot distinguish an idle game from a switched-off one. The [host model](../../../schematic/stage-2c/pocket-01/link.py) defaults to no permission. Its 20-scan charge check does not test game state. Check signed cell current during taper, timeout and restart. Use the actual protected pack, polarity and temperature lead for qualification.
- Charging off does not turn off the control supply. The active USB example exceeds the suspend allowance by 26.48 mA. Check reset, suspend, reverse feed and recovery without relying on messages from the game.
- `U103` still owns the only normal timeout. A stalled high output can remain asserted when unplugging releases the clamp. There is no independent timeout or persistent service lock. Do not infer safe interruption from routing. No protection changes, firmware, orders, assembly or powered tests form part of this handoff.

## Replay

Run `bash layout/stage-2c/route-review/verify.sh` from the project. Use KiCad 10.0.6, the local KiCad MCP Python environment, `uv` with Shapely 2.2.0 cached, `rsvg-convert` and DejaVu fonts. The script creates disposable copies. It checks the pinned files, rebuilds each board from its `copper.json` and compares the native bytes before and after a separate refill. It also checks the schematic, placement, parts, clearances and connections without skipped classes.

The film check subtracts the holes from each of four plotted layers. It joins them only at plated holes, then checks each numbered pad and via against the intended net. It checks via bores against the paste and mask openings, not every factory rule. The script reproduces the copper views and checks the saved 3D images by hash. `copper.json` uses millimetres from the front upper left. Codes 0/1/2/3/4 mean F.Cu, B.Cu, In2.Cu, In1.Cu and a through via. The recorded paths reproduce the selected solutions, not the search.
