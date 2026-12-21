# Pocket 2c.07 · 04 electrical · charge permission before the first byte

**Hold. U103 can request a charge pause. It cannot certify game-off from idle RX.**[1][8]
The CH32X035G8R6 has no selectable pull-down on `U103.26 PB11`.[9][10]
Even an ideal pull-down would confuse off with powered reset.[8][18]
A pull-up confuses off with powered UART idle.[8][18]
Denying every silent case also denies standalone charging. Neither policy satisfies both requirements. Keep the charge and USB holds at `route-review/README.md:45–46`.[20]

## Counterexample before charging

Take a valid adapter, normal temperature, no pressure, charge disabled, H/H charger status and no serial bytes.[1][11]
Compare these two histories through the decision sample:

- **Off:** Game rail at zero, resident rail valid. U7 isolates its output.[8]
  The local pull-up in `review.md:90` can give high.[4][8]
- **On:** Game UART idle, or the application stalls with TX high.[18]
  U7 actively drives the same high.[8][18]

The same voltage codes suffice. For example, 3.699 V and 3.701 V both yield pack code 1159 under the divider assumptions below.[1][2]
PB11 reads a level, not drive impedance.[1][10]

**Independent timing failure:** SW1 can close immediately after the last qualifying sample or during charging.[1]
`PACK → SW1.3–2 → REG_EN → U2.12` starts the game converter without U103.[1][13]
With SW1 closed, R5 alone draws 37 µA at 3.7 V before a valid game rail.[1][2]
U2 can take startup current before U7 translates a bit.[2][13]
No earlier reading, heartbeat timeout or number of quiet scans excludes that edge.
A low or fresh traffic can justify caution. High, low and silence cannot grant a charge.

`REG_EN` reaches only SW1.2, R5.1 and U2.12. `U2.14` power good is NC.[1][13]
`U103.16 PG` comes from **U101.2**, not U2 (pins 231–232, 313–319, 413, 425, 486–496).[1]
U2 specifies 2.0 V maximum start threshold, 1.2 V enable-high threshold and an initial 400 mA **limit**, not minimum draw.[13]
Shutdown disconnects the load without guaranteeing rail discharge time (pp 4, 6, 9–10 §§7.3.3, 7.3.6, 7.4.1).[13]

## Idle-line test

`U1.12 GP8 → AUX_TX → U7.5 A1 → U7.8 B1Y → CTRL_RX → U103.26 PB11`.[1][8][9]
The return is `U103.25 PB10 → U7.1 B2 → U7.4 A2Y → U1.13 GP9`, not a loopback.[1][8][18]
`U7.3 VCCA` and `.6 OE` follow game `SYS_3V3`.[1][8]
`.7 VCCB` follows resident `CTRL_3V3` (DCU Table 6-1, p 4).[1][8]
TP7/8 and TP106/107 are bare.[3]
No separate receiver bias resistor or OE feedback appears (pins 342–355, 435–436, 534–541).[1][3]

**Why the proposed setting fails.** WCH states “仅 PA0-PA15 和 PC16-PC17 支持可控下拉” (only those pins support selectable pull-down).[9]
See §1.4.19 p 7, QSOP28 p 11 and pin table p 15.[9]
PB11 and PB10 support pull-up but not pull-down. PB11 has no ADC channel.[10]
The generic `CNF=10, OUTDR=0` text cannot add that pull-down.[10]
The manual specifies full-duplex RX floating or pulled up.[10]
`GPIOB_CFGLR/CFGHR = 0x44444444` means PB6, PB10 and PB11 reset as floating inputs. See ch 8 pp 55–56, Table 8-3 p 58, §§8.3.1.1–4 pp 60–63 and USART1 mapping pp 67–68.[10]

