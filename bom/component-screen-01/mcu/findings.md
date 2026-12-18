# control mcu · stage 1s · 18 dec 2026 pt

**keep `CH32X035G8R6` as the comparison part, not a cleared part. book zero savings.** the strongest alternative is `STM32C071KBT6` if independent watchdog clocking and an externally visible internal reset justify a port. [6][25][30] its only credible placement advantage here is one service resistor, `R1`, conditional on a different recovery path. the same resistor could instead move to a qualified external service fixture for the wch. [2][3] do not count both. `CH32X035C8T6` is the fallback if more pins or a separate peripheral bus matter. [1][16]

**first blocker: `U1.8` is not necessarily reset.** wch lists `USER.RST_MODE` bits 4:3 at `11b` (gpio, not external reset), and `IWDGSW=1` (software start). a blank or unverified part must not be assumed to follow `U17` as a reset input. the external logic still sees `RESET_N` if intact. the wch watchdog uses the same internal oscillator as the cpu; it is not another clock or another stop. [16][18][37]

## count the fitted packages, not the marketing functions

local evidence: [input hashes](inputs.sha256), [reference groups](fitted-by-model.csv), [replay](checks.txt), [placement arithmetic](delta.csv), [pin-by-pin comparison](mux-screen.csv). workspace `/home/fungj/projects/gameyboy-cart`, no git metadata available. `layout/stage-1-s/core-bom.csv` is byte-identical to `bom/stage-1-r1/core-bom.csv` (96 planned factory placements). that is not the current assembly. the controlling files are `layout/stage-1-s/review/bench-population.csv`, `review/omit.csv` and `board.json`.

- 161 unique bench placements; 8 disjoint omissions `J2 F1 Q2 Q3 U8 U6 L2 U5`. 169 positions if counting every electronics site, **not** a working or purchasable bom. `F1` is an open allocation. the 31 probes and `X1` are not factory placements. additional circuitry for unresolved functions is unknown.
- controller group = `U1 C1 C2 C3 R1` (5). show `U17 C29 R40` once beside it (3 shared reset placements). all cases retain that group and `C3`; if another lane owns supervision, assign it those three, never a second removal. every substitution replaces `U1` one for one, never a drop-in footprint.

| exact mcu | change vs 1s | group incl. shared reset | bench / all sites | disposition |
|---|---:|---:|---:|---|
| `CH32X035G8R6` | 0 | 8 | 161 / 169 | lowest disruption; reset, analog and recovery holds [1][2][16] |
| `CH32X035C8T6` | 0 | 8 | 161 / 169 | more pins, same dependencies [1][17] |
| `STM32C071KBT6` | −1 conditional | 7 | 160 / 168 | remove `R1` only with proven recovery; 0 if a bias is needed [6][21][30] |
| `STM32F042K6T6` | +4 | 12 | 165 / 173 | reject for placement and memory pressure [4][27][28] |
| `STM32F072CBT6` | +5 | 13 | 166 / 174 | reject for placement, even with dac and comparators [5][27][28] |

these are package-specific support scenarios, not measured minimums. even the conditional best is 40 above 120 on the disconnected bench or 48 above across all sites. no change to the safety assumptions. no credit for avoiding a crystal, external flash, usb series resistors, dedicated usb pull-up, programmer header or game processor: none is fitted now. [2][17][35]

**how counted.** both wch packages have one supply pair; retain local `C1` 100 nF, `C2` 4.7 µF and reset filter `C3` 100 nF (figs. 3-1, 3-9, 3-3). [1][17] `R1` 4.7 kΩ connects `DP` to otherwise bare `TP6` for service, not a permanent pull-up. the maker's `R5/S4` is the analogous circuit. a fixture-side bias needs safe access to `DP` and the correct referenced supply, not just an empty `R1` site: as drawn, omitting `R1` disconnects `TP6`. require cold boot, application-independent recovery and signal checks before considering that credit. [1][2][3]

