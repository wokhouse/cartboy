# Pocket · 2b.01

[Four-sheet PDF](Pocket.pdf) · [KiCad project](Pocket.kicad_pro) · [Root sheet](Pocket.kicad_sch) · [Parts](parts.csv) · [Pin map](pins.csv) · [Cable](display.csv) · [Sources](sources.csv)

This is the standalone game half. It targets Game Boy emulation on `RP2354A` with an external color display. Page 1 links to the other three sheets. Open the project with KiCad 10 and its standard footprint libraries. Keep `Pocket.kicad_sym`, `Pocket.pretty`, both library tables and all four sheets together.

This is a schematic, not a routed board or firmware. Do not order or apply power. Do not connect the other board. The supply, speaker, flex and display are separate assemblies.

## External parts

| Port | Selection | Electrical boundary |
|---|---|---|
| `J1` | Protected source, keyed `PHR-2` harness | 3.2–4.2 V under load. Pin 1 positive and pin 2 return. No onboard charger or cell protection. |
| `J2` | [Adafruit 3787](https://www.adafruit.com/product/3787), EYESPI revision | 1.54-inch 240 × 240 IPS color display with ST7789, backlight control and microSD socket. |
| Flex | [Adafruit 5462](https://www.adafruit.com/product/5462) | 18 contacts, 0.5 mm pitch, opposite-face A–B. The 50 mm length needs a fit check. |
| Storage | Removable microSD | The display module carries the card socket. The processor has 2 MB of internal flash for code. |
| `J3` | [Adafruit 4227](https://www.adafruit.com/product/4227) | 8 Ω, 1 W with a two-contact 1.25 mm PicoBlade plug. Neither speaker terminal goes to ground. |

## Display and sound

- `J2.18` is VIN and `J2.16` is ground. Do not copy the module pin numbers onto the Hirose part. With the tails above the cable opening, Hirose numbers from the left. The reference breakout numbers from the right. The [contact table](display.csv) compares the physical positions in both maker designs. An independent review found the same mapping for the specified cable and bottom contacts. Check the actual ribbon end to end before power.
- The module has its own 3.3 V regulator. Check voltage at the display and card during writes with the backlight on. Check logic thresholds and cable timing in both directions. The reset supervisor can pull low. `GP22` must only pull low or release the line to the module pull-up. The open-collector symbol denotes this software obligation, not a hardware mode guarantee.
- `GP16/18/19` carry SPI0 input, clock and output. `GP17/20` select display and card separately. Keep both high at reset. Finish the card transaction and release the bus before a display write. `GP21` selects data or commands. `GP23` controls brightness.
- A 160 × 144 frame scales to 240 × 216 with 12 blank rows above and below. One scaled 16-bit frame needs 103,680 bytes. At 60 frames per second that requires 49.7664 Mbit/s before commands and card access. This is a requirement, not a tested speed. Use native-size updates or skip display frames if the bus cannot sustain it. Profile cartridge bank changes separately. No game compatibility or frame rate claim.
- `GP12/13/14` send data, bit clock and word select through programmable I/O. Use standard I2S with the mono mix in the left slot. `GP15` enables audio. `R8` holds shutdown low at reset. Set the pin drive for the 1 kΩ pull. `U3.2` selects 6 dB. Limit digital volume and check clipping, idle noise and speaker heating.

## Input, power and recovery

`SW2–9` use separate active-low inputs. `RN1` and `RN2` use isolated opposite pairs. The switch groups A/B and C/D map to pad numbers 1 and 2. The electrical check enumerates every key combination. It does not test debounce or software. Reserve a held Start + Select chord for the menu. Require release before gameplay resumes.

`SW1` switches regulator enable, not load current. `U2` uses fixed 3.3 V output with feedback at the output and forced pulse-width modulation. `L1` has its dot at the 1.1 V end. Follow the processor maker’s local current loops. Include the exposed pads. `C3–5` support the core supply. `C6–17` bypass each indicated supply pin. The processor pinout figure and package library agree on pin 1 as IOVDD. The supply summary table alone omits that pin.

Reserve 200 mA for logic and 300 mA for the display and card. Allow 450 mA for audio and 50 mA for other loads. These are design allowances, not measured maxima. At 3.333 V out, 3.2 V in and 80% efficiency, the 1 A allowance needs 1.302 A at the input. The connector rating of 2 A assumes 24 AWG. Check contact selection, polarity, protection, load transients, shutdown drain, actual capacitor values under bias and thermal limits before release. Do not treat converter undervoltage shutdown as battery protection.

Use the SWD debug interface for programming. `TP1–5` are return, voltage sense, clock, data and reset. Do not feed `TP2`. `TP6` is a boot strap through `R3`. The project has no USB data connector. `TP7/8` reserve UART1 TX/RX only. Leave them open. There is no power sharing or direct load control. A future interconnect needs isolation when either board loses power and a separate protocol review.

## Replay

Run `bash verify.sh` here. The checks need KiCad CLI, its standard libraries, `/usr/bin/python3` with `pcbnew` and a cached `uv` environment for PyMuPDF. They compare a new XML export, parts, footprint numbers, all four PDF pages and the links. The test suite rejects a reversed cable map and the wrong speaker header. Pin agreement does not establish the final land pattern, thermal performance, mechanical fit or solder process.

The [catalog](catalog.jsonl) records public search, detail and part page checks on December 20, 2026 PT. The [five-board screen](assembly-screen.csv) uses the greater of the catalog minimums and demand plus loss. It gives $73.5372 for onboard parts, not a factory quote. It excludes the external assemblies, PCB, labor, fees and shipping. No reservation or supplier inquiry.
