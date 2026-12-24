# 2c.39 · independent review · question 14

Hold payment for assembled prototypes pending a way to detect a SYS–BAT bridge. Neither finding proves a bare-board defect. No build or power release.

1. A single solder bridge can bypass charge control. U105.1 SYS and .2 BAT (J102.1 PACK) have separate front lands. At x=113.49 mm, their centers are y=66.89 and 66.49 mm in KiCad. The nominal mask and paste gaps are 0.40 − 0.20 = 0.20 mm. This is a fault scenario, not an observed short.

   With valid input and temperature, /CE high at U105.4 opens the battery transistor. The input still supplies SYS (pp. 4, 10).[1]
   With FEED high at U119.3, the path is VBUS → U119.1→6 → U105.10 → SYS → bridge → PACK (p. 3).[2]
   R111 (130 kΩ on U105.7) selects 4.1 V. The normal SYS target at 5 V input is 4.5 V typical (p. 16, table 6-1 and p. 7).[1]
   Neither value predicts the fault voltage. The bridge bypasses the battery transistor, not U119. Require joint inspection that distinguishes a bridge from separate joints before accepting assembly. Before power, require evidence that independent input removal limits fault energy.

2. PG can read high with the converter unpowered. U120.3 low disconnects PACK from pins 7/8 and discharges PROTECTED, the U101.6 supply (pp. 4, 17).[4]
   U101.2 pulls low in undervoltage lockout above 0.7 V. Below 0.7 V it floats, just as in regulation (pp. 3, 10, table 7-1).[3]
   With U103 powered and its specified internal pull-up active, U103.16 cannot distinguish those states from a static high. PG also has one through via at (125.55, 76.80) mm. Removing its wall breaks the traced signal path in the route model. Require a valid supply and a low-to-high check before crediting PG. Firmware behavior remains unknown.

Verified `check-39/SHA256SUMS` and members: `c9e6569d784db14ea025479ef7addade5733edd5cae1485ac46423a33d0aa40b`. `pocket-39/Pocket.kicad_pcb` SHA-256 `4f5dac546e250dc67fc2d3afee9d84f69d1c7e15239bffdedbbe11102180f28d`. Selected pins agree across Charge, Interlocks and Control schematic wires, `pins.csv`, `parts.csv` and placed pads. Native geometry and route checks only, not full copper, datasheet or process qualification. No earlier reports used.

Session `local-3ac830f12962998aa4d7c73471f6dff564da0327e8773feb433651c0aef0a6ef` · `gpt-6.3-astra`

## TI datasheets · PDF pages

[1] https://www.ti.com/lit/ds/symlink/bq25185.pdf · BQ25185DLHR · SLUSF65B · order row p. 26  
[2] https://www.ti.com/lit/ds/symlink/tps22919.pdf · TPS22919DCKR · SLVSEN5B · order row p. 20  
[3] https://www.ti.com/lit/ds/symlink/tps62826.pdf · TPS62826DMQR · SLVSEF9I · order row p. 27  
[4] https://www.ti.com/lit/ds/symlink/tps22965.pdf · TPS22965DSGR · SLVSBJ0F · order row p. 24
