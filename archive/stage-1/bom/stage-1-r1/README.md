# gameyboy-cart • stage 1 / r1

**engineering parts list • order blocked** · 17 dec 2026, pacific time

[full workbook](core-bom.xlsx) · [full csv](core-bom.csv) · [non-passive view](non-passive-bom.md) · [cost by code](five-board-cost.csv) · [open checks](holds.csv)

the standalone version uses a local controller, no game processor and no preheat. the button changes levels only when idle. the design must refuse an unavailable level and indicate it. a later game processor can observe status, not create a request or clear a fault. the proposed references identify budgeted packages; they do not describe an electrically verified schematic.

**first blocker: U5.** the maker describes reflow and a surface-mount sensor. the test-terminal definition and the drawing must also be reconciled.[20]

jlcpcb lists `C49230424` for wave soldering. the [factory record](assembly-stock.json) says `manualWeld` / `THT`. the price is included to show the exposure, not permission to fit it by hand. obtain confirmation of the exact process, pad assignment and pressure-port stencil or replace it before layout.[21]

## what the parts cost

| priced scope | one board at five-board tiers | five boards |
|---|---:|---:|
| jlcpcb electronics including header and held sensor | $12.3726 | $61.8630 |
| pack, receptacle and three contacts | $25.5000 | $127.5000 |
| **known usd subtotal** | **$37.8726** | **$189.3630** |
| separate socket | £7.00 | £35.00 |

these are consumption prices, not an invoice. final socket wiring, pressure seals, pouch retention and thermal interface are unpriced. extra circuitry may be needed to meet the open requirements. fabrication, assembly, loading fees, inspection, tooling, shipping and tax are excluded. there is no order quantity commitment or stock reservation.

**96 planned factory placements / 46 codes.** 24 non-passives and 72 passives, including two resistor arrays counted as two packages. 16 basic, 29 extended and one preferred extended code. all 46 have price and quantity evidence; 45 list surface-mount assembly. the remaining sensor is not cleared. eligibility for either service on a real board remains unverified.

against the [previous reference](../mm510-v2-16-pouch/core-bom.csv), the priced board list goes from 119 to 96 placements and $15.6278 to $12.3726. [by subsystem](comparison.csv), the decrease is 23 placements and $3.2552 per board. scope changed: r1 adds the board-side battery connector, thermal window, port protection and fault-memory allowance. this is not a like-for-like delivered saving. it omits the game subsystem rather than claiming the later combined device will cost the same.

## where integration helped

- **U1 — `CH32X035G8R6`.** one controller for usb, indication, settings and diagnostics. no external flash or crystal in this revision. the manufacturer specifies 26 general-purpose pins for this package. keep the dedicated bypass pair; the reset option is suffix-specific.[1]
- **recovery.** the exact evaluation schematic and download guide support the service bias and bare fixture contacts. the earlier rp termination pair is not copied. test usb signal integrity, reset, a blank application and service without a functioning user button.[2][3]
- **U3 — `BQ25185DLHR`.** combines the single-cell charger, power path, temperature input, safety timer and input/voltage programming. the system output is budgeted for logic, not as the load safety switch.[4]
- **U4 — `TPS63031DSKR`.** fixed logic voltage eliminates the external feedback pair. figure 6 is the basis for the reduced capacitor bank. verify actual capacitance, startup, load, inductor and losses.[5]
- **why not combine U3 and U4?** `BQ25190YBGR` has an integrated buck-boost, but its reset voltage is 4.8 V and its enable is in the power-up sequence. it cannot directly provide the required 3.3 V rail at reset. relying on the processor it powers to correct that setting would be circular.[6]
- **U2 and D1.** `TPD6S300RUKR` covers both configuration channels and data-line static protection. its unpowered termination function is not a permanent substitute for the normal configuration resistors. `C4` is a distinct 50 V part.[7]
- `TPD1E10B06DPYR` is a separate bus transient clamp. no claim of sustained overvoltage interruption or valid source-current negotiation follows from its rating.[8]
- **RN1 and RN2.** two four-resistor packages replace eight individual placements for indication, button bias and analog observation. confirm element pairing and routing. neither array may supply both independent shutdown paths.[28][29]
- **U10/U11 and U13/U14.** a dual memory part and a quad gate package are allocated to each of two stop paths. the intent is to retain a fresh-event decision separately from fault history. one package for both final drives could defeat both stops with one failure. gate capacity and input conditioning alone do not prove a safe implementation.[25][26]
- **U15.** the dual monitor handles two different voltage observations in one device. its inputs are not two redundant monitors. the previous trip network remains a review value pending tolerance and hysteresis checks.[27]

## battery and final assembly

`CU-J484` is the preferred **conditional** battery selection. the supplier returned product 6172, open 22 AWG leads, $25.24 for one or $24.48 each at five, with a 10 kΩ thermistor and protection board. this is not `CU-J484-V1` or `PR-CU-R512`. those connector options have lower stated current limits. require a pack drawing confirming a single physical cell, thermistor curve, lead rating and protection response before use.[9]

the finished pack lists a 4 A maximum and 2.75 V cutoff. the separately linked cell lists 3.0 V cutoff and specifies 0–45 °C at its maximum discharge rate. these may refer to different limits. neither a protection-board label nor the bare-cell table establishes the usable finished-pack envelope. do not use the lower cutoff as an operating permission.[9][10]

**J2** is a jlcpcb-fitted, three-position vertical `436500324`. the matching receptacle series is `43645`. check height and retention before committing the footprint.[11][12]

**X3–X6** are a polarized locking housing and three tin contacts outside the board assembly. molex lists polarization but no unique keying. if other plugs can mate incorrectly, require distinct mechanical keying before acceptance. check the actual cable insulation, rated tooling, crimp pulls, cavity assignments and contact temperature.[13][14]

the housing is budgeted at $0.42 and contacts at $0.20 each, without assuming a quantity discount for contacts.[15][16]

**X1** retains the modmaker 16 mm squonker kit, ref `624`, at the supplier’s £7.00 listing. verify shipping eligibility, pin force, nut clearance, electrical contact and pressure transfer. the [mechanical notes](../../README.md#selected-socket) still apply.[17]

## battery protection: direct temperature input fails the limit check

the pack listing says 4 A **maximum**, not confirmed continuous. it gives 2.45 A maximum charge versus 2 A on the linked cell page. resolve these limits for the actual lot.[9][10]

the pack links to the `PCB-S1A6` protector. its own 5 A continuous rating does not extend the pack rating. it automatically recovers from shorts, so it cannot provide the required persistent shutdown.[31]

the supplier’s linked thermistor is a 10 kΩ negative-temperature-coefficient sensor. both headers of the linked scan show 3450 K ±1% for the temperature coefficient `B25/85`; the charger reference is 3435 K. a nominal resistance match is insufficient. confirm the delivered sensor before relying on this screen.[32][33][4]

| bare thermistor input • desk check | thermistor range | calculated charger input | charger entry threshold | conclusion |
|---|---:|---:|---:|---|
| hot, 45 °C | 4.7480–5.2008 kΩ | 173.30–205.43 mV | falling, 105–125 mV | no hot trip by this boundary |
| cold, 0 °C | 25.531–28.606 kΩ | 931.88–1129.94 mV | rising, 957.5–1057.5 mV | cold trip not guaranteed |

calculation uses the 36.5–39.5 µA adapter-present bias times the scanned resistance limits, without compensation or parasitics. at 45 °C even the lowest calculated value is 48.30 mV above the highest hot-entry threshold. this is a failure of the **uncompensated input alone**, not a measurement of the assembled system.[4][33]

keep the separate thermal window and require independent electrical inhibition of charging and discharge. prove contact, response and failure behavior at the pouch. do not assume that buying the extra sensor resolves the failure.

## checks that can force a change

1. **pin count.** the earlier [standalone study](../stage-1-standalone/README.md) reserved eight of 26 lines. replace the three charger controls in its 19-request budget with one charge-enable line and add one port fault indication. that leaves 18 requests including the reserved future observer, or 17 populated functions against 18 remaining lines. this arithmetic is not a pin map. verify physical aliases, channel availability by lot, boot, interrupts, debug and safe defaults before layout.[1][4][7]
2. **charging.** table 6-1 gives 4.1 V and the 500 mA input-limit class for the selected resistor. neither presence of a cable nor this selection grants 500 mA. with a 680 Ω ±1% program resistor the listed current factors imply 0.415–0.468 A before source, system load and thermal reductions. the nominal 2 Ah calculation is 4.53 h before taper, compared with a typical 360 min timer. no full-charge time or timer margin is qualified. verify thermistor beta against the specified 3435 K curve, opens, shorts, boot and suspend.[4][9]
3. **temperature.** the `TMP390A2` hot/cold table choices are a desk check only. with ±1.5 °C sensor error, the nominal 5–40 °C window leaves only 3.5 °C at each end of a 0–45 °C cell range before thermal gradients and lag. prove physical contact and shutdown on both charge and discharge. the `TMP302A` measures a separate socket/power zone, not the cell.[18][19][10]
4. **faults.** the `TPS3422` produces a pulse, the upstream breaker can latch, and the downstream regulator can retry. none alone proves that an output fault remains off. no clearance from merely observing release, firmware timeout or a status LED. the [previous fault replay](../simplification-01/results.txt) is a counterexample set, not verification of this revision.[22][23][24]
5. **load qualification.** `TH2-EVO` is a reference, not an approved electrical envelope. keep cartridge and pouch disconnected for first checks. test with a current-limited supply and inert loads. verify reset, unpowered cable, programming, false draw edges, held requests, faults and restart with measured interruption. no physical tests performed.[30]

## audit and replay

[core csv](core-bom.csv) · [catalog snapshot](assembly-stock.json) · [evidence](evidence.json) · [quantity scenarios](five-board-cost.csv) · [checks](results.txt)

search, detail and public pages were checked between 22:19 and 23:04 PT on 17 dec 2026. use the lower stock and recheck before ordering. `leastNumber` comes from detail. the original supplier links are attached to each line. `prior_rows` are historical row numbers, not current designators. unknown counts and costs are blank, never zero cost. the two board features and reference cartridge have no fitted quantity.

at five boards, let `q` be placements pooled per code, `m` the listed minimum and `l` the loss. the alternatives are `A=max(m,q+l)`, `B=max(m,q)+l`, `C=max(A,minPurchaseNum)`, `D=max(C,leastPatchNumber)`. each uses its own price tier. the four jlcpcb component totals are $66.2216, $67.3226, $66.2216 and $66.2216 respectively. do not add these or treat them as a quote. observed stock covers all four models. the code with least stock is the held sensor.

run `uv run --no-project --with openpyxl python -B check.py` from this directory. `--release` intentionally exits 2. regenerate both workbooks with `uv run --no-project --with xlsxwriter python -B workbooks.py` only from a consistent revision. this folder contains engineering documents, not placement, fabrication or upload files.

Sources:
[1] https://file.wch.cn/download/file?id=443 — wch · CH32X035/X033 v2.3, QSOP28, figs 3-1 and 3-9
[2] https://raw.githubusercontent.com/openwch/ch32x035/af1c85f9dada11d71ceaa8866b8874399567e97e/EVT/PUB/CH32X035SCH.pdf — openwch · CH32X035SCH, sheet 1, G8R6 and download contacts
[3] https://raw.githubusercontent.com/openwch/ch32x035/af1c85f9dada11d71ceaa8866b8874399567e97e/EVT/PUB/CH32x035%20Evaluation%20Board%20Reference-EN.pdf — openwch · evaluation reference v1.3, pp. 5, 12
[4] https://www.ti.com/lit/ds/symlink/bq25185.pdf — ti · BQ25185 SLUSF65B, pp. 4, 7–8, 16–18
[5] https://www.ti.com/lit/ds/symlink/tps63031.pdf — ti · TPS63031 SLVS696D, fig. 6, p. 10
[6] https://www.ti.com/lit/ds/symlink/bq25190.pdf — ti · BQ25190 SLUSF40A, tables 7-57 and 7-58, p. 75
[7] https://www.ti.com/lit/ds/symlink/tpd6s300.pdf — ti · TPD6S300 SLVSDK3C, pp. 1, 6, 22
[8] https://www.ti.com/lit/ds/symlink/tpd1e10b06.pdf — ti · TPD1E10B06, operating range
[9] https://www.batteryspace.com/custom-polymer-li-ion-battery-3-7v-2000mah-7-4-wh-4a-rate-with-10k-thermistor.aspx — batteryspace · product 6172, CU-J484 option 507, open leads, selected price
[10] https://www.batteryspace.com/index.asp?PageAction=VIEWPROD&ProdID=4357 — batteryspace · linked 605060 bare-cell specification
[11] https://www.molex.com/en-us/products/part-detail/436500324 — molex · 436500324, 3-way vertical header
[12] https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/436/43650/436500324_sd.pdf?inline%5C= — molex · SD-43650-009, note 5
[13] https://www.molex.com/en-us/products/part-detail/436450300 — molex · 436450300 receptacle
[14] https://www.molex.com/en-us/products/part-detail/430300007 — molex · 430300007 tin contact
[15] https://www.digikey.com/en/products/detail/molex/0436450300/268975 — digikey · 0436450300, U.S. low-quantity USD tier
[16] https://www.digikey.com/en/products/detail/molex/0430300007/252479 — digikey · 0430300007, unit indication
[17] https://www.modmaker.com/mm510-v2-squonker-ss16mm05mm — modmaker · MM510 V2 Squonker, 16 mm, 0.5 mm
[18] https://www.ti.com/lit/ds/symlink/tmp390.pdf — ti · TMP390A2, accuracy and tables 7-1, 7-2
[19] https://www.ti.com/lit/ds/symlink/tmp302.pdf — ti · TMP302A trip family
[20] https://file.icallin.com/static/lcsc/documents/2026-01-22/fa2eb09bb983524a9b942efd66802ecb.pdf — ytl · YLLCGQ-01-2718-DA1 pp. 1–4
[21] https://jlcpcb.com/partdetail/C49230424 — jlcpcb · C49230424, assembly type
[22] https://www.ti.com/lit/ds/symlink/tps3422.pdf — ti · TPS3422, timed pulse
[23] https://www.ti.com/lit/ds/symlink/tps25947.pdf — ti · TPS259474L, breaker latch-off
[24] https://www.ti.com/lit/ds/symlink/tps62827a.pdf — ti · TPS62827A, short-circuit behavior
[25] https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf — ti · SN74HCS74, functions and limits
[26] https://www.ti.com/lit/ds/symlink/sn74hcs08.pdf — ti · SN74HCS08, gate functions
[27] https://www.ti.com/lit/ds/symlink/tps3701.pdf — ti · TPS3701, electrical characteristics, p. 5
[28] https://www.lcsc.com/product-detail/C29718.html — uni-royal · 4D03WGJ0103T5E array listing
[29] https://www.lcsc.com/product-detail/C173315.html — uni-royal · 4D03WGF1003T5E array listing
[30] https://www.ccell.com/cartridge/th2-evo — ccell · TH2-EVO, test reference only
[31] https://www.batteryspace.com/PCB-for-3.7V-Li-Ion-Battery-5.0A-limit.aspx — batteryspace · linked PCB-S1A6 protector, product 1249
[32] https://www.batteryspace.com/componenttemperaturesensor70cconnectorforsmartnimhcharger.aspx — batteryspace · pack-linked thermistor, item 3602
[33] https://www.batteryspace.com/prod-specs/3602.pdf — batteryspace · 3602.pdf, scanned header on pp. 1–2, checked visually
