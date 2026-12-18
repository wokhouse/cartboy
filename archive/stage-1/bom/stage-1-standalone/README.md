# stage 1 · standalone controller research

17 dec 2026, pacific time · **decision study, not a replacement bom**

**test a dedicated local controller first.** keep the `RP2354A` off the first test board. a local controller can own the button, indicator and ordinary policy, while separate hardware can refuse a start and interrupt a fault. the future game processor can receive status without having authority over any of those functions. this is a separation of responsibilities, not evidence that fewer safety parts are needed.

[priced screen](screen.csv) · [catalog snapshot](catalog.json) · [cost and pin-count checks](results.txt) · [working bom](../mm510-v2-16-pouch/core-bom.csv) · [earlier fault study](../simplification-01/README.md)

## what the candidates actually cover

| option | useful evidence | why not adopt it now? |
|---|---|---|
| `JSC0850` / `JSC7850` | closest fixed-function lead for observation. champic lists a valid-airflow output, no draw during charging, a selectable limit and selectable constant **average** voltage.[21] | no exact jlcpcb search hit. the table does not say whether selections are factory options or runtime settings. no proof of three regulated levels, a fresh-draw requirement after cutoff or a lockout for the entire time a cable is present. |
| `AK1081` | programmable front end with hardware regulation modes, sensor processing, charging and a local processor.[7][8] | no exact jlcpcb hit. the manual describes a software-requested start and writable timeout source (§§6.1, 6.13). a hardware mode is not an immutable shutdown. no verified programming or procurement path.[7] |
| `NSL0100` | integrates sensor processing, switching, charger, one indicator and protection. §7.3 gives bounds for timeout.[5] | §§6–8 give no documented level-select input, rgb interface or dedicated actual-output status. the summary lists 650 mA charging but the characteristics table shows 500 mA typical, 580 mA maximum. do not design to either without resolving this. brand and process hold below.[24][25] |
| `NSL2020B` | distributor describes automatic detection, charging, indication and output control.[6] | no verified full data sheet for the exact listings in this pass. no assumed equivalence to `NSL0100` or across brands.[31][34] |
| `EA3301` | inexpensive integrated switch, charging and sensor detection.[4][30] | §5 shows one indicator and no user level selection. §8, printed page 3, has a typical timeout only. no maximum there. the sensor input is specified by capacitance, not a logic-level switch.[4] |
| `BT8929DB` / `BT909DB` | published operating descriptions distinguish charging from drawing.[9][10] | they explicitly pause charging to allow a draw, then resume charging. that violates the proposed cable-present rule. the distributor codes `C42443494` and `C42443495` did not surface in the factory search. |
| `EC0051H` | specifies release before restart after timeout.[22] | button-operated, shared key/indicator function. this is not the requested draw-only interface. no exact factory search hit. |
| `DNA Go` | finished control module with a multicolor indicator.[11] | evolv explicitly says it is not intended for replaceable batteries. that rules it out even before assessing preheat and draw sensing.[11] |

**commercial precedent:** the `CCELL Sandwave` advertises three levels and inhale activation. the `Palm Pro` also offers preheat, which this board excludes. neither product page establishes the underlying circuit or cutoff behavior. `TH2-EVO` is a nominal 1.4 Ω reference cartridge, not an operating envelope.[23][12][13]

**load check:** the `AK1081` manual specifies average output voltage (`VAVG`) with a 1 kΩ test load (§15.2, printed p. 74, pdf p. 79).[7]

that does not establish regulation at the nominal 1.4 Ω of the `TH2-EVO`. require load-specific evidence before treating this part as a substitute for the regulator.[13]

**one important distinction:** a pressure event is not evidence of output. a status lamp can also mean charging, a fault or startup. the game must not infer delivered power from either signal. a separate observation of actual output is required before calling it active.

## first bench candidate

**`CH32X035G8R6`, `C49118551`, QSOP28** — general-purpose wch microcontroller, not a vape controller or safety device. the exact model has 26 input/output lines, built-in flash, timers, analog inputs and native usb device support.[1][2][38]