| Settled state, resident valid | U7.8 | PB11 with pull-up | Ideal pull-down only | Distinctive evidence? |
|---|---|---|---|---|
| Game rail zero | Z | H possible | L | No |
| Game powered, RUN held low, GP8 reset | L | L | L | Low can flag a driven line, not identify reset |
| Game powered, UART idle or stuck high | H | H | H | Same pulled-up sample as off |
| Game powered, valid low bit or break | L | L | L | Same hypothetical pulled-down sample as off |
| Rail rising or decaying outside specified cases | unknown | unknown | unknown | No decision |

Z means high impedance, not a low.[8]
The right-hand pull is counterfactual. These are possible settled samples, not guarantees during transitions. Floating PB11 gives no guaranteed isolated value or decay time.[9][10]
A valid frame establishes recent activity only.[8][9][10]

- **Reset:** SW11 grounds U1.26 RUN without opening SW1.[1]
  GP8 resets to high-impedance output, input disabled, isolation latched and pull-down enabled.[18]
  First power-up or held RUN suffices. Retained pads and software resets can differ. RP §§9.3–9.4 pp 539–540, Tables 677, 893 (p 709), 1674 (p 1332).[1][18]
- **Idle and ROM:** Normal mark is high (Fig 61 p 831, §12.1.3.2.2 p 874).[18]
  USB recovery need not run the application UART. Contrary to `review.md:106`, ROM serial uses QSPI SD2/SD3, not GP0/1 or GP8/9 (§§5.2.8, 5.8, 14.3 pp 345, 378, 1327).[4][18]
  No assumption about GP8 throughout ROM is necessary.[4][18]
- **Default:** With both supplies valid and OE high, U7 actively reproduces each input, noninverting, push-pull.[8]
  TI gives 5 MΩ typical pull-down per input. A free input tends low, not UART high (§§9.3.1.1–3, Table 9-1 pp 21–23).[8]
- **Direction matters:** GP8 has its own reset pull-down.[18]
  Reverse TX PB10 floats at reset.[10]
  A nominal 5 MΩ draws just 0.66 µA at 3.3 V against possible ±2 µA WCH leakage.[8][9]
  Do not guarantee the reverse output from that resistor alone.[8][9][10]
- **Corners:** RP Table 1683 pp 1336–1337 gives 36–113 kΩ pull-down at 3.3 V and 1 µA maximum input leakage.[18]
  A2 erratum E9 pp 1358–1359 concerns enabled inputs in the undefined region, not reset with IE clear.[18]
  U2 targets 3.211 V.[2]
  TI §7.5 p 7 gives 0.89 V minimum falling and 1.92 V maximum rising thresholds at **3 V**. Those rows do not certify all ramp or rail corners.[2][8]

### Can leakage distinguish Z from high?

No guaranteed discriminator. OE low disables both outputs. Either supply below 100 mV or disconnected also isolates them with the other valid.[8]
Glitch-free sequencing does not specify an off indication across residual voltages below normal operation (TI §§9.3.4, 9.3.6).[8]

- TI pp 8–9: one rail 0 V, other rail and port 0–5.5 V. `Ioff` spans ±2 µA (−40 to 85 °C) or ±2.5 µA (−40 to 125 °C).[8]
  `Ioff-float` tests a grounded port and floating supply with ≤10 nA leakage.[8]
  Do not assume that condition on a loaded rail. `IOZ` with valid rails and OE grounded is a different test (±1/±2 µA respectively).[8]
- WCH Table 3-13 p 24 at 3.3 V: `VIL(max) 0.7 V`, `VIH(min) 1.8 V`, leakage ±2 µA, pull-up 12/30/65 µA.[9]
  The 30/75/180 µA pull-down row is **PA0–PA15 only**.[9]