`STM32C071KBT6` **without N** has one `VDD/VDDA` pair, no separate `VREF+` or `VDDIO2` pin. pin 20 is `PC6`; the N variant puts `VDDIO2` there instead. retain `C1–C3`. boot selection by option bytes and bare serial-wire debug contacts permit screening without `R1`. this is not automatic forced usb recovery of corrupt nonempty flash. [6] figs. 6, 14, 25, table 12; [25] §3.1; [30] §§4.3.2, 6.1.2–4.

both f0s: remove `R1`, budget one `BOOT0` bias in its place for a deterministic externally selectable boot. [27][28] add `VDDA` 10 nF + 1 µF and `VDDIO2` 100 nF + 4.7 µF. retain `C1–C3`. `F042K6T6` has one digital `VDD` (1), `VDDA` (5), `VDDIO2` (17); `F072CBT6` has two digital `VDD` (24,48), so add one more 100 nF, plus `VDDA` (9) and `VDDIO2` (36) as above. assumes `VBAT` (1) tied to supply, no backup source on f072. counts scale by bonded pairs, not the larger family diagrams. check analog supply sequencing and local bulk before any substitution. no new passives selected or priced. [4] figs. 6,13; [5] figs. 8,13; [27] fig. 1, §§5.4,6.2; [28] §§2.5,4.1.1.

## jlcpcb · live library check

18 dec 2026, pacific time. all five exact manufacturer entries: **jlcpcb source, extended, not preferred, `smtWeld` / `SMT`, “SMT Assembly”, “Economic and Standard”**. matched mpn, brand, code and all six price bands across model search, exact code and detail. public pages verify source, assembly and service. stock below is the lower of code search and detail (both agreed). no pooling similarly named parts, alternate suffixes or the zero-stock `JLCPCB Assembly` brand. [7] see detail and service in each row.

| maker / mpn | code | package | stock | detail pt | usd each at 5, part only | evidence |
|---|---|---|---:|---|---:|---|
| wch `CH32X035G8R6` | `C49118551` | QSOP28 | 903 | 10:49:32 | 0.5387 | [8][12] |
| wch `CH32X035C8T6` | `C29779902` | LQFP48 | 468 | 10:50:09 | 0.7226 | [9][13] |
| st `STM32C071KBT6` | `C42116633` | LQFP32 | 47 | 10:51:15 | 3.3966 | [19][20] |
| st `STM32F042K6T6` | `C69216` | LQFP32 | 296 | 10:50:12 | 5.5562 | [10][14] |
| st `STM32F072CBT6` | `C81720` | LQFP48 | 4,582 | 10:50:16 | 3.3478 | [11][15] |

[all three check times and minimums](jlc-review.csv); `<MPN>.json`, `<code>.json`, `detail-<code>.json` are filtered live records from `stock.py`. no reservation, board-level factory acceptance, lot identity, programming service, loading fees or delivered price verified. no consignment or hand fitting. the +$2.8579 c071 vs g8r6 comparison is mcu only. [7][8][19]

## pin feasibility and simultaneous use

[mux-screen.csv](mux-screen.csv) gives all 24 signal roles per package, physical pin numbers and actual 1s endpoints. only the g8r6 column is the existing board. other columns are simultaneous resource checks, not proposed wiring. `check.py` tests distinct physical pins, eight distinct digital input interrupt indices, no collisions with reset/debug/usb or dedicated boot bias, and the existing controller assignments. this is a manual datasheet transcription with automated consistency checks, not proof of timing, electrical margins or firmware behavior. [1][17][18] exact st figures below.

**1s g8r6.** 19 application pins = 2 analog, 8 digital inputs, 3 indicator outputs and 6 control outputs. plus two usb, two debug and one reset, leaving two unconnected pads. do not reuse the older r1 pin estimate. [1] model table, printed pp. 11,17,20; [17] §§2.1–2.3; local `board.json` lines 231–263.