the factory search and detail both returned 960 at $0.5387 each for five. the page lists surface-mount assembly on both economic and standard service.[37]

- **why this suffix:** the `G8U6` costs $0.0032 less but does not expose the same external reset function.[35][38] wch restricts the `PC3` reset option to the QSOP28 and TSSOP20 packages. verify reset configuration, service-tool support and startup with the actual lot. the v2.0 distributor copy and v2.3 manufacturer manual agree on the restriction.[2][3][38]
- **pin budget:** do not count internal aliases as extra pins. preserve debug, reset, usb data/boot and both configuration-channel pads, and leave one internally shared pad unused. this reserves 8 of 26. the [feature list](check.py) needs 19 more lines, but only 18 are available. moving all three charger-policy controls to autonomous port hardware would leave 16 requests and two spare, before pin assignment. that hardware is not selected or priced. alternatively, omit the future transmit line on the first board: 18 of 18 and no margin. neither count proves routing. check channel and lot restrictions, including the manufacturer’s analog and serial-bus caveat, before assigning pins.[2][38]
- **power:** table 3-8 reports a typical **530 µA** standby current with the independent watchdog enabled versus **51 µA** with both watchdog and automatic wake disabled.[2] neither is a board measurement or maximum. do not use the lower number to promise battery life. measure sleep, wake and fault behavior together.
- **programming:** a usb peripheral is not proof of reliable in-system recovery. the boot detector shares the positive data pad. vendor support describes usb programming on the family. confirm entry from a blank or broken application, battery-only power cycling, cable insertion at boot and recovery through separate debug contacts. do not copy the raspberry pi termination or recovery network.[2][18][38]

**alternate paths.** if native usb programming can wait until the gaming revision, `MSPM0C1104SDGS20R` ($0.6380) offers a two-wire debug path, but only 18 general-purpose lines before reserves. it is not a pin-for-pin fallback.[14][26]

`STM32C071F8P6` belongs to a family with usb firmware download documented by st; check exact package feasibility.[19][20] the factory screen showed 10 at $2.2427, so it is not the first cost or availability choice.[33]

## cost of separation

usd per board at the five-board consumption tier. [replay](results.txt) pools codes after deleting only the original `control` rows. it retains the original usb, logic supply, charger, regulation, sensor and protection allowances. it does not assume all retained items are electrically reusable.

| comparison | priced portion |
|---|---:|
| original catalog electronics | $15.6278 |
| original less 23 raspberry pi control placements | $13.5483 |
| retained lines plus `G8R6` silicon only | $14.0870 |
| original with both processors, extra silicon only | $16.1665 |

**$1.5408 is gross headroom on the first board, not net savings.** the later two-processor version adds $0.5387 in silicon over the original before any interface work.[37] new support components, firmware service, status isolation, power budgeting, port control, unresolved protection, socket, harness, seals, protected pouch, fabrication, assembly and fees are not priced here. the old parts screen and the new lookups are not simultaneous. no new safety or charging deletion is credited.

## subsystem boundary

1. **standalone first.** local logic handles idle-only selection, the rgb indicator, ordinary timeout and refusal when the requested level is unavailable. the button never initiates the load. no preheat. preserve the working list's separate, protected, replaceable single pouch with keyed temperature lead and the upright `MM510 V2 Squonker` ref `624`. no game processor, display or controls are needed to test any of this.
2. **shutdown must not depend on either processor.** require a physical fresh event, a non-extendable independent limit and maintained shutdown after expiry. separately require persistent short-fault lockout, independent cell and local thermal limits, actual interruption and safe defaults through reset or loss of power. firmware, a single timer pulse or a retrying converter is not the proof. a new draw is not fault clearance. the previous [desktop traces](../simplification-01/results.txt) demonstrate the logic problem, not safety of an implementation.
3. **one data owner.** the first board should support charging and local usb service through the shared receptacle. cable presence must force shutdown even after charging finishes and during recovery. verify permitted current, suspend, dead pack and charger timer behavior without game code. the existing charger has current modes and standby, not automatic proof of source authorization.[16] on the gaming revision move the external data pair exclusively to the `RP2354A`, retaining separate local debug access. never parallel the two data interfaces.
4. **one-way observation later.** propose a physically unidirectional status stream from local controller to game. it has no commands, acknowledgment, shared reset, mode pin or path to the local updater. report selected and available level separately, plus draw detected, output confirmed, cable present, charging and fault. missing or stale data means unknown. require independent hardware exclusion in unrestricted game mode; a game software flag cannot enforce it. verify no reverse drive or supply through the link with either side off, stuck or misconfigured. shared battery droop, heat and ground shifts remain coupled even with one-way data.