- Static current check: `12 − 2 − 2.5 = +7.5 µA` toward high using the tabulated limits.[8][9]
  This does not specify a full pull-up I–V curve.[8][9]
  A driven low faces `65 + 2 = 67 µA` from those terms.[9]
  At 100 µA TI specifies `VOL ≤ 0.1 V`, `VOH ≥ VCCO − 0.1 V` (3.2 V at 3.3 V).[8]
  TI p 6 note 3 includes weak input bias in `II`. At rail endpoints the data input range is −0.1 to +1.5 µA from −40 to 85 °C (p 8).[8]
  That row gives no guaranteed discharge current for isolated B1Y. Releasing the pull-up does not create a bounded timing test.[8]

## What U103 sees and controls

`U103.13` reads divided VBUS.[1]
`.27 SAMPLE` connects U117's CC1, CC2, PACK and TS channels to `.10/.11/.9/.15`.[1][17]
RN102 defaults SAMPLE low.[2]
CC1/2 have separate 5.1 kΩ terminations. See pins 249–256, 265–296, 418–445, 472–485 and U117 pp 3, 21.[1][2][17]

With SAMPLE high, RN104 divides PACK through two 10 kΩ legs.[1][2]
U117.9→8 adds a parallel path to RN111's 5.1 kΩ load.[1][2]
Assuming 2 Ω switch resistance, gain to `.9` is 0.252425. With a 3.3 V reference, one ideal 12-bit count spans 3.192 mV at PACK.[1][2]
No guaranteed minimum sag identifies a game load. At 2.5 V the model sees 783, below its 865 gate even if SYS boots.[5]
Depleted recovery remains open.[5][11]

**Command:** `U103.21 PB6 = H` drives Q101.1. Q101.6 sinks `CE_N → U105.4` with source `.5` grounded.[1][14]
Low or reset releases the sink.[10][11]
RN104.2–7 biases the gate low and .1–8 pulls CE_N to SYS, both 10 kΩ.[1][2]
The intended settled reset default is charge disabled. With valid input and temperature, command high requests charge, not proof of charge.[1][11][14]
Q101.3/4 clamps `BUCK_EN` from VBUS.[1][14]
A stuck-low CE_N defeats the pause. U103 has no second charger disconnect (pins 185–190, 265–272, 431, 450–460, AO6800 top view p 1).[1][14]

At 2 µA through 10.1 kΩ the controller leakage term is 20.2 mV.[2][9]
AO6800 p 2 tests threshold at 250 µA.[14]
U105 p 8 gives CE low/high limits 0.4/1.3 V at 1.8 V pull-up.[11]
These do not bound power-up with a rising SYS pull-up.[9][11][14]

**Status:** `U105.9/.3 → U103.14/.17` gives H/H for disabled, sleep or complete, H/L for charging, L/H for recoverable fault and L/L for latched fault.[1][11]
The ISET monitor is only `U105.8–R112.1`. U103 measures neither signed cell current nor total VBUS current.[1]
Even during charge ISET describes charger current, not the split at BAT (pp 4, 12 Eq 2, 18–19 Table 6-2).[1][11]

### Why the split matters

R111 = 130 kΩ selects 4.1 V and the 500 mA class (450/475/498 mA at 5 V).[2][11]
R112 = 820 Ω sets `300 AΩ / 820 Ω = 365.85 mA` nominal.[2][11]
The wider ±10% fast-charge accuracy with ±1% resistance gives 326.01–406.50 mA.[7][11]
Do not stack the 285–315 AΩ range again. Regulation can reduce delivery (U105 pp 6–7, 12, 16 Table 6-1).[7][11]

U2 uses PACK at `U105.2 BAT`, not `U105.1 SYS`.[1]
Positive into cell: `Icell = Icharger_BAT − Vgame × Igame / (η × Vpack) − Iother_PACK`.[1][11]
Planning cases use the unrounded lower setting, 3.3 V game allowance, 85% efficiency, 3.7 V pack and 1 mA other PACK load.[7]
Do not subtract SYS again.[7]

| Trial game rail (mA) | From PACK (mA) | Net cell (mA) |
|---:|---:|---:|
| 135 | 141.65 | +183.35 |
| 590 | 619.08 | −294.07 |