- `1/28 PC19/PC18` are wch two-wire debug clock/data, `2/3 PC16/PC17` usb minus/plus, `6/7` supply/return, `8 PC3` reset option. `PC11/PC10` are internally joined to minus/plus respectively: leave those aliases floating inputs. boot samples `PC17` high at power-up. the serial loader also uses `PA2/PA3`, which here drive red and green; do not presume serial fallback will work with that loading. [1][2][3]
- `4 PA12/PC14` port flag and `5 PA13/PC15` charger status are **not** free usb-c configuration contacts. `20 PB1/PB5` is one draw observation. leave both halves of each status pair input-only and the pd transceiver disabled. its pins connect automatically on enable. port settings or a blanket initialization of “unused” pins could drive sensor or status lines. `21 PB6` sees combined okay. `14 PB0`, `22 PB7`, `23 PB8`, `24 PB9` cover button, two power-good flags and the second charger flag. selected input interrupt indices 12,13,1,6,0,7,8,9 do not clash; do not interpret aliases as independent observations. [1][17][18] §§8.2–8.3, table 8-11.
- `9/10 PA0/PA1` are adc channels 0/1. `11/12/13 PA2/PA3/PA6` support indication, optionally timer 2 channels 3/4 and timer 3 channel 1 under default mapping. only enable those channels, not all outputs. `15 PA4` rearm, `16 PA5` arm a, `27 PB12` arm b, `17/18 PA7/PB3` level selectors and `19 PB4` charge request remain separate. default spi collides with rearm, arm a, blue and selector 1. no free hardware i²c pair with usb and debug retained: `PA10/11` and `PA14` absent; other maps take usb/debug. wch also excludes i²c and adc 3/7/11/15 when the fifth digit from the end of the lot number is zero. channels 0/1 avoid that restriction. [1][17][18] §8.3.2.1.
- `25 PB10` can reserve default `USART1_TX` without flow control or synchronous clock; `26 PB11` stays unused, not a command channel. no game connection exists. future one-way isolation, powered-off drive and update ownership are separate work, not free placements. [1][18]

**c8t6.** same 48 MHz QingKe RISC-V, 62 KB flash / 20 KB ram, full-speed usb, four serial ports, spi, lot-conditional i²c, two advanced timers, one general timer, op amps and comparators. 46 gpio vs 26 and 10+1 vs 11+1 adc channels in the package matrix. reset moves to pin 7 `PA21/RST`, not `PC3`. `PC16/17` pins 32/33 retain usb aliases; `PC18/19` pins 34/37 keep debug. `PA12/13`, `PB1` now separate from `PC14/15`, `PB5`. `PA10/11` available for default i²c if lot permits; no pull-ups or extra bus assumed. smallest wch 20-pin options cannot fit the 24 signal roles. qfn `G8U6` is not the same pinout and lacks the `PC3` reset function. [1][17][22]

**st comparison.** all three can run usb device without a crystal using internal oscillator synchronization to usb frame timing. they have embedded d+ pull-up and line matching; budget full usb operation at 3.0–3.6 V. avoid alternate usb pin remaps. use `PA0/PA1` for adc, `PA11/PA12` for usb, `PA13/PA14` for debug. enable no extra clock pins. [4] §§3.19–21, table 65; [5] §§3.21–23, table 70; [6] §§3.20–21, table 67. for c071 specifically the usb oscillator is `HSIUSB48`; stop/standby disables it, so verify suspend and reacquisition. [30] §2.3.

- `C071KBT6`: Cortex-M0+, 128/24 KB flash/ram, 2 usarts, 2 spi, 2 i²c, 12-bit adc, advanced plus general timers, 2 KB usb packet memory. pins 22/23 usb, 24/25 debug, 6 reset. the screen leaves `PA3–6 PB6/7` unused. `PB6` can be a future transmit-only reserve but is used by the rom i²c loader; keep the observer absent. [6] tables 2,12–16; [21] table 17.
- `F042K6T6`: Cortex-M0, 32/6 KB, two usarts, can, timers and usb. pins 21/22 usb, 23/24 debug, 4 reset, **31 `PB8-BOOT0`**, not `PF11` on this package. only `PB6/7` left after reserving boot, both loader pins. `F072CBT6`: Cortex-M0, 128/16 KB, four usarts, two each spi and i²c, can, timers, two dac channels and two comparators. usb 32/33, debug 34/37, reset 7, boot 44. its dac outputs share `PA4/5`, allocated to rearm and arm a in this capacity check. even a remap would not validate replacing the feedback network or independent monitors. [4] tables 2,13; [5] tables 2,14; [21] §§16,19.

