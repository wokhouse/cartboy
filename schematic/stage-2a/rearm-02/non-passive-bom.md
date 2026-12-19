# rearm-02 · non-passives · review only

[all placements](parts.csv) · [outside the board](../../../bom/stage-2a/minimum-04/external.csv) · [pooled pricing](pricing.csv)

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
| J2 | charge | BM03B-AUHKS-GA-TB(LF)(SN) | C594377 | positive / NTC / negative; drawing from board side | JST pin order is a design requirement; pack build unverified |
| Q1 | charge | AO3400A | C20917 | active-high charge request to low CE | simulation |
| U6 | logic | TPS63031DSKR | C15516 | battery or USB-backed logic supply, power save at rest | simulation |
| U7 | stop | TPS22965DSGR | C122837 | independent series output switch after C2 and C3 | review only |
| U8 | stop | SN74HCS74DYYR | C5212335 | sample idle on pressure; drive the clamp and qualify the second data input | review only |
| U9 | stop | SN74LVC1G123DCUR | C352969 | time from run_ok rising; force low on cancellation | review only |
| U10 | stop | LM339LVDYYR | C19269772 | three port vetoes and a separate loss comparison all revoke the first grant | review only |
| U11 | stop | SN74HCS02DYYR | C42406136 | cancel on accepted EN loss; retains the stop if the comparator misses it | review only |
| Q2 | stop | AO3400A | C20917 | clamp the second clear low if the first grant is missing | review only |