## what would change the decision

- **sourcing decision:** [jlcpcb sourcing and assembly are required](../../README.md#confirmed-design-choices). the saved [catalog search](catalog.json) returned no matches for `JSC0850`, `JSC7850` or `AK1081`. keep them as references only. `CH32X035G8R6` (`C49118551`) remains the first bench candidate, not an approved substitution.[37]
- **fixed-function reconsideration:** require an exact jlcpcb assembly code and compatible process before considering another controller. require evidence for three runtime setpoints, regulation tolerance and behavior when unavailable, a cable interlock, status meaning, fault latching, timeout and release behavior.
- **before committing a controller:** resolve the charger policy and real signal assignment, or choose a larger controller. verify a separate recovery path, the reset state of every control and the ability to start with no observer. prove charge-temperature sensing for the chosen pack separately from independent discharge-temperature protection.
- **first physical check:** use a current-limited supply, simulated pack and inert load only. keep the cartridge and live pouch disconnected. validate the socket pressure path and release, false edges, failed sensor, stuck requests, timeout while held, reset, removal and reinsertion, a persistent load fault, and cable and game transitions. measure actual residual current and any restart pulses, not just software flags. no physical tests were run here. system safety review must also cover mechanical, heating, charging and battery behavior.[17]

## manufacturing evidence

[jlcpcb screen](screen.csv) · [34 saved query results and 14 detail checks](catalog.json) · [verified quotations](evidence.json)

the public **wave soldering** labels agree with the factory records’ `manualWeld` / `THT` classification but do not confirm surface-mount reflow. the affected codes are:

- both `NSL0100` listings.[24][25]
- both `NSL2020B` listings.[31][34]
- `EA3301` and the existing draw switch.[30][28]

the ytl sheet describes reflow and a digital output. resolve its drawing conflict and pressure port, or qualify a replacement. don't assume a raw sensor interface accepts this switch.[4][5][15]

exact-code stock is the smaller of search and detail. price bands matched across both responses. public pages confirmed identity, package and service, not a checkout quote. unmatched means no result in this search, not that a part cannot be obtained anywhere. never pool the two manufacturer labels. the two lower-pin-count price checks (`STM32C011F6P6` and `CH32V003F4P6`) are not qualified designs.[27][29]

the csv also retains price-only checks on `MSPM0L1306SRGER` and `CH32X035C8T6`.[32][36]

run `python3 -B bom/stage-1-standalone/check.py` at the project root. it checks the frozen inputs, catalog comparisons, pooled costs and resource arithmetic without the network. the silicon and block comparisons are calculations from data sheets and catalog observations, not test results or release approval.

Sources:
[1] https://www.wch-ic.com/products/CH32X035.html — wch · CH32X035 family
[2] https://ch32-riscv-ug.github.io/CH32X035/datasheet_en/CH32X035DS0.PDF — wch · CH32X035/X033 v2.3, model table, §§1.4 and 2.2, table 3-8 (mirror)
[3] https://datasheet.lcsc.com/datasheet/pdf/3d258abe49220ff38286044402639ba5.pdf?productCode=C7437027 — wch · v2.0, model table for C7437027
[4] https://datasheet.lcsc.com/datasheet/pdf/f936c55aee08c3207f95fca216b5f4c3.pdf?productCode=C47325383 — everanalog · EA3301 v.02, §§1, 5, 8
[5] https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2506041705_WXNSIC-NSL0100_C49023247.pdf — nsic · NSL0100 v2.0, §§1–2, 6–8
[6] https://item.szlcsc.com/51382269.html — szlcsc · NSL2020B catalog description
[7] https://www.gdzhianxin.com/uploadfile/file/20260319/1773912825758545.pdf — AK1081 · manufacturer-hosted manual, §6.13 / p. 27
[8] https://www.gdzhianxin.com/index.php?a=show&c=index&catid=106&id=253&m=content — 智安芯 · AK1081 product page
[9] https://datasheet.lcsc.com/datasheet/pdf/807dcbf9c79aa4342e14a0dd341bda8f.pdf?productCode=C42443494 — BT8929DB · operating modes
[10] https://datasheet.lcsc.com/datasheet/pdf/96880486073e1067a2e980af8ff0be4e.pdf?productCode=C42443495 — BT909DB · v1.1, operating modes
[11] https://www.evolvapor.com/products/dnago — evolv · DNA Go product restrictions
[12] https://www.ccell.com/battery/palm-pro — ccell · Palm Pro features
[13] https://www.ccell.com/cartridge/th2-evo — ccell · TH2-EVO specifications
[14] https://www.ti.com/lit/ds/symlink/mspm0c1104.pdf — ti · MSPM0C110x datasheet, device comparison, §9.1
[15] https://file.icallin.com/static/lcsc/documents/2026-01-22/fa2eb09bb983524a9b942efd66802ecb.pdf — ytl · YLLCGQ-01-2718-DA1, pp. 1–4
[16] https://www.ti.com/lit/ds/symlink/bq24079.pdf — ti · BQ2407x, table 7-2
[17] https://www.ul.com/services/e-cig-and-vape-mod-battery-and-electrical-certification — ul solutions · scope of UL 8139
[18] https://wch.cn/bbs/thread-153955-1.html — wch community · accepted answer (family-level lead only)
[19] https://www.st.com/resource/en/application_note/an2606-STM32-microcontroller-system-memory-boot-mode-stmicroelectronics.pdf — st · AN2606, STM32C071xx boot mode
[20] https://www.st.com/en/microcontrollers-microprocessors/stm32c071f8.html — st · STM32C071F8 features
[21] https://www.champic.com.cn/qlcgqasic — champic · JSC0850 and JSC7850 comparison rows
[22] https://www.hotchip.com.cn/ec0051h — hotchip · EC0051H, function and pin descriptions
[23] https://www.ccell.com/battery/sandwave — ccell · Sandwave features
[24] https://jlcpcb.com/partdetail/C49023247 — jlcpcb · NSL0100 / C49023247
[25] https://jlcpcb.com/partdetail/C53463335 — jlcpcb · NSL0100 / C53463335
[26] https://jlcpcb.com/partdetail/C41936040 — jlcpcb · MSPM0C1104SDGS20R / C41936040
[27] https://jlcpcb.com/partdetail/C5456198 — jlcpcb · STM32C011F6P6 / C5456198
[28] https://jlcpcb.com/partdetail/C49230424 — jlcpcb · YLLCGQ-01-2718-DA1 / C49230424
[29] https://jlcpcb.com/partdetail/C5187096 — jlcpcb · CH32V003F4P6 / C5187096
[30] https://jlcpcb.com/partdetail/C47325383 — jlcpcb · EA3301 / C47325383
[31] https://jlcpcb.com/partdetail/C53463336 — jlcpcb · NSL2020B / C53463336
[32] https://jlcpcb.com/partdetail/C19189323 — jlcpcb · MSPM0L1306SRGER / C19189323
[33] https://jlcpcb.com/partdetail/C43650205 — jlcpcb · STM32C071F8P6 / C43650205
[34] https://jlcpcb.com/partdetail/C49021832 — jlcpcb · NSL2020B / C49021832
[35] https://jlcpcb.com/partdetail/C7437027 — jlcpcb · CH32X035G8U6 / C7437027
[36] https://jlcpcb.com/partdetail/C29779902 — jlcpcb · CH32X035C8T6 / C29779902
[37] https://jlcpcb.com/partdetail/C49118551 — jlcpcb · CH32X035G8R6 / C49118551
[38] https://file.wch.cn/download/file?id=443 — wch · CH32X035/X033 v2.3, model table, pp. 11, 17, 20, 34
