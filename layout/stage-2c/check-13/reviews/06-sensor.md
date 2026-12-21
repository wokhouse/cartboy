# Pocket 2c.12 · sensor, indicator and inductors

Codes: C49230424 C264519 C2045043 C167217
Refs: U104 D101 L101 L102

**L102 placement hold.** Its terminals must land left and right, but the long axis of its fabrication outline runs vertically.[4]
No D101 polarity reversal or U104 pin swap found.[1][2]
YTL disagrees with itself on TM, and TDK flags electric heating as a special application.[1][3]

KiCad 10.0.6, `pocket-12/Pocket.kicad_pcb` SHA-256 `2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557`. Native pad shapes, layers and paste matched the four transformed `Trial65.pretty` footprints. All 14 numbered pad assignments matched `pins.csv` with the explicit TM open; D101 4↔6 and U104 1↔3 swaps each failed both keys. Fit, values and poses matched `parts.csv` and `positions.csv`. Dimensions in mm, display up, y down. Front origin subtracts (100,35); rear view mirrors x about 17.25, USB right. Native apertures only, not plotted films, factory edits or measured joints.

## U104 · YTL YLLCGQ-01-2718-DA1 · rear

- The p.4 underside shows 1–2–3 left to right below ring 4.[1]
  Turn it over top-to-bottom: in rear view the row is **above** the ring, y 51.825, x 16.60/17.25/17.90: **1 TM open at upper left**, 2 GATE → U103.20 with RN109.4–5 nominal 100 kΩ to ground, 3 CTRL_3V3. Ring 4 is GND. B.Fab diagonal by 1, no footprint silk. Tape p.5 also shows pin 1 upper left with feed right and sprockets above.[1]
- **Do not center the port on the body.** At x 17.25, the 1.85 × 2.75 × 0.95 body centers at y 52.810. The Ø0.50 lid opening is 0.785 from the row end: y **52.220**.[1] The Ø0.50 unplated PCB bore and ground ring are at y **53.400**. Opposite offsets of 0.590 give 1.180 separation. The package underside hole is Ø0.20, not Ø0.50.[1] Nominal full-containment allowance is just 0.150 radial before registration and size errors; p.4 general tolerance ±0.15 is not a seal guarantee.[1] The p.3 airflow sketch alone does not establish port pressure sign.[1]
- Board and p.4 recommendation: 0.40/0.30/0.40 × 0.60 lands and paste, 0.65 pitch, 0.30 gaps, 1.275 from nearer row edge to bore axis.[1] Ring OD/ID 1.45/0.95, nominal radial copper-to-bore gap 0.225. The pad-4 anchor y 54.000 is **not** its center. No solid ring print. Four separate B.Paste sectors measure 0.18385 mm² each at radii 0.476–0.724, four 0.200 diagonal gaps, 78.0% of ideal annular area, nearest paste 0.226 from bore. Maker shows 1.45/0.95 with four 0.20 breaks.[1] KiCad’s faceted copper/mask polygon leaves about 0.0067 mm² total paste outside that polygon, not outside the ideal circle. Check plotted registration rather than assuming exact containment.
- The front Ø2.20 trial seat in `check-12/interfaces.csv` clears the GND via bore at (17.25,54.88) by 0.230 nominally. That via lies **inside** the larger Ø3.60 reserve. Centering a PCB drill on the package instead would hit a paste sector.

## D101 · Everlight 19-337/R6GHBHC-A01/2T · front

- DSE-0002657 Rev.4 p.9 **Top**, not Bottom, rotated clockwise: upper row left→right **3, 2, 1** all cathodes to GND; lower **6 GREEN_A, 5 RED_A, 4 BLUE_A**.[2] Pin 1 is upper right (8.525,0.965) by the F.Fab diagonal. The maker’s cathode leader is near **3**, upper left after rotation, not a pin-1 dot.[2] A half-turn still fits but reverses polarity. No footprint silk. The middle pair is R6 brilliant red per pp.2,4 despite the odd p.9 color caption.[2]
- P.9 reference lands match: outer 0.40 × 0.55, center 0.50 × 0.70 in board axes; lateral pitch/gap 0.725/0.275; opposing pitch 1.35 outer, 1.50 center, inner gap 0.80.[2] Six full paste openings. Body 1.60 square, height 0.35, nominal body/copper setbacks from top 0.84/0.54. Emission faces out front at (7.80,1.64), not out the board edge. RN103.6/8/7 feed blue/red/green via nominal 1 kΩ each. P.4 optical bins at 20 mA do not predict light-pipe output at ≤3.3 mA for ideal 3.3 V and nominal resistance.[2]

## Inductors · nonpolar, project pin numbers

Each has two full-size rounded paste openings matching copper. Dimensions below run along the contact axis × across it. Maker land sizes are recommendations, not stencil limits.[3][4]

