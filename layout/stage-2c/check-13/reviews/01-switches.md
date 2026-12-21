# 2c.12 · switch contacts and travel

Codes: C221841 C231329 C963349
Refs: SW1 SW2 SW3 SW4 SW5 SW6 SW7 SW8 SW9 SW10 SW11

**Resolve SW1’s anchor gap before freezing copper.** Direction is correct, but matching the printed gap would crowd live copper. The ten Omron patterns match nominal. The side buttons can require travel past the board edge.

Basis: `pocket-12/Pocket.kicad_pcb` (SHA-256 `2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557`), KiCad 10.0.6 native readback, same-revision `parts.csv`, `pins.csv`, `Button_Switch_SMD.pretty` and `check-12/interfaces.csv`. All 11 native MPN/code pairs, transformed local lands and 23 numbered terminals agree. Reference fields are hidden. Millimetres, screen above keys, front left USB, x right, y down from board top left. Rear view mirrors x only.

## SW1 · C&K PCM12SMTR · C221841

- C&K I–44, SPDT top drawing → front +90°: actuator exits right; pin 1 goes **below** the close 2/3 pair. The pictured right-hand detent is position 2, not the 1–2 state shown in the generic schematic.[1]
- Native row x=30.62: 1 at y=39.10 isolated, 2 at 36.10 common `REG_EN` to U2.12 and R5.1, 3 at 34.60 `PACK`. **Up toward screen = 2–3, game on; down = 1–2, game off** via R5 100 kΩ to ground. Not a pack disconnect. A mirror reverses the unequal 3.00/1.50 pitches; a half-turn puts the tails on the wrong side. Holes alone cannot key it.[1]
- From the 1.50 throw and 1.30 knob width, symmetric detents give centers y=36.10/37.60 and sweep 35.45–38.25, inside the guide’s 32.35–41.35 approach. F.Fab shows the lower detent. The placement x=32.05 is **not** the peg axis x=32.38. Body 6.70 × 2.60, extension 1.50. F.Fab tip lines x=35.20/35.28 are illustrative; verify actual projection past x=34.50.[1]
- PC MOUNTING: three 0.40-wide leads on 0.70 × 1.50 lands; actual longitudinal gaps 2.30/0.80. Contact edges from peg line 1.01/2.51 vs 1.00/2.50 drawn. Two Ø0.80 × 0.50 pegs into Ø0.90 unplated holes at y=35.35/38.35, both pitches 3.00. Only 0.05 nominal radial play; require finished bore, peg diameter and relative position tolerances together.[1]
- Four unnumbered 1.00 × 0.80 anchors at y=33.20/40.50 have the specified 6.30 longitudinal inner span. Across the board, x=31.27/33.48 leaves **1.41 clear vs .045 in (1.13 printed)** between inside edges, +0.28 using metric. The .045 in callout converts to 1.143 mm, also short of 1.41. This is a pattern discrepancy, not proof the feet miss.[1]

**Negative control, no edit:** assume the printed gap centered on the pegs, same size and y. At y=33.20, trial x=31.415/33.345 leaves 0.048 from the inner land to the Ø0.60 `REG_EN` via (32.10,33.90), vs 0.174 now. The 0.16-wide `CTRL_RX` vertical then diagonal through (31.95,32.95) leaves 0.055/0.093 vs 0.200/0.189. Both fail the project 0.16 clearance even ignoring pours. Keeping that trace between those lands at fixed y requires at least 0.75 + (0.08 + 0.16) × (1 + √2) = 1.329 clear (rounded). Obtain a dimensioned foot/peg overlay and acceptance of the actual lands or recheck routing, pours and stencil with any correction.

## Omron B3U · contact map

Both orders are normally open, no boss (not `-B`), no third ground tab.[2] Maker top views put 2 left, 1 right with the side nose up; terminals are unmarked.[2] Actual two lands per switch: 0.80 × 1.70 on 3.40 centers, gap 2.60, span 4.20. Gap, span and transverse 1.70 each match ±0.10 callouts. Body 3.00 × 2.50, lead span 4.00, width 1.40. No locator drill required. Each press joins signal 1 to ground 2.[2]