## reset, recovery and fault boundaries

**wch.** power-on/down reset is built in; typical rising/falling thresholds 1.8/1.78 V are not guaranteed valid-usb thresholds (usb 3.0–5.3 V). the programmable voltage detector needs software. system clock initially uses the internal 48 MHz oscillator divided by six. most gpio reset to floating input, not driven low. debug is active. the on-chip usb clock and configurable pull-up explain the low parts count, not compliance across temperature, hosts or supply dips. [17] §§1.4.5,1.4.11,1.4.17, tables 3-2,3-4,3-9; [18] §§8.2–8.3; [35].

`CH32X035RM` v2.0 §20.5 table 20-4 shows `00` for reset function and `11` for gpio. vendor header also defines intermediate enable/delay codes outside that table's two explicit cases. [16][37] verify exact silicon, tool defaults, option readback, masking time and cold reset; do not infer a shipped configuration from a symbol or header. no demonstrated wch internal watchdog-reset pulse out to `RESET_N`. the 12-bit watchdog counts `HSI/1024`; the window watchdog uses the bus clock. debug can freeze counting. the low-power note requires the oscillator for watchdog resets, and stop/standby can retain pin states. standby typical 530 µA with watchdog versus 51 µA with watchdog and auto-wakeup disabled, not board measurements. [17][18][36]

**c071.** most pins analog high impedance at reset, debug data pulled up and clock down. `PF2-NRST` factory bidirectional with reset holder; internal resets can pull the external net low. check all receivers, rise time, contention, external supervisor and startup with `C3`, not just the internal pulse. factory options select software watchdogs, configurable brownout reset disabled (power-on/down reset still present), and boot via option bits, not `PA14-BOOT0`. the 12-bit watchdog uses separate 32 kHz internal rc; window watchdog uses system clock. both can freeze in debug. `PA14` is also debug clock, and debugger access can override pin-selected boot until power cycling. [6] §§3.5,3.7,3.15, table 12; [25] §§3.1,4.4,4.7.6,6.1.2,8.3.1, tables 9,18; [30] §§4.3,6.1.

**rom is active code.** c071 empty flash can enter system memory. the loader refreshes an enabled hardware watchdog and configures serial, i²c and spi pins before usb selection. `PA6` spi transmit can go high: exclude it from commands. the capacity check keeps all six controls outside the listed loader bus pins, but indicator loads on `PA2/7/9` and a button on `PA10` can affect recovery or show a misleading state. v13.1 has an empty-check reset crash limitation. prove recovery with bad nonempty flash, an interrupted update, cold power, debug attached/detached and inaccessible application. revision z errata also cover a missed adc overrun flag and premature usb transfer-complete indication. [21] §§8.1–8.3, tables 17–18; [29] §§2.5.1,2.11.1.

**f0.** floating inputs except specified functions, debug pulls, power-on/down reset, externally visible reset, boot pin selected at delivery, software-start watchdog. [27][28] independent 40 kHz rc watchdog and bus-clock window watchdog, both debug-freezable. f042 has empty check; do not carry it to f072. both support rom usb download but serial recovery can take `PA14` away from debug. check f042 loader loading on `PA9/10/15`, including the bench `BRK_PG` pull-down; neither alternative is recovery-qualified. [4][5] §3.5 and watchdog subsections; [21] §§16,19. boot and reset: [27] §3; [28] §§2.5,4.1.1,6.1.

## adc and toolchain checks

`RN2` is a single four-element 100 kΩ 1% array, nominal two 1:1 dividers from `BAT` and `OUT` (`R1-060`, `board.json`); verify element pairing. nominal source resistance is 50 kΩ, up to 50.5 kΩ if both elements are high. `C30/C31` 100 nF to ground give 5 ms nominal time constant; ideal full-scale step to half a 12-bit count takes 45.05 ms. this is a first-order model, not guaranteed measurement latency. [checks](checks.txt)