A 50 mA load **at BAT** exceeds typical 36.59 mA termination by 13.41 mA and can mask taper.[7][11]
Termination needs dominant constant-voltage regulation.[7][11]
Recharge follows a BAT drop (100 mV typical).[11]
The timer is 360 min typical, precharge 25% of that. CE or input toggling can clear timer faults.[11]
A pause or H/H proves neither full charge nor fault retention (U105 pp 7–8, 12, 14–17 §§6.1.1.5, 6.3.1–3, 6.3.7.7).[11]

## USB: same samples, different bus states

- Either orientation: J4.6/.8 and .7/.5 reach U4.7/.6 on D1's protected nets.[1][21]
  With valid game power and VBUS above threshold, U5.6 sinks U4.10.[1][16]
  U4.2 is low. Channel 1 routes `.3/.4 → R10/R9 → U1.52/.51`.[1][15]
  U5.1 reports `BUS_OK` to U1.3 only (U4 Fig 3/truth table p 2, U5 DDC pp 3, 5, 9).[1][15][16]
- Game rail zero: U4 and U5 lack supply.[1]
  U4 p 3 bounds `IOFF` at ±2 µA with VCC = 0 and switch pins 0–4.3 V.[15]
  U103's own USB pins `.2/.3` are NC/BOOT.[1][9][15]
- Identical VBUS and CC readings can accompany a power-only connection or data host.[1]
  Host traffic can stop without changing those readings. Only U1 sees `USB.SIE_STATUS.SUSPENDED` bit 4 separately from VBUS bit 0 (RP Table 1313 pp 1077–1078).[1][18]
  Reset, ROM and a stalled peer give no guaranteed notice. Game off does not imply an enumerated suspended device. The absence of data also does not prove a dedicated charger or exemption.

**Independent host-expression check, not firmware:** I evaluated 24 cases from zero, 24 identical scans each, without frames.[5][19]
I varied three fixtures × `game` × `allow_charge` × `suspend`. Other inputs stayed valid, `charger_ok` true, pressure and service false.[5][6][19]

`(bus,cc1,cc2,pack,ts)` counts: `(301,1084,0,1159,429)`, `(301,0,1987,1159,429)` or default `(301,482,0,1159,429)`.[19]
Only four cases request charge: either elevated fixture, either game state, permission true and suspend false, scans 20–24.[5][19]
Default never qualifies. These are ADC counts only, not a pre-enable hardware trace (`results.json:124–164`).[5][19]

`Inputs` defaults to `allow_charge=False`, `suspend=False`.[5]
The charge gate omits `game`. A change of `game` alone does not reset the count.[5]
No request opcode reports suspend.[5]
The tests supply permission and suspend, not a detector.[6]
Twenty samples do not guarantee elapsed time. See `link.py:9–28,171–214,235–258` and `test_link.py:10–24,173–187`.[5][6]

### CE high does not solve suspend

J4.2/.11 still feed U105.10. SYS still supplies U106 pins **5/6/7/8 = VIN/EN/PS-SYNC/VINA**.[1][12]
Both controls stay high with valid SYS. U106 forces fixed-frequency switching, power-save disabled.[12]
U103 controls neither pin. Charger sleep follows input conditions, not USB suspend (U105 pp 10, 14–15 and U106 pp 1, 3, 5, 9 §8.4.3).[1][11][12]

These are the project's 5 V, 100 mA preconfiguration and 2.5 mA USB 2.0 suspend screens (`review.md:82–84`, `screens.py:115–140`).[4][7]
They are not blanket limits for every Type-C source. Manufacturer-only lookup excludes independent USB-IF archive, timing and exception verification.[4][7]

The direct branches are R13/R14 (91/10 kΩ) and RN113.4–5/RN111.2–7 (100/5.1 kΩ). Both use the −1% screen. In this case the input supplies SYS through the linear path without battery supplement.[1][2][11]

