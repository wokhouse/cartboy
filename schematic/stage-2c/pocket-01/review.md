# 2c.01 · evidence for electrical review

Use [Pocket.pdf](Pocket.pdf) with [the pin map](pins.csv). The values below describe the drawing or a calculation. They do not describe measured hardware.

## Display

`J2` takes the bare [ER-TFT1.54-3](https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf). Section 4.1 gives 2.8–3.2 V at pin 2. Section 4.3 gives 2.5–3.3 V. The [product page](https://www.buydisplay.com/square-1-54-inch-320x320-ips-tft-lcd-display-4-wire-spi-st7796s) mentions 3.3 V logic. That statement does not resolve the supply limit.

`U2` drives both the panel and `U1.53`. The [TPS63020](https://www.ti.com/lit/ds/symlink/tps63020.pdf), page 6, gives 495–505 mV in forced pulse width modulation. `R17/R18` set the gain to `1 + 976/180` nominally. Each resistor has 0.1% tolerance.

- Nominal: 3.211 V. Reference and divider only: 3.174–3.249 V. The upper value exceeds the stricter limit by 48.7 mV.
- The [processor](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf), table 1688, needs at least 3.135 V for usb. That requires a nominal resistor ratio of at least 5.34401. The stricter panel limit requires at most 5.32597. Changing the two nominal values alone cannot satisfy both limits at those tolerances.
- With a further 0.5% each for line and load variation, the trial range becomes 3.142–3.281 V. That leaves 6.9 mV above the usb floor and 18.8 mV below 3.3 V. This arithmetic excludes ripple, trace loss, startup, temperature drift and load steps.

**Hold the shared rail before layout.** Obtain an unambiguous limit for pin 2 of this exact panel. If 3.2 V controls, reopen only the game supply interface. Do not substitute a logic-level claim or absolute rating for operating evidence. No supplier inquiry went out.

The [panel sheet](https://www.buydisplay.com/download/manual/ER-TFT1.54-3_Datasheet.pdf), §§3–4, supplies the pin numbers. The maker blocked direct download. The text extraction succeeded. It did not establish the physical face or pin-one leader. The [ST7796S manual](https://www.buydisplay.com/download/ic/ST7796S.pdf), §§7.4.1, 7.4.3 and 8.2.5, supplies timing and unused-pin rules.

| J2 | function | signal |
|---|---|---|
| 1, 30, MP | returns and anchors | ground |
| 2 | logic | `SYS_3V3` |
| 3, 4, 5 | reset, select, command | GP28, GP17, GP27 |
| 6, 9 | write strobe, D0 | GP18 and GP19 through R6 and R7 |
| 7, 8 | read inactive, serial unused | high, low |
| 10–16 | D1–7 | GP20–26 |
| 17–24 | unused D8–15 | ground |
| 25, 26, 27 | IM0, IM1, IM2 | high, high, low |
| 28, 29 | backlight anode, cathode by description | game rail, R22 to Q1 |

Pin 29 repeats the anode name but describes the cathode. Check polarity before connecting a panel. `R22` is 10 Ω ±1%, 62.5 mW. At 45 mA and the 2.9 V minimum forward drop, the circuit would need at least 3.3455 V. The game rail cannot deliver the nominal brightness point. This limits current at that test point, not at every temperature. Check actual brightness and peak current. `GP29` controls `Q1`. `R21` holds the gate low at reset.

### Display and card time

A 320 × 288 view maps a 160 × 144 image at twice its width and height. At 60 updates/s and 16 bits/pixel it needs 88.47 Mbit/s before commands. The serial write cycle of 66 ns gives only 15.15 Mbit/s. `IM2:0 = 011` selects 8-bit parallel writes, high byte first. No extra interface chip or second card bus is necessary.

`GP19–26` form one contiguous programmable I/O group. `GP18` provides the write strobe. `GP16` reads card data. `GP0` controls card select. `GP1` reads bus presence. The assignment uses every general-purpose pin on the game processor. The data and clock resistors sit only on the two shared lines.

1. Hold both selects high at reset and during ownership changes. Initialize the card in serial mode before any display writes. Require a restart after card insertion. Do not support hot insertion during display transfers.
2. Finish card transfers and release its data output. Park the strobe high before selecting the display. Keep read high. Never allow simultaneous selects.
3. Use independent audio pins `GP12–15` and a separate audio engine. The trial uses 48 kHz audio and 64 clocks per frame. At 144 MHz, a two-instruction audio bit needs a divider of 23.4375.

[Calculated scenarios](screens.json) use 12 MHz writes, 18 MHz card data, 11 command bytes per frame and 0.25 ms per handoff pair. A 12-clock write gives 83.3 ns, with 41.7 ns per half if symmetric. Check setup and hold after the 33 Ω series resistors. The controller timing table uses 1.8 V interface power, 2.8 V analog power and 25 °C. Recheck it on this panel.

| image | updates/s | card bytes/frame | time left per frame |
|---|---:|---:|---:|
| 320 × 288 | 60 | 1024 | +0.601 ms |
| 320 × 288 | 60 | 8192 | −2.585 ms |
| 320 × 320 | 60 | 0 | −0.651 ms |
| 320 × 320 | 30 | 4096 | +14.195 ms |

The schedule lists an audio buffer allowance of 6400 bytes at 60 updates/s or 12800 bytes at 30. They assume concurrent audio service. They exclude card stalls, processing and memory contention. Start with full-screen 30 updates/s. Measure before promising 60. Buffer the card data rather than interrupting audio.

## Power

[Signal map](map.html) · [component sources](../../../bom/stage-2a/vape-14/sources.csv) · [game sources](../../../layout/stage-2b/pocket-02/sources.csv) · [executable checks](screens.py)

One protected pouch connects to `J102`: 1 positive, 2 temperature, 3 return. `PACK` feeds the game converter and the load converter directly. `U105.BAT` shares that node. `U105.SYS` feeds only the resident regulator and its biases. `SW1` controls only `U2.EN`. Do not join the two regulated outputs. Do not count on game startup from an empty or absent pack.

The game branch stays off `SYS` because the [BQ25185](https://www.ti.com/lit/ds/symlink/bq25185.pdf) can supply that node even with charging off. Its battery path can also drop voltage under load. This connection avoids a direct game load on the input limiter. This choice affects charge termination.

### What the pack must support

The [fixture results](../../../bom/stage-2a/vape-14/results.json) use inert resistors, not a real cartridge. The largest calculated regulator output is 6.884 W. [The screen](screens.json) assumes 590 mA on the game rail and 30 mA on the control rail. The game allowances in mA are 100 processor, 200 card, 25 panel, 45 light, 200 audio and 20 other. These are trial allocations, not manufacturer maxima.

At 3.2 V under load and 85% conversion efficiency, the combined calculation gives 3.285 A, including 2 mA for bias. At 75% it gives 3.723 A. The [AUH connector](https://www.jst.com/wp-content/uploads/2025/06/eAUH.pdf) specifies 5 A for the power pair with 22 AWG leads. That does not rate the cell, crimps, circuit board or protection device. At 3.4 V before load, 60.9 mΩ of total series resistance consumes the trial 0.2 V reserve. Check startup and load steps with the display, card and audio active. No brownout or uninterrupted play guarantee follows.

### Charging while playing

`R111` selects 4.1 V and the 500 mA input class. `R112` sets the nominal current to 365.9 mA. The standalone calculation used the 285–315 AΩ programming factor. The broader ±10% accuracy row and resistor tolerance give 326.0–406.5 mA at 5 V. Use the wider interval, not the product of both accuracy factors. See the charger manual, pages 6–8, 12 and 16–17.

The 450 mA minimum input limit leaves 14.6 mA after the high charge setting, 27.88 mA resident allowance and 1 mA bias. At 3.7 V, the low charge estimate leaves +183 mA for the cell during the 135 mA game scenario. The 590 mA scenario gives −294 mA. Positive means charge. These examples exclude current reduction from heat and voltage limits. They do not guarantee charge speed.

A 50 mA game load alone exceeds the typical 36.6 mA termination threshold by 13.4 mA. The charger cannot separate game and cell current at `BAT`. Do not report a full cell from the status pins alone. Keep concurrent charging off until the pack and charge policy pass a signed current test. Check taper, timeout and restart with both loads. If this fails, require a pause during play or reopen the power path. The host model defaults `allow_charge` to false. Only the assumed local charge policy can grant it.

## One port

`J4.6/.8` carry D+ through `D1`, `U4.7→3` and `R10` to `U1.52`. `J4.7/.5` carry D− through `D1`, `U4.6→4` and `R9` to `U1.51`. `U4.2` selects channel one. `U5.6` controls its active-low enable. `U5.1` reports presence to `GP1`. Check both orientations through reset and boot. The hardware monitor does not require application code. Its calculated rising window is 3.928–4.155 V. Its falling window is 3.839–4.114 V. Neither gives actual detach time.

`J4.4/.10` each have one 5.1 kΩ termination in `RN111`. The other elements support the pack and bus measurements. The switched inputs retain `U117`. `J4.2/.11` also feed `U105.10`, `C110`, the sense networks and `Q101.3`. `C27` plus `C110` gives 4.8 µF nominal directly on the port. Measure inrush, leakage and reverse feed separately. `Q101.4` clamps `BUCK_EN` on a powered cable. The model refuses both output modes when it detects either configuration contact or bus power. A completely silent plug remains invisible.

The 1.5 A source screen leaves 1000.9 mA after the 498 mA upper input limit, 1 mA bias and two external dividers. It excludes leakage and inrush. The model refuses charging on a default-current data port. Against 100 mA before configuration it leaves 71.0 mA for unmodeled demand in the active example. Disabling charge does not disable `SYS`.

Against the [usb 2.0 suspend limit](https://www.usb.org/document-library/usb-20-specification) of 2.5 mA, only 1.40 mA remains after the same bias and dividers. The active example misses by 26.48 mA. Require a low-power default at the controller, including during game reset, absent status and boot recovery. Check total connector current during suspend and the transition into it. No enumeration, downgrade or compliance claim follows from the drawing.

## The two processors

`U1.12 GP8 → U7.5/8 → U103.26 PB11` and `U103.25 PB10 → U7.1/4 → U1.13 GP9` form a full-duplex serial link. Select `UART1` on the game side and asynchronous `USART1` with default mapping on the other side. Leave synchronous clock and flow control off. `PB9` controls the output. `U103.5 PA13/PC15` stays open. The controller no longer needs a physical button. Keep all unused bonded aliases inactive.

A direct connection would drive pins on an unpowered processor. Firmware cannot prevent this during every reset. `U7` translates the two logic levels and disconnects its outputs when either supply falls below 100 mV with the other valid. Its enable follows the game supply. `C33` and `C34` bypass each side. They provide no independent heater protection. Use a local pull-up on the resident receiver. Discard a break or incomplete record. Check falling rails, residual voltage and reverse current at both service pads. Do not drive the serial pads from a programmer.

Sources: [TXU0202](https://www.ti.com/lit/ds/symlink/txu0202.pdf) pages 4, 8, 20–26 and 33, [RP2350](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) pages 16 and 541–542, [CH32X035](https://file.wch.cn/download/file?id=443) pages 13 and 17 and [reference manual](https://file.wch.cn/download/file?id=445) pages 67–70. The local `DCU0008A` footprint uses the maker's 0.85 × 0.30 mm lands on 3.10 mm row centers. The number of the sheet does not set a reference prefix. See [the crosswalk](delta.csv).

### Host contract

[link.py](link.py) defines a host model, not a replacement firmware image. It uses the [original electrical fixtures](../../../bom/stage-2a/vape-14/results.json). It has no device access. The trusted system menu owns the command path. Games can observe a pressure edge without a heater request. The event describes pressure, not delivered power. The model supplies `menu` outside the frame. The application must restrict access to the transmitter. A compromised game processor could impersonate the menu. The checksum cannot authenticate a peer.

- Use a fresh 64-bit boot identifier from the controller. Allocate a 32-bit slot for each scan. On a new connection, ignore the first command and synchronize from a reply. Use the next slot only. A premature frame consumes the interval through its slot. A mismatch never queues an action. The last slot locks the model instead of wrapping. Real firmware still needs a source of fresh boot identifiers and synchronization after missed frames.
- Each request uses a 15-byte little-endian body (`P1`, boot identifier, slot, one opcode) and four checksum bytes. The order in `OPS` assigns opcodes from zero. Only the menu sends poll, lock, unlock, level, preheat or cancel. There is no direct fire or remote fault-clear operation.
- Each 24-byte reply echoes the slot and identifier with the `R1` tag. It reports acceptance, lock, charge request, pressure edge, cable, fault, preset, requested mode, reason and raw battery reading. The model never infers actual heater power. At 115200 bits/s, eight data bits and one stop bit, both frames need 3.73 ms in sequence. This excludes framing gaps and processing. Test actual latency before using the 5 ms schedule.
- Require an explicit unlock at rest and a quiet interval. A fresh draw uses local pressure alone, even during game sleep. Losing the link cancels preheat. A pressure edge during preheat cancels it without starting a draw. Sample expiry, cable attachment, invalid input and reset cannot grant a restart. These checks count scans, not elapsed time.
- `Service` tests exclusive card ownership, interrupted writes, length and digest checks and local recovery. It presumes a trusted image manifest and an external physical disconnect for updates. It does not simulate flash programming or prove persistence. After an interrupted write, check the card before remounting. After an interrupted update, recover the matching target locally and return locked.

### Programming and recovery

`TP1–6` retain game debug, reset and boot access. `SW10` selects the built-in loader through `R3` at `SW11` reset release. The normal usb recovery route requires the default low state of `QSPI_SD1` and compatible boot options. Do not use the serial recovery alternative on `GP0/GP1` here. The host needs application firmware to own the card. Stop local access, flush writes and wait for eject. A recovery drive is not the game library.

`TP101–105` expose control return, voltage monitor, data, clock and reset. Use independent debug equipment for first programming and recovery. Neither `TP2` nor `TP102` supplies power. Check external reset mode `00` and keep both probe supply outputs disconnected. `TP7/8` and `TP106/107` monitor the two sides of `U7`.

The intended update route is `J4 → U1 → U7 → U103`. It needs a resident updater on the target and an application relay on `U1`. Do not assume the serial pins reach a factory loader. The control processor has 62 KiB of application flash, 20 KiB of RAM and separate system memory. Check the linked sizes, protected recovery area, erase units and interrupted images before selecting an update scheme. The host checks do not enable live updates. See the WCH data sheet page 6 and the manual pages 229–235.

## Physical reservations

Use these checks only to identify mechanical dependencies. They do not specify an outline or a placement.

- The [96 × 136 mm reference](../../../layout/stage-2b/pocket-02/measurements.json) could reserve 40 mm for the display, 8 mm between functions and 36 mm for a control region. That leaves 12 mm across. The older [36 × 44 mm board](../../../layout/stage-2a/vape-14/README.md) supplies the comparison only. This leaves 92 mm below a 44 mm band. It does not account for every part or guarantee a route.
- The panel outline is 31.52 × 33.72 mm nominal. Its sheet lists a 15.5 mm flex width, 14.5 mm contact span and 0.30 ±0.03 mm tip. The [Hirose drawing](https://datasheet.lcsc.com/datasheet/pdf/b87be22e0cecc59ab77d96f3dce601d5.pdf?productCode=C597981), pages 4 and 14, gives a 19.1 mm body and 0.30 ±0.05 mm cable recommendation. The host land pattern spans 20.1 mm across anchors. Contact 1 sits at local x = −7.25 mm and contact 30 at +7.25 mm. Check the mating face, exposed fingers, stiffener, fold radius and pin 1 against the panel before committing to this socket. A pitch match is insufficient.
- Leave an optical path above `D101` for the top light pipe. Keep the panel and flex clear of the indicator, keys and reset access. Allow separate edge access for `J4`, `J5` and `SW1`. Keep both speaker leads off ground. Reserve space for the speaker, wiring and the eight key caps.
- Keep the battery away from the socket, hot components and the sensor opening. Check the socket nut, wire bend, seal, vent and pressure path against the [reference cartridge](../../../references/cartridge/cartridge.md). Leave `P101/P102` and the pack disconnected. The enclosure, battery size, speaker cavity and service fixture have no fixed dimensions here.

## Review status

The native design starts at `b68cdfb` and retains both original boards. The four [input manifests](inputs.sha256) bind `pocket-02` at `d9d9581` and `vape-14` at `599c18e` to this comparison. Both original verification scripts passed in clean copies. The 2c check compares the standalone exports with both source tables and checks the [changes](delta.csv). It checks every new pin, footprint contact set, native fitted part, supplier code and page. A passing electrical rules check does not check all electrical limits.

A separate interface review matched all 544 numbered pins to the export, including 22 intentional opens. It reproduced the panel conflict and termination counterexample. It found no additional pin changes necessary within the review scope. The revised host model passed a separate static check for menu authority, replay, counter overflow and recovery at `4ae2a3e`. The host check assumes trusted menu software and fresh boot identifiers for command acceptance. Neither review approved physical operation.

The [three new catalog records](newparts.json) match search, detail and part-page data. They cover `J2`, `U7` and `R22` on 2026-12-20 PT. The other parts reuse [game](../../../layout/stage-2b/pocket-02/catalog.jsonl) and [controller](../../../bom/stage-2a/vape-14/catalog.jsonl) evidence. Stock is not a reservation. `U101` needs Standard assembly. The supplier lists `U104` for through-hole assembly despite its surface-mount geometry. Check the feed, process, TM termination and pressure behavior before assembly. Recheck the `J2` thermal profile and terminal fit. No order files or new layout accompany this review.

**For your review only:** `U103` still owns the only normal timeout. The circuit has no independent timer or persistent service lock. The usb clamp cannot maintain a stop after cable loss. Firmware cannot establish independent shutdown with its own processor stalled. Keep those hardware decisions separate. No new protective hardware is in this revision. Existing battery, fault, temperature, charging and stored-energy holds remain open.