- wch table 3-24 gives only 6.14 kΩ at 8 MHz, 11 cycles. table 3-25 error data are at 5 V, 3 MHz and under 10 kΩ. the fitted capacitors can supply transient charge, so this is not a bare 50 kΩ source or a proven failure. conversely, ideal sharing of a full-scale step with the stated 21 pF sampling capacitor would shift a 100 nF reservoir by about 0.86 count before recharge. as a sensitivity check, 2 µA through 50 kΩ would shift a reading by 100 mV. table 3-13 gives that general input leakage magnitude, not an adc-specific prediction. verify alternating channels, leakage, capacitor tolerance, source changes, reference and actual required error. [1][17] §3.3.16.
- c071 table 57 reaches 50 kΩ at 35 MHz and 160.5 cycles, f042/f072 tables 55/58 show 50 kΩ at 14 MHz and 55.5 cycles. no guaranteed tolerance headroom from those rows; retain the filters. these are sampled observations, not two simultaneous converters or a fault latch. [4][5][6]
- more urgent: wch table 3-1 sets an absolute input ceiling of `VDD+0.3 V`. with logic off, an ideal half-divider driven above 0.6 V would exceed 0.3 V if unclamped. a clamp conducting instead could back-power the rail. resolve `BAT` present with `V33` absent, residual `OUT`, live usb and fixture injection before treating the count as complete. no unspecified clamp current allowance or powered-off tolerance assumed, including on st. [17]

wch: maker `MounRiver Studio`, `WCH-Link` two-wire serial debug, `WCHISPTool` usb/serial, and published peripheral examples. [3] pp. 5–12; [22][31] see usb device, watchdog and option definitions. [35][36][37]

st: `STM32CubeIDE` gcc/llvm, `ST-LINK` with gdb server or openocd, and family driver packages. [23][24][26] checked exact device headers. [32][33][34] rom usb firmware upgrade support is documented separately. [21] these are documentation/source checks, not successful builds or proof of a board-specific usb stack, tool availability in production, signed updates or verified firmware.

## no additional credit

- `U17 C29 R40` supervise a shared net into `U20.1 U23.1 U24.13 U25.10` as well as `U1.8`. retain `R61 R30 R31 R17 R18 R39` external low biases. `PB12` lacks even a controlled internal pull-down. no credit against `RN1 RN2 C30 C31 R48 R49 R10–R12`, `U4` shared rail, `U7` level switching or external interruption, temperature, timeout, lockout and charge paths. `R19/R45` are absent-driver bench biases; powered status interfaces require requalification. [17][18]; `pincheck.py`, `netlist.py` lines 41–104.
- keep `J1 U2 C4 C5 D1 R2 R3 Q1 R4 R5 R44`. configuration contacts, port protection, powered bus veto and physical insertion are different functions. `CABLE_FREE` has `R44`, `TP24`, `U20.2` and `U23.2` only. `K1` is a comment/requirement, not fitted. no mcu detects an unpowered plug by enumeration. prohibit operation throughout cable presence, boot, programming, reset and fault. [1][17][18]; `netlist.py` lines 94–104.
- one dedicated controller, no game authority. button only changes one of three regulated selections at idle; refuse and indicate unavailable levels. draw only, no preheat. a single chip can affect both arms and rearm. `DRAW_SENSE`/`OK_SENSE` observe votes through `R49/R48`, not actual `STOP_A/B` or current. firmware verification would not establish immunity to a common package, supply, clock or ground fault. `review/receiver-gate.txt` still reports both commands in 8 of 1,134 negative 1s cases; `review/ground-holds.txt` includes loss of `U1.7`. require separate physical shutdown, retained fault inhibition and measured interruption/restart evidence. no hardware tested. keep battery and heater disconnected. do not order.

## evidence key

run `sha256sum -c inputs.sha256` then `python3 -B check.py` here for the offline screen. numbered files correspond to the sources below: `N.pdf`, `N_<one-based PDF position>.txt` and selected `.png` renders; `N.meta.json` records URL, time and original hash. `1` and `16` are wch originals. [1][16] `17` and `18` are english mirrors with different pagination. [17][18] prefer the original, especially the lot note. st f072 file metadata names f078, but the visible title, body, pin tables and document number are `STM32F072x8/xB`, `DS9826 Rev 6`. [5] [quote index](quotes.json) · [ledger](ledger.json)

