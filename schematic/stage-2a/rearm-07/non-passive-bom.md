# rearm-07 · non-passives · review only

[all placements](parts.csv) · [outside the board](../../../bom/stage-2a/minimum-04/external.csv) · [pooled pricing](pricing.csv)

| ref | block | mpn | code | purpose | status |
|---|---|---|---|---|---|
| U1 | levels | TPS62827ADMQR | C3189972 | regulated step-down and enable; PG open | simulation |
| U2 | levels | SN74LVC2G66DCTR | C2651913 | select feedback ratio; no load current | simulation |
| U3 | controls | CH32X035G8R6 | C49118551 | policy request only at PA7; TS prime, grant, feed sense and charge control | simulation |
| SW1 | controls | TS-1187A-B-A-B | C318884 | idle-only level selection; A/B and C/D | simulation |
| D1 | controls | 19-337/R6GHBHC-A01/2T | C264519 | momentary level indication | simulation |
| U4 | draw | YLLCGQ-01-2718-DA1 | C49230424 | dry differential pressure to logic; provisional TM open | model: TM and GATE conditional; process pending |
| U5 | charge | BQ25185DLHR | C19725033 | charger behind U14, TS still reads the pack | simulation |
| J1 | charge | TYPE-C-31-M-12 | C165948 | power-only inlet; 12 tails plus 4 shield lands | simulation |
| J2 | charge | BM03B-AUHKS-GA-TB(LF)(SN) | C594377 | positive / NTC / negative; drawing from board side | JST pin order is a design requirement; pack build unverified |
| Q1 | charge | AO3400A | C20917 | command half of series CE sink | simulation |
| U6 | logic | TPS63031DSKR | C15516 | logic from higher of cable or SYS through U13 | simulation |
| U7 | stop | TPS22965DSGR | C122837 | independent series output switch after C2 and C3 | review only |
| U8 | stop | SN74HCS74DYYR | C5212335 | sample raw request on pressure; preset denies; raw rising request latches EN | review only |
| U9 | stop | CD74HC221M96 | C133954 | raw request opens short interval; main pulse drives U7 with live cancellation | review only |
| U10 | stop | LM339LVDYYR | C19269772 | three live port vetoes and accepted request loss sink clear | review only |
| U11 | stop | SN74HCS02DYYR | C42406136 | joint rest resets window memory; detect withdrawal during token | review only |
| Q2 | stop | AO3400A | C20917 | pull accept low on request withdrawal with active token | review only |
| U12 | stop | LM339LVDYYR | C19269772 | accept sink on denied arm, lead drop and thermistor window | review only |
| U13 | logic | TPS2116DRLR | C3235557 | logic-only selector ahead of the charge feed | review only; footprint withheld |
| U14 | charge | TPS22916CYFPR | C2680319 | series break ahead of charger input and C10 | review only; footprint withheld |
| U15 | charge | SN74HCS74DYYR | C5212335 | feed requires unused clock; raw draw token unchanged | review only |
| U16 | stop | SN74HCS08DYYR | C5217079 | require both grants inside opening interval; clear on port, pressure or acceptance loss | review only |
| U17 | stop | LM339LVDYYR | C19269772 | current window, pressure deadline and charger bias handoff | review only |
| U18 | charge | SN74HCS74DYYR | C5212335 | capture prior feed on enable and spend raw clock until request goes low | review only |
| Q3 | charge | AO3400A | C20917 | independent series break in CE sink | simulation |
| Q4 | charge | AO3400A | C20917 | sink prime on commanded feed even without adapter detector | review only |
