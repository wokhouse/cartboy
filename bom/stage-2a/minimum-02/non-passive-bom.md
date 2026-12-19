# minimum-02 · non-passives

[all placements](parts.csv) · [outside the board](external.csv) · [pooled pricing](pricing.csv)

| ref | block | mpn | code | purpose | status |
|---|---|---|---|---|---|
| U1 | levels | TPS62827ADMQR | C3189972 | regulated step-down and enable; PG open | simulation |
| U2 | levels | SN74LVC2G66DCTR | C2651913 | select feedback ratio; no load current | simulation |
| U3 | controls | CH32X035G8R6 | C49118551 | idle input, indication, loaded battery and CC measurement; 3V3 rail | simulation |
| SW1 | controls | TS-1187A-B-A-B | C318884 | idle-only level selection; A/B and C/D | simulation |
| D1 | controls | 19-337/R6GHBHC-A01/2T | C264519 | momentary level indication | simulation |
| U4 | draw | YLLCGQ-01-2718-DA1 | C49230424 | dry differential pressure to logic; provisional TM open | model: TM and GATE conditional; process pending |
| U5 | charge | BQ25185DLHR | C19725033 | charger with system power path | simulation |
| J1 | charge | TYPE-C-31-M-12 | C165948 | power-only inlet; 12 tails plus 4 shield lands | simulation |
| J2 | charge | 436500324 | C587667 | removable pack; logical POS NTC NEG not cavity numbers | model: logical cavities |
| Q1 | charge | AO3400A | C20917 | active-high charge request to low CE | simulation |
| SW2 | charge | ESE18L11A | C2828253 | closed only with empty port cover seated | simulation |
| U6 | logic | TPS63031DSKR | C15516 | battery or USB-backed logic supply, power save at rest | simulation |