| Ref / order | Physical check | Signal destinations in listed order |
|---|---|---|
| SW2–SW5 · B3U-1000P C231329 | Front top press, up/down/left/right. Pad 1 right on first two, above on last two. | U1.4/5/7/8, RN1.8/7/6/5 |
| SW6–SW7 · B3U-1000P C231329 | Front top press A/B, pad 1 right | U1.9/10, RN2.8/7 |
| SW8–SW9 · B3U-3000P C963349 | Front +90°, SELECT above START, pad 1 above, push from left toward +x | U1.14/15, RN2.6/5 |
| SW10–SW11 · B3U-1000P C231329 | Rear top press, BOOTSEL above RESET at rear x=3.55, y=11.05/18.15. Pad 1 **left** as seen from rear. | `BOOT_N` via R3 1 kΩ to U1.60; `RUN_N` to U1.26 with R4 10 kΩ pull-up |

Native connected-pad groups, resistors not shorts: all 1,024 ideal press combinations ground exactly the selected eight key inputs and two service nodes; none ground PACK, SYS_3V3 or REG_EN. Swapping SELECT/START fails 512. No timing or firmware inference.

- **A 180° side-switch reversal fits the lands and still switches, but points inward.** Require left-facing plungers at y=9.25/17.50 on the placement preview. Housing datum x=1.65 minus 1.95 to tip gives −0.30 at rest; +0.20 nominal pretravel gives −0.10 at make. At 0.40 maximum pretravel the tip reaches **+0.10**, or **+0.30** with minimum reach (1.95 ±0.20), before assembly errors. A flush stop can miss closure. The 3.20 dimension is in-plane. Profile 1.20 +0.15/−0.10 leaves 1.70 to the trial 3.05 glass plane (`check-12/README.md`, mounting stack) at maximum part height before seating errors.[2]
- Top actuator Ø1.50, height 1.60 +0.15/−0.10, pretravel 0.05–0.35. A half-turn exchanges equivalent contacts. The rear Ø1.20 tool has just 0.05 radial centering allowance to stay fully on a minimum Ø1.30 button. Check centered force (top 1.50 ±0.49 N, side 1.59 ±0.49 N), closure and release with glass, heads, D-pad, caps, side pushers and rear tools in place. Pretravel is not safe overtravel.[2]

## Still open

- **Assembly:** native paste and mask margins zero: 23 front and 4 rear full-land apertures intended, none on pegs. Closest aperture to a via bore 0.30 at SW10.2. Neither cited pattern specifies stencil cuts or a no-copper zone. Confirm final films, tenting over under-body vias, double-sided process, actuator orientation and peg seating. C&K specifies 255 °C max solder temperature; Omron prohibits washing. Common Omron process precautions and latest C&K revision not independently recovered.[1][2]
- **Contacts:** verify both detents by unpowered continuity before relying on legends. C&K 0.3 A at 6 V DC does not establish minimum reliable signal current.[1] Omron specifies 1–50 mA at 3–12 V DC resistive, 10 µA at 1 V reference only, bounce ≤5 ms.[2] At design nominal 3.211 V the 10 kΩ pull on each closed key or reset contributes 0.321 mA, below rated range; confirm low-current performance including boot strap, debounce and held-key startup separately.

## Drawing provenance · SHA-256

- [1] C&K PCM, 27 Aug 2019, PDF p.1 I–44, PC MOUNTING and switch function. `b7be9ce3968847b3a7374b3101c8e75eb81f0b322ec030844288103869208d04`
- [2] Omron A162-E1-07, 0318, p.1 model and operating tables, pp.2–3 upper-left PCB Pad and Terminal Arrangement (Top View). `271b3d35eb58fac7449cb36bbe6a78b36439baa29281e74da83bede2b7ba8b01`

## Sources

[1] https://datasheet.lcsc.com/datasheet/pdf/677f227074f0d201058521a10a93c772.pdf?productCode=C221841
[2] https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf
