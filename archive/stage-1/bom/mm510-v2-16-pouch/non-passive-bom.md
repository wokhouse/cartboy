# gameyboy-cart · non-passive bill of materials

flat pouch / 16 mm upright socket · 17 dec 2026, pacific time · pre-placement, not an assembly release

[workbook](non-passive-bom.xlsx) · [consolidated csv](non-passive-bom.csv) · [full source](core-bom.csv) · [design decisions](../../README.md)

## priced parts

| source | distinct items | per board | parts / board | parts / five boards |
|---|---:|---:|---:|---:|
| jlcpcb | 19 | 20 planned placements | $13.8970 | $69.4850 |
| modmaker direct | 1 | 1 socket kit | £7.00 | £35.00 |

these subtotals use the [saved price tiers](../assembly-stock.json) for [five boards](../five-board-cost.csv) and the listed socket price. they cover consumed parts only, including candidates on hold. they exclude the open items below, passives, pcb fabrication, assembly, setup, minimums, loss allowances, tax and shipping. no exchange rate assumed.

## planned factory parts

`B` numbers refer to rows in the source csv, not schematic designators. the order codes link to the exact catalog entries. prices are in usd.

| id | function | part number | code | qty | each | per board | status |
|---|---|---|---|---:|---:|---:|---|
| B02 | RP2354A microcontroller | `RP2354A` | [C41378174](https://jlcpcb.com/partdetail/C41378174) | 1 | 1.2418 | 1.2418 | selected |
| B10 | USB-C data and charge port | `TYPE-C-31-M-12` | [C165948](https://jlcpcb.com/partdetail/C165948) | 1 | 0.1859 | 0.1859 | drawing hold |
| B12 | USB data-line static protection | `USBLC6-2SC6` | [C7519](https://jlcpcb.com/partdetail/C7519) | 1 | 0.1613 | 0.1613 | candidate |
| B14 | USB power inhibit transistor | `MMBT3904(RANGE:100-300)` | [C20526](https://jlcpcb.com/partdetail/C20526) | 1 | 0.0103 | 0.0103 | candidate |
| B16 | battery charger + power path | `BQ24079RGTR` | [C140287](https://jlcpcb.com/partdetail/C140287) | 1 | 3.1785 | 3.1785 | pack match hold |
| B24 | 3.3 V logic regulator | `TPS63070RNMR` | [C109322](https://jlcpcb.com/partdetail/C109322) | 1 | 1.1979 | 1.1979 | candidate |
| B33 | differential pressure switch | `YLLCGQ-01-2718-DA1` | [C49230424](https://jlcpcb.com/partdetail/C49230424) | 1 | 0.1610 | 0.1610 | process hold |
| B36 | level button | `TS-1187A-B-A-B` | [C318884](https://jlcpcb.com/partdetail/C318884) | 1 | 0.0196 | 0.0196 | candidate |
| B38 | RGB indicator | `19-337/R6GHBHC-A01/2T` | [C264519](https://jlcpcb.com/partdetail/C264519) | 1 | 0.0708 | 0.0708 | candidate |
| B41 | cartridge voltage regulator | `TPS62827ADMQR` | [C3189972](https://jlcpcb.com/partdetail/C3189972) | 1 | 1.5901 | 1.5901 | candidate |
| B45 | three-level selector | `SN74LVC2G66DCTR` | [C2651913](https://jlcpcb.com/partdetail/C2651913) | 1 | 0.3168 | 0.3168 | candidate |
| B51 | input circuit breaker | `TPS259474LRPWR` | [C2864845](https://jlcpcb.com/partdetail/C2864845) | 1 | 1.4029 | 1.4029 | candidate |
| B55 | draw timeout pulse | `TPS3422EGDRYR` | [C70288](https://jlcpcb.com/partdetail/C70288) | 1 | 0.4009 | 0.4009 | candidate |
| B56 | new-draw permission latch | `SN74LVC1G74DCUR` | [C70285](https://jlcpcb.com/partdetail/C70285) | 1 | 0.6038 | 0.6038 | candidate |
| B57 | draw signal conditioning | `SN74LVC2G14DCKR` | [C37361](https://jlcpcb.com/partdetail/C37361) | 1 | 0.1883 | 0.1883 | candidate |
| B58 | hardware enable gates | `SN74LVC2G08DCTR` | [C352973](https://jlcpcb.com/partdetail/C352973) | 2 | 0.4002 | 0.8004 | candidate |
| B59 | battery and output voltage monitor | `TPS3700DDCR` | [C33002](https://jlcpcb.com/partdetail/C33002) | 1 | 1.5087 | 1.5087 | candidate |
| B63 | board temperature switch | `TMP302ADRLR` | [C2877557](https://jlcpcb.com/partdetail/C2877557) | 1 | 0.1093 | 0.1093 | candidate |
| B64 | 3.3 V supply monitor | `TPS3808G33DBVR` | [C43698](https://jlcpcb.com/partdetail/C43698) | 1 | 0.7487 | 0.7487 | candidate |

**check before placement:** confirm the USB-C drawing, match the charger to the chosen pack, and resolve the draw switch pin and assembly conflict. the sensor drawing shows a surface-mount part, but jlcpcb lists wave soldering. its price is included; factory installation is unconfirmed.

## separate installation

B70 · 1 × [ModMaker ref 624](https://www.modmaker.com/mm510-v2-squonker-ss16mm05mm) · `MM510 V2 Squonker (SS/16mm*0.5mm)` · selected, fit on hold. the kit includes the securing nut. confirm contact travel, pressure transfer and delivery before relying on it. do not substitute the standard version.

## open hardware · not priced

| id | per board | requirement |
|---|---|---|
| B72 | 1 set | insulated center lead, dedicated return and strain relief |
| B73 | 1 set | pressure tap, gasket, reference vent and condensation barrier |
| B74 | 1 pack | replaceable, protected single flat pouch with temperature lead; capacity and part number open |
| B75 | 1 set | keyed three-wire connector pair, harness and pack retention; board header not in the placement count |

## unresolved protection functions · no additional part count yet

- B76 · confirm pack fault protection or add a suitable fuse; no separate fuse counted
- B77 · keep the load off after a short until deliberately cleared; determine whether extra hardware is needed
- B78 · independent cell temperature limits during charge and discharge; board temperature alone is insufficient
- B79 · USB-C configuration and bus protection, host current limit and suspend interlock

## scope check

- 119 catalog placements in the full working list = 20 here + 99 excluded passives (50 resistors, 45 capacitors, 3 inductors and the bare 12 MHz quartz crystal). this filter does not remove them from the circuit.
- connectors, the button, indicator, sensors, socket kit and battery hardware remain in scope. the socket opening, bare test pads and reference cartridge are not fitted parts.
- the 16 mm revision uses only the flat-pouch requirement. the battery, wiring and seals remain unspecified; blank prices are unknown, not zero.