## Sources

[1] https://file.wch.cn/download/file?id=443
[2] https://raw.githubusercontent.com/openwch/ch32x035/af1c85f9dada11d71ceaa8866b8874399567e97e/EVT/PUB/CH32X035SCH.pdf
[3] https://raw.githubusercontent.com/openwch/ch32x035/af1c85f9dada11d71ceaa8866b8874399567e97e/EVT/PUB/CH32x035%20Evaluation%20Board%20Reference-EN.pdf
[4] https://www.st.com/resource/en/datasheet/stm32f042k6.pdf
[5] https://www.st.com/resource/en/datasheet/stm32f072cb.pdf
[6] https://www.st.com/resource/en/datasheet/stm32c071kb.pdf
[7] https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2
[8] https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C49118551
[9] https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C29779902
[10] https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C69216
[11] https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C81720
[12] https://jlcpcb.com/partdetail/C49118551
[13] https://jlcpcb.com/partdetail/C29779902
[14] https://jlcpcb.com/partdetail/C69216
[15] https://jlcpcb.com/partdetail/C81720
[16] https://file.wch.cn/download/file?id=445
[17] https://ch32-riscv-ug.github.io/CH32X035/datasheet_en/CH32X035DS0.PDF
[18] https://ch32-riscv-ug.github.io/CH32X035/datasheet_en/CH32X035RM.PDF
[19] https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode=C42116633
[20] https://jlcpcb.com/partdetail/C42116633
[21] https://www.st.com/resource/en/application_note/an2606-STM32-microcontroller-system-memory-boot-mode-stmicroelectronics.pdf
[22] https://raw.githubusercontent.com/openwch/ch32x035/main/README.md
[23] https://github.com/STMicroelectronics/STM32CubeC0
[24] https://github.com/STMicroelectronics/STM32CubeF0
[25] https://www.st.com/resource/en/reference_manual/rm0490-stm32c0-series-advanced-armbased-32bit-mcus-stmicroelectronics.pdf
[26] https://www.st.com/resource/en/user_manual/dm00629856.pdf
[27] https://www.st.com/resource/en/application_note/an4080-getting-started-with-stm32f0x1x2x8-hardware-development-stmicroelectronics.pdf
[28] https://www.st.com/resource/en/reference_manual/rm0091-stm32f0x1stm32f0x2stm32f0x8-advanced-armbased-32bit-mcus-stmicroelectronics.pdf
[29] https://www.st.com/resource/en/errata_sheet/es0618-stm32c071x8xb-device-errata-stmicroelectronics.pdf
[30] https://www.st.com/resource/en/application_note/an5673-getting-started-with-stm32c0-series-hardware-development-stmicroelectronics.pdf
[31] https://api.github.com/repos/openwch/ch32x035/git/trees/af1c85f9dada11d71ceaa8866b8874399567e97e?recursive=1
[32] https://raw.githubusercontent.com/STMicroelectronics/cmsis-device-c0/main/Include/stm32c071xx.h
[33] https://raw.githubusercontent.com/STMicroelectronics/cmsis-device-f0/master/Include/stm32f042x6.h
[34] https://raw.githubusercontent.com/STMicroelectronics/cmsis-device-f0/master/Include/stm32f072xb.h
[35] https://raw.githubusercontent.com/openwch/ch32x035/af1c85f9dada11d71ceaa8866b8874399567e97e/EVT/EXAM/USB/USBFS/DEVICE/CompatibilityHID/User/ch32x035_usbfs_device.c
[36] https://raw.githubusercontent.com/openwch/ch32x035/af1c85f9dada11d71ceaa8866b8874399567e97e/EVT/EXAM/IWDG/IWDG/User/main.c
[37] https://raw.githubusercontent.com/openwch/ch32x035/af1c85f9dada11d71ceaa8866b8874399567e97e/EVT/EXAM/SRC/Peripheral/inc/ch32x035_flash.h