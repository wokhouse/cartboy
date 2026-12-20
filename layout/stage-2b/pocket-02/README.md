# Pocket · 2b.02 · USB and a bare panel

[Editable KiCad project](Pocket.kicad_pro) · [Board](Pocket.kicad_pcb) · [Six sheets](Pocket.pdf) · [Front](face.png) · [Back](back.png) · [Angled view](preview.png) · [Parts](parts.csv) · [Pins](pins.csv) · [Ribbon](display.csv) · [Measurements](measurements.json)

**Hardware review only.** Do not order, assemble, power or connect either board. This revision has no charger, game software or USB file server. Leave the peer pads open.

[![Pocket and three bare displays at the same scale](options.png)](options.png)

The left view uses the routed board, a mock panel and an original test image. It is not a running game. The panel, speaker, card and protected supply are external. The other two displays need different sockets and circuits.

## The ports

- `J1` at the top right is the JST PH input for an external protected source. Pin 1 is positive. Keep the 3.2–4.2 V under-load input requirement. Check polarity on the actual harness.
- `J3` below A/B is a Molex PicoBlade for the 8 Ω mono speaker. Neither wire is ground. See `J3`, `U3` and the external speaker in [sources.csv](sources.csv).
- `J4` on the left carries USB data. The board needs its own supply. The computer cannot power the game board or charge the cell here.
- `J5` on the right takes the game card. The previous [display carrier](../pocket-01/README.md) held the card socket, not the processor board.[9][18]

## One cable, two distinct modes

- Firmware: `BOOT` pulls `QSPI_SS_N` low through `R3` during `RESET` release. This selects the processor's built-in loader under normal boot options. Keep `TP1–6` for debug and recovery. `TP2` senses voltage only.[7][8]
- Games: the application must give the computer exclusive access to the microSD card. The boot drive cannot do this. Close local files before exposing the card. Flush writes and wait for host eject before remounting. Treat an interrupted write as a media error. Do not interpret game files as firmware.
- Integration only: keep the USB pair on `RP2354A`. The intended updater relays an approved image over a separate service protocol, not through game commands. Reserve `GP8/GP9` at `TP7/8` for the future serial link. The [fixed controller](../../../bom/stage-2a/vape-14/terminals.csv) exposes `PB10/PB11` at `TP06/07`. Those pins do not establish a ROM loader. Require target-side image verification, power-off isolation, interrupted-update recovery, reset access and a lock on return. Keep heating physically disabled throughout service, even after a disconnect or reset. Keep separate debug recovery. No second USB pair in parallel, shared charge feed or update wiring here.

## What the copper establishes

`J4` joins A6/B6 and A7/B7 at the receptacle. A5 and B5 each get 5.1 kΩ to ground.[10]
`D1` protects the data lines.[15]

`U4` connects channel one when `U5.OUTB` pulls enable low. The other output reports bus presence to `GP25`.[13][14]

`R10/R9` terminate D+/D− at 27 Ω on the paths to `U1.52/.51`.[8]

The six groups of data traces stay on the front above continuous inner ground. The check covers the trace widths, not a 90 Ω impedance guarantee.

With a 91 kΩ / 10 kΩ divider, the rising range is 3.928–4.155 V.

The falling range is 3.839–4.114 V. This includes only 1% resistor limits and comparator thresholds.[13]

Check startup, leakage, power loss, suspend, both plug orientations, USB recognition and actual file transfers on hardware before use.

`U2` uses forced PWM and 976 kΩ / 180 kΩ feedback. `SYS_3V3` names the supply class. The nominal value is 3.211 V.[16]
The reference limits and 0.1% resistors alone give 3.174–3.249 V. The USB supply requires at least 3.135 V. The panel allows at most 3.3 V.[2][7]
Check the actual rail, filtered regulator bias, crystal startup, load steps and simultaneous display, card and audio demand. Do not assume the previous board's margins apply.

## Screen options

| Bare color panel | Pixels | Nominal thickness | Contacts | Uncropped 160 × 144 image |
|---|---:|---:|---:|---:|
| `Adafruit 4421` on this board [1][2] | 240 × 240 | 1.72 mm | 22 | 240 × 216 |
| `ER-TFT1.54-3` [3][4] | 320 × 320 | 1.5 mm | 30 | 320 × 288 |
| `ER-TFT020-3` without touch, landscape [5][6] | 320 × 240 | 2.05 mm | 14 | about 267 × 240 |

The 3787 carrier listing gives 5.5 mm overall. The 4421 panel alone is 3.78 mm thinner. This is not the change in case thickness.[2][9]
The square 320-pixel option gives each source pixel a 2 × 2 block. At 60 updates/s, 16-bit color requires 88.47 Mbit/s for that image alone. The 240-pixel trial needs 49.77 Mbit/s. Neither speed is a test result. The 2-inch drawing gives 2.05 ± 0.1 mm. The catalog lists 2.0 mm.[5][6]
The other two options use published specifications only. No stock, price or fit guarantee.

`J2` faces the top edge. The bare panel faces the player, with the tail down and contacts toward the board. Pin 1 is on the right. Use the 4-wire SPI column on page 14, not the 18-contact carrier map.[1][2][11]
The mockup uses a straight 25 mm tail. Check the insertion depth, 3.5 mm contact region and 4.5 mm minimum stiffener separately. Check the actual strip and latch.[2][11]
Keep the card and panel selects high at reset. Initialize the card first. Share `GP18/19` clock and output. `GP16` receives card data only. `GP17/20` select panel and card. The card switch has no connection.[12]
`GP21/22` control data/command and reset. `GP23` switches the backlight through `Q1`. The 75 Ω resistor limits brightness.[17]
The panel sheet lists a 20 mA maximum and a 45 mA typical value on different pages. Do not assume full brightness or raise current without checking the supplied panel.[2]

## Replay

Use KiCad 10.0.6 with standard libraries, `/usr/bin/python3` with `pcbnew`, and `uv` with `shapely==2.2.0` cached. Keep the rule file and the local libraries with the project.

```sh
bash layout/stage-2b/pocket-02/verify.sh
```

The check compares both fills, numbered terminals, plated holes and all four copper plots. It rejects a swapped USB pair, a cut and a bridge. The [catalog](catalog.jsonl) records the supplier checks for this parts list. It is not a quote or process approval.

The [rule file](Pocket.kicad_dru) keeps 0.25 mm hole clearance except at the two outer `J4` ground tails beside the locating holes. The exact footprint gives 0.2301 mm there. This revision uses 0.23 mm for those pairs only. The old 0.25 mm rule flags both. Check drill tolerance, port fit and shell solder fill before manufacture.[10]

[KiCad library license](Shapes/LICENSE.md). Standard models come from the [KiCad 10.0.5 library](https://gitlab.com/kicad/libraries/kicad-packages3D/-/tree/10.0.5). The card socket, USB connector, keys, networks, power connector, inductors and IC previews include local approximations. Use the maker drawings for dimensions.

## Sources

[1] https://www.adafruit.com/product/4421 — Adafruit 4421
[2] https://cdn-shop.adafruit.com/product-files/4421/4421_specs.pdf — QT154H2201 drawing
[3] https://www.buydisplay.com/square-1-54-inch-320x320-ips-tft-lcd-display-4-wire-spi-st7796s — EastRising ER-TFT1.54-3
[4] https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf — ER-TFT1.54-3 drawing
[5] https://www.buydisplay.com/2-inch-240x320-ips-tft-lcd-display-with-connector-fpc — EastRising ER-TFT020-3
[6] https://www.buydisplay.com/download/manual/ER-TFT020-3_Datasheet.pdf — ER-TFT020-3 drawing
[7] https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf — RP2350 datasheet
[8] https://datasheets.raspberrypi.com/rp2350/hardware-design-with-rp2350.pdf — Hardware design with RP2350
[9] https://www.adafruit.com/product/3787 — Adafruit 3787
[10] https://datasheet.lcsc.com/datasheet/pdf/9e56b777c022540fcce7c7f67825f55e.pdf?productCode=C165948 — TYPE-C-31-M-12
[11] https://datasheet.lcsc.com/datasheet/pdf/b87be22e0cecc59ab77d96f3dce601d5.pdf?productCode=C597981 — Hirose FH12
[12] https://datasheet.lcsc.com/datasheet/pdf/541e9f28cb856b9ee4390625509ae3af.pdf?productCode=C585350 — Molex 1040310811
[13] https://www.ti.com/lit/ds/symlink/tlv6700.pdf — TLV6700
[14] https://www.onsemi.com/download/data-sheet/pdf/fsusb42-d.pdf — FSUSB42
[15] https://datasheet.lcsc.com/datasheet/pdf/0d3a2ab954b34651a0695e7ccf534db0.pdf?productCode=C7519 — USBLC6-2
[16] https://www.ti.com/lit/ds/symlink/tps63020.pdf — TPS63020
[17] https://datasheet.lcsc.com/datasheet/pdf/130876b936da464599428c58fd8de8f6.pdf?productCode=C20917 — AO3400A
[18] https://raw.githubusercontent.com/adafruit/Adafruit-1.54-inch-240x240-TFT-PCB/3f46e828b8404212ac402a82e02ab37381af1eb9/Adafruit%201.54in%20240x240%20TFT%20EYESPI.brd — 3787 reference connections