| Quantity at connector or stated branch | mA | Basis |
|---|---:|---|
| Direct divider load | 0.09806 | `5/(101×0.99) + 5/(105.1×0.99)` in V/kΩ |
| Suspend room for U106 input and all remaining loads | 1.40194 | `2.5 − 1 − dividers` |
| Active SYS branch | 27.88235 | `30×3.3/(0.85×4.5) + 2` |
| Active total before omitted leakage and transients | 28.98041 | SYS branch + 1 + dividers |
| Margin to 100 mA | +71.01959 | charge off, active assumptions |
| Margin to 2.5 mA | −26.48041 | same active assumptions |

In the active case, 450 mA leaves 14.61 mA after resident, bias and upper charge setting (unrounded). Direct dividers bypass U105. At the 1.5 A trial source the margin is `1500 − 498 − 1 − 0.09806 = 1000.90 mA` before omissions.[7][11]

**Conditional, not a measured failure.** U105 p 6 gives 0.75/1 mA typical/max **charge enabled**, zero charge current, VIN 5 V, BAT 3.6 V, SYSREG 4.5 V.[11]
The 1 mA allowance is not a CE-high bound. Its 30 µA sleep example uses VIN 3.6 V, BAT 3.7 V.[7][11]

- At 100% conversion the remaining budget buys 1.912 mA at 3.3 V from 4.5 V before other loads. A 1 mA output alone needs 52.31% efficiency.[7][12]
  U106 p 5 lists VIN+VINA quiescent current of 25/35 µA typical/max at 3.6 V and zero output current.[12]
  It does not bound loaded 4.5 V forced switching.[7][12]
- U106 Fig 10 p 14 plots **below 30%** at 3.6 V in, 3.3 V out, 1 mA, power-save disabled.[12]
  That implies over 3.05 mA input at that point only. Fig 16 p 15 at 4.5 V starts with a **10 mA** load curve.[12]
  Neither bounds zero-load loss.[12]
- WCH p 23 Tables 3-6 to 3-8 give 4.2 mA typical running at 48 MHz with all peripherals.[9]
  Stop without independent watchdog takes 75 µA typical. Standby with watchdog and auto-wake off takes 51 µA typical. These are not complete resident states or maxima.[9]
  RP Table 1692 pp 1343–1344 powers down the USB PHY.[18]
  It cannot prove live suspend. Game loads come from PACK, not directly from SYS.[1][18]
- D1.5 and Q101.3 also touch VBUS.[1]
  D1 Table 2 p 2 specifies 150 nA maximum at 5.25 V, 25 °C.[21]
  Q101 tests gate leakage at ±12 V, zero drain bias.[14]
  Neither closes total connector current.[1][14][21]

**Still open:** pause versus switch timing and signed cell current through taper, timeout and restart. Total connector current needs verification through suspend entry, retention and resume. Include power-only and data sources, both orientations, downgrade, reverse feed, game off, reset, ROM and silent peer. This review includes no live tests, hardware changes, firmware, build or power release.[4][20]

## Evidence record

Private desk review · 2026-12-21 PT · `62c92b55853067b30dc17cb1d3c2fec483c364e9` (2026-12-21 UTC) · `gpt-6.3-astra`

Session: `local-7aeb2f0a94dfaeb3ab8d2b4c0db8495f0d86caa8b6a4634231f7e9e0d012d0b3`

Root: `/home/fungj/projects/gameyboy-cart`. The 544 distinct pin rows match 135 references by identity. Parts and positions agree on 118 fitted and 17 bare. This checks the exported nets and population, not copper.[1][2][3]

Pins SHA-256: `00ee66e45e7abc8bd287b1b6c095241715aca58dbe2ae88292e0ad003d9a2586`

Pages above are printed numbers. Add two for WCH PDF positions and one for Raspberry Pi. WCH dates are file metadata, not asserted release dates. The table identifies the exact manufacturer editions read on the review date.