- **L102 · cjiang FXL0630-1R5-M**, rear y 52.35: 1 LX1 right x 26.28 → U106.4; 2 LX2 left x 20.28 → U106.2. Rev.7.0 pp.5–6 puts the Sn-plated copper ends on the 7.0±0.3 axis, transverse 6.6±0.2, height ≤3.0.[4] B.Fab instead spans **6.6 horizontally × 7.0 vertically**. Centered nominal 1.6 × 3.0 terminal rectangles overlap 4.80 mm² each horizontally but **zero** vertically (nearest gap 0.445). Actual lands 2.40 × 3.20, pitch/gap/span 6.00/3.60/8.40 vs recommended 2.35 × 3.50, 6.05/3.70/8.40.[4] The land is 0.10 narrower than the maximum 3.30 terminal.[4] Max body extends 0.35 per side beyond B.Fab in x. Rev.3.0 pp.3–4 agrees on axes and lands.[4][5]
- **L101 · TDK TFM201610ALC-R47MTAA**, front y 20.65: 1 SW right x 8.628 → U101.5; 2 OUT left x 6.972. TDK 20180730 p.3: 2.00±0.20 × 1.60±0.20, height ≤0.80, end bands 0.50±0.30.[3] Nominal ends overlap 0.80 mm² each. Actual lands **1.00 × 1.72**, pitch/gap/span **1.656/0.656/2.656** vs recommended **0.60 × 1.60**, **1.80/1.20/2.40**.[3] Supplier copy identical.[3][6]

## Open decisions

- **Maker:** U104 p.4 explicitly requires TM open; p.3 grounds it.[1] Board follows p.4 and has C109 100 nF as illustrated. Confirm strap and reel identity (p.5 footer table says `FS01-2718-DA1`).[1] For L101, TDK p.4 item 10 excludes ordinary design/warranty coverage for electric heating apparatus and requests consultation; applicability to this output stage is unresolved.[3] P.2 bias plot says mA, not A. Do not silently rescale it.[3]
- **Assembly:** confirm L102 contact axis against actual reel and placement preview, both inductor land departures and solder volume, D101 cathode edge and light-pipe access. U104 is surface mount, not a through-hole lead.[1] Keep pickup off its vent; verify segmented print, open bore, sealed ring and both reflow exposures. YTL pp.5–6: ≤260 °C, 60–150 s above 217 °C, 20–40 s within 5 °C of peak.[1] Everlight p.12 and cjiang p.105 allow at most two reflows.[2][4]
- **Samples:** verify pressure transfer, leaks, GATE polarity/levels and startup at 3.3 V (2.4–4.2 V; −100 Pa typical at 3.7 V, 25 °C, not a guarantee), and actual indicator visibility.[1][2]
- **Load qualification separate:** L101 p.1: 0.47 µH ±20%, 25 mΩ max, Isat/Itemp max-column 5.1/4.9 A (30% L loss/40 °C rise).[3] L102 pp.14,27,89: 1.5 µH ±20%, 12.1 mΩ max, 30 V withstand; Isat 12/14 A and Irms 9.5/12 A (MAX/TYP columns; rise 20/40 °C).[4] Neither table proves peak-current, biased inductance or installed temperature margin.

## Drawing SHA-256 · PDF pages; YTL revision not printed

- [1] `64718db1498bf35029d89022fd54204643dee4ea2fd53a8c3562aa994ca6f1de`
- [2] `20990b41beab81cbc0da25070fe15e00f4e491f6b905b12110f1e118559cee8e`
- [3] `d533c4baf95ee7a413a53b3b92ffb284f88f00e63b489a98e1c6da535a71c878`
- [4] `08581db7f8aec514acbd7cfbbe06b5677638edb607a749c2bb9527b590f6b7dd`
- [5] `a3d5f476e6e2e56af77424cf70a59a3862ac4481376893e37a68dbc678a41587`
- [6] `d533c4baf95ee7a413a53b3b92ffb284f88f00e63b489a98e1c6da535a71c878`

## Sources

[1] https://datasheet.lcsc.com/datasheet/pdf/745269f49c5725cb4dfd7ab62a151d89.pdf?productCode=C49230424
[2] https://en.everlight.com/wp-content/plugins/ItemRelationship/product_files/pdf/19-337-R6GHBHC-A01-2T.pdf
[3] https://www1.futureelectronics.com/doc/TDK/TFM201610ALC-R47MTAA.pdf
[4] https://datasheet.lcsc.com/datasheet/pdf/cdeaf11c37761d852f97ebb5746bffdf.pdf?productCode=C167217
[5] https://web-static.partgenie.ai/component/docs/e29d6704df36a9310b4fce49e0dbbea0_2404260921_cjiang--Changjiang-Microelectronics-Tech-FXL0630-1R5-M_C167217.pdf
[6] https://datasheet.lcsc.com/datasheet/pdf/3bb6c091c7dc4fa1b1b0434c32ed36ae.pdf?productCode=C2045043
