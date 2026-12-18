# stage 1 / r1 • non-passive review

**hold for engineering review.** the first factory blocker is `U5`: no compatible assembly process has been confirmed. no hand assembly of board components. see the [technical review and evidence](README.md) and [open checks](holds.csv).

[non-passive workbook](non-passive-bom.xlsx) · [non-passive csv](non-passive-bom.csv) · [all parts workbook](core-bom.xlsx) · [all parts csv](core-bom.csv)

24 factory placements across 22 codes: $11.6396 per board at five-board consumption tiers. the separate priced items add $25.50 and £7.00 per unit. the non-passive subtotal is $37.1396 plus £7.00, excluding all factory charges and unpriced hardware. do not add it to the full bom.

| ref | purpose | part | assembly code | qty | usd per board | check |
|---|---|---|---|---:|---:|---|
| `U1` | Standalone controller • USB data, ADC, button and RGB | `CH32X035G8R6` | [C49118551](https://jlcpcb.com/partdetail/C49118551) | 1 | 0.5387 | G1 |
| `J1` | 16-contact USB-C 2.0 receptacle | `TYPE-C-31-M-12` | [C165948](https://jlcpcb.com/partdetail/C165948) | 1 | 0.1859 | G2 |
| `U2` | Integrated CC overvoltage, dead-battery function and port ESD | `TPD6S300RUKR` | [C2649810](https://jlcpcb.com/partdetail/C2649810) | 1 | 0.4655 | G2 |
| `D1` | Bus ESD clamp • bidirectional | `TPD1E10B06DPYR` | [C48260](https://jlcpcb.com/partdetail/C48260) | 1 | 0.0599 | G2 |
| `Q1` | Raw VBUS inhibit transistor | `MMBT3904(RANGE:100-300)` | [C20526](https://jlcpcb.com/partdetail/C20526) | 1 | 0.0103 | G2 |
| `U3` | Single-cell charger • power path, NTC, input limit and timer | `BQ25185DLHR` | [C19725033](https://jlcpcb.com/partdetail/C19725033) | 1 | 1.6031 | G3 |
| `U4` | Fixed 3.3 V logic buck-boost | `TPS63031DSKR` | [C15516](https://jlcpcb.com/partdetail/C15516) | 1 | 0.9733 | G4 |
| `U5` | Differential draw switch | `YLLCGQ-01-2718-DA1` | [C49230424](https://jlcpcb.com/partdetail/C49230424) | 1 | 0.1610 | G5 |
| `SW1` | Tactile level button | `TS-1187A-B-A-B` | [C318884](https://jlcpcb.com/partdetail/C318884) | 1 | 0.0196 | G1 |
| `LED1` | Discrete RGB LED, independent dies | `19-337/R6GHBHC-A01/2T` | [C264519](https://jlcpcb.com/partdetail/C264519) | 1 | 0.0708 | G1 |
| `U6` | Adjustable step-down converter, 4 A class | `TPS62827ADMQR` | [C3189972](https://jlcpcb.com/partdetail/C3189972) | 1 | 1.5901 | G6 |
| `U7` | Dual analog switch, three distinct setpoints | `SN74LVC2G66DCTR` | [C2651913](https://jlcpcb.com/partdetail/C2651913) | 1 | 0.3168 | G6 |
| `U8` | Latch-off electronic circuit breaker before buck | `TPS259474LRPWR` | [C2864845](https://jlcpcb.com/partdetail/C2864845) | 1 | 1.4029 | G7 |
| `U9` | Independent sustained-draw timer | `TPS3422EGDRYR` | [C70288](https://jlcpcb.com/partdetail/C70288) | 1 | 0.4009 | G7 |
| `U10 U11` | Dual memory • fresh-event permission and fault retention per stop path | `SN74HCS74BQAR` | [C2919014](https://jlcpcb.com/partdetail/C2919014) | 2 | 0.3402 | G7 |
| `U12` | Schmitt input conditioning for sensor and timer | `SN74LVC2G14DCKR` | [C37361](https://jlcpcb.com/partdetail/C37361) | 1 | 0.1883 | G7 |
| `U13 U14` | Quad Schmitt AND • logic qualification, one package per final stop path | `SN74HCS08DYYR` | [C5217079](https://jlcpcb.com/partdetail/C5217079) | 2 | 0.3172 | G7 |
| `U15` | Dual voltage monitor • battery low and load high | `TPS3701DDCR` | [C132788](https://jlcpcb.com/partdetail/C132788) | 1 | 0.6462 | G7 |
| `U16` | Temperature trip near socket and power path | `TMP302ADRLR` | [C2877557](https://jlcpcb.com/partdetail/C2877557) | 1 | 0.1093 | G8 |
| `U17` | 3V3 supply supervisor | `TPS3808G33DBVR` | [C43698](https://jlcpcb.com/partdetail/C43698) | 1 | 0.7487 | G7 |
| `U18` | Hot and cold window • independent pack-side thermal veto | `TMP390A2DRLR` | [C5219772](https://jlcpcb.com/partdetail/C5219772) | 1 | 0.4151 | G8 |
| `J2` | Micro-Fit 3.0 • vertical 3-position SMT battery header | `436500324` | [C587667](https://jlcpcb.com/partdetail/C587667) | 1 | 1.0758 | G9 |

## final assembly

| ref | item | part | qty | amount per unit | check |
|---|---|---|---:|---:|---|
| `X1` | Upright 510 socket kit incl. nut and tabs | [MM510 V2 Squonker (SS/16mm*0.5mm)](https://www.modmaker.com/mm510-v2-squonker-ss16mm05mm) | 1 | GBP 7.0000 | G9 |
| `X2` | Single protected pouch • 2,000 mAh, thermistor, open leads | [CU-J484](https://www.batteryspace.com/custom-polymer-li-ion-battery-3-7v-2000mah-7-4-wh-4a-rate-with-10k-thermistor.aspx) | 1 | USD 24.4800 | G3 |
| `X3` | Locking polarized 3-way receptacle housing | [436450300](https://www.digikey.com/en/products/detail/molex/0436450300/268975) | 1 | USD 0.4200 | G9 |
| `X4 X5 X6` | Tin female crimp terminals • pack side | [430300007](https://www.digikey.com/en/products/detail/molex/0430300007/252479) | 3 | USD 0.6000 | G9 |
| `X7` | Insulated two-lead socket termination set | unpriced | 1 | unknown | G9 |
| `X8` | Seals, pressure coupling, vent and liquid barrier | unpriced | 1 | unknown | G5 |
| `X9` | Pouch retention, insulation and thermal interface | unpriced | 1 | unknown | G8 |

## functions without a final package count

- R1-075 • Pack fuse or documented equivalent protection (G3). Linked protector auto-recovers after a short. No retained fault clearance. Qualify fuse or equivalent against actual fault energy, leads and contacts.
- R1-076 • Output fault detection, retained shutdown and safe restart (G7). Memory is budgeted, not detection. Prove the output short is seen before any retry, even if input current never trips. No release until restart and single-fault tests pass.
- R1-077 • Battery charge and discharge interruption with no firmware (G8). Bare TS input insufficient. Prove independent thermal inhibition, coupling, sensor faults and both actual interruption paths.
- R1-078 • Port authorization, physical cable exclusion and suspend (G2). A powered bus veto misses an unpowered cable. Prove connector occupancy or a physical interlock; ensure current limits before permission, on reset, suspend and recovery.

## reconciliation

33 rows here = 22 board lines + 7 external lines + 4 unresolved functions. the full 81 rows also contain 45 passive lines (72 placements), two bare board features and one test reference. the full board has 96 placements. no price is assigned to a requirement. the two resistor networks are passives, one package each. part references are for review, not placement. prices and original links are in the [full review](README.md) and [supplier screen](five-board-cost.csv).