| Document | SHA-256 |
|---|---|
| [8] TI TXU0202 SCES942A, Mar 2022 | `f8e3f51edcccf12c7e991bec54cf1747a7fd84dccd23b875f326a3e631241ef2` |
| [9] WCH CH32X035 data sheet V2.3, PDF created 2026-09-08 | `a3f2a0f66cfc75368ed5d71b44cfba0d18170efe1a3295bc90a8b647a4913aba` |
| [10] WCH CH32X035 manual V2.0, PDF created 2026-11-10 | `16613cebdfcff40c108ecfe54a27975c1f0f8a84bd4b0d8f2770ac85e0ff5fce` |
| [11] TI BQ25185 SLUSF65B, Aug 2026 | `c73ed7d63e6532bb05e26df30edd37c6ac2de310c1222a84a77625e15e133684` |
| [12] TI TPS63031 SLVS696D, Apr 2020 | `7332b6b39605281419571ff4564e6bda5217dbaa2458b77b130bb81956d20a54` |
| [13] TI TPS63020 SLVS916I, Oct 2019 | `d117773bb7370fd79377bc70ce987eec3469ea5979547a09df52fca5f95b2e69` |
| [14] AOS AO6800 Rev 5.1, Mar 2024 | `3aee61d24655b16584ecbbf312ae3c4714003166c190bfc2c77715da2e467afc` |
| [15] onsemi FSUSB42/D Rev 3, May 2022 | `059cff5b5e3fcf5be1476f4cd8bd12fd5bb69e0c5504987a7968c16369293ee5` |
| [16] TI TLV6700 SNVSAV2B, Nov 2019 | `b97ac5c46caafd69bb762ee3da123e7906fb68394f552455a51b41385890c2fc` |
| [17] TI TMUX1511 SCDS390B, Mar 2025 | `04291b41a68347fedbbb0776aa44f500eaca65f2ca3af0e022ee60d41c7b1e9f` |
| [18] Raspberry Pi RP2350 DS-4, f6dffdf503a8, 2026-11-19 | `b048edd5bed92643912697e04c70f3e482c9b7db88375863d21faf1cae09c537` |
| [21] ST USBLC6-2 DS4260 Rev 7, Dec 2021 | `bc30154f310cd631043214ed52571daefe04270587ec55072d49a23bd18b9068` |

## Sources

[1] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/pins.csv
[2] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/parts.csv
[3] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/positions.csv
[4] ../../../../../projects/gameyboy-cart/schematic/stage-2c/pocket-01/review.md
[5] ../../../../../projects/gameyboy-cart/schematic/stage-2c/pocket-01/link.py
[6] ../../../../../projects/gameyboy-cart/schematic/stage-2c/pocket-01/test_link.py
[7] ../../../../../projects/gameyboy-cart/schematic/stage-2c/pocket-01/screens.py
[8] https://www.ti.com/lit/ds/symlink/txu0202.pdf
[9] https://file.wch.cn/download/file?id=443
[10] https://file.wch.cn/download/file?id=445
[11] https://www.ti.com/lit/ds/symlink/bq25185.pdf
[12] https://www.ti.com/lit/ds/symlink/tps63031.pdf
[13] https://www.ti.com/lit/ds/symlink/tps63020.pdf
[14] https://www.aosmd.com/sites/default/files/res/datasheets/AO6800.pdf
[15] https://www.onsemi.com/download/data-sheet/pdf/fsusb42-d.pdf
[16] https://www.ti.com/lit/ds/symlink/tlv6700.pdf
[17] https://www.ti.com/lit/ds/symlink/tmux1511.pdf
[18] https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf
[19] ../../../../../projects/gameyboy-cart/bom/stage-2a/vape-14/results.json
[20] ../../../../../projects/gameyboy-cart/layout/stage-2c/route-review/README.md
[21] https://www.st.com/resource/en/datasheet/usblc6-2.pdf
