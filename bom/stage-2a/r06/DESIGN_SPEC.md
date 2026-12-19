# stage 2a / r06 — smaller control and power trial

**hold before schematic capture.** retain the two corrections below as requirements for the next design. do not adopt this 161-position register for layout. it is a priced, conditional trial, not the population of the [r01 drawing](../../../schematic/stage-2a/r01/README.md). leave battery and heater disconnected. no board, build, firmware, factory or energization approval.

[one parts register](inventory.csv) · [pin budget](pins.csv) · [twelve functions and tests](coverage.csv) · [engineering evidence](engineering.md) · [results](results.json) · [source locators and digests](evidence/sources.csv)

## what changed

- **charge could restart on a delayed first command.** the first r06 proposal erased the active command but preserved an unused permission. prepare, withdraw permission, restore it, then deliver the delayed command: the two feed commands reached `11` without new authorization. use the existing second flip-flop in each package as an affirmative permission instead. clear both stages on loss and clock them separately. in [credit.csv](credit.csv) the old behavior permits `11` in 12 of 96 modeled histories with zero or one missed clear. the revision permits none. all 96 separately reach `11` after fresh preparation. missing both clears still defeats this. no added position.
- **a short could look like a valid load.** repeated samples alone cannot reject a correlated converter error. after including the return shunt and both measurement taps, the old 2.5 V reference gives a **−9 count** separation in the adverse case. use the 1.4 V reference only for the inhibited contact check, then require a verified return to 2.5 V before qualification. a modeled short with a +64 count jump now reaches at most 290. the acceptance band begins at 310; the lowest healthy code is 327. this depends on amplifier, settling and reference limits that have not been established on the board.
- **two shared decision packages no longer own both stops.** the [r05](../r05/DESIGN_SPEC.md) split variant left both commands high for six combinations involving `Umatch` and `Uvalid`. neither exists here. two independent sets of current checks, voltage comparisons and finite timers replace those functions. [60 new package challenges](packages.csv) start at `11`; 28 end at `00`, 16 at `10` and 16 at `01`. no joint restart on restoration or the next unarmed edge. these are different component sets, not 60 identical reruns or a safety rate. commanded off is not measured interruption.

## architecture decision

chip substitutions were reopened for study. the [product functions](../../commercial-510-01/product-decisions.md), [five required outcomes](../requirements-01/matrix.csv) and [review thresholds](../acceptance-01/README.md) remain unchanged. one standalone board; regulated output, automatic draw, one deliberate fixed cancellable preheat, real pressure switch, local controls and indication. no game electronics, usb data or separate safety fixture. the main controller owns policy; the second can only withhold its series path. an unlocked draw can continue without a game peer. game activity cannot initiate heating or service.

```text
controlled 5 V -> inlet protection --+-> selector <- protected, fused pack branch
                                     |       +-> 3.1 V logic, reset and both checks
                                     +-> feed A -> feed B -> charger -> pack branch
protected pack -> fuse -> signed sense -> pack branch -> regulator -> stored bank
stored bank -> pole A -> pole B -> series choke -> inert terminal -> current sense
logic -> separate timed test switches and current limits -> terminal (diagnosis only)
```

`U1` and `Uv` are separate `MSPM0G3507SPTR` packages. only `U1` sets the level, converter enable and user policy. each owns its own drive, timer, fault inputs, charge control and advance fault record. identical silicon, common supply, shared sensors and common design errors remain shared risks. this changes the controller and service fixture of [architecture 02](../../architecture-02/README.md) **only in the trial**. do not silently transfer the original programming method or treat a chip screen as adoption.

### nine reference choices

| [comparison site](../commercial-delta-01/commercial-delta.csv) | trial owner | disposition |
|---|---|---|
| USB1 | J1 | retain power-only `TYPE-C-31-M-12`; socket is not plug detection |
| SW1, LED2 | SW1, D1 | retain button and RGB. LED1 remains combined, not a second indicator |
| U1 | U4 | replace `BQ25185DLHR` with `BQ25170DSGR`. two upstream feed stops; no enable or system rail assumed |
| Q1 | U11 | retain `TPS62827ADMQR` and regulated bank. reseat feedback values, do not count the trial's `Q1` as this converter |
| U4 | U1 | replace `CH32X035G8R6` for this study. `Uv` is additional, not one of the nine |
| +logic | U6 | replace `TPS63031DSKR` with `TPS7A2031PDBVR`, accepting loss of low-pack operation |
| +draw, +pack | U3, J2 | retain `YLLCGQ-01-2718-DA1` and `436500324`, subject to interface evidence |

commercial U10/Q4 remain one external protected-pack function. full [r05 change ledger](changes.csv): 87 retired, 53 additions, 21 code swaps, 17 same-code purpose edits, 70 retained. [retirement rationale](retired.csv). the 34-position difference is conditional, not verified savings. the count of 161 has no relationship to any legacy board with the same count.

## cost and count

| scope | semiconductor packages, no LED | non-passive positions | all positions | non-passive USD | electronics USD |
|---|---:|---:|---:|---:|---:|
| target | 10 | 15 | 50 | 5 | 8 |
| review above | 15 | 20 | 65 | 8 | 12 |
| r05 | 56 | 65 | 195 | 30.1306 | 35.0281 |
| r06 through inlet and supply | 10 | 18 | 45 | 6.9125 | 7.1919 |
| plus pack and charger | 15 | 24 | 60 | 11.5040 | 11.9218 |
| plus temperature coverage | 17 | 26 | 72 | 11.9882 | 12.6520 |
| through regulator and terminal stops | 26 | 35 | 106 | 16.6754 | 19.2189 |
| r06 including both controllers and support | 36 | 45 | 161 | 24.0016 | 27.0393 |

these are nested counts. each row pools five boards independently at consumption, not an incremental price. 116 passives. 72 purchase lines: 14 basic and 58 extended catalog classifications. excluding the held pressure sensor alone gives $26.8783, not a functional alternative. no allowance for unknown additional hardware. [all subtotals](totals.csv) · [per-code price and stock](prices.csv).

**the limit is not just the controllers.** the nine equivalent chips and interfaces plus `Uin Umux Ubus Q1` already cost $8.5220 before support. even making groups 07–10 free leaves 106 positions. deleting all passives leaves $24.0016. neither subtraction makes a circuit. the main expenses are the processor pair ($2.8948), signed battery monitor ($1.9660), two current comparators ($1.6412) and three mechanical witnesses ($1.6260). each deletion loses a named observation or veto. the [integration comparisons](alternatives.csv) include an intentionally optimistic 134-position combination that still costs $30.7824 and lacks equivalent protection. this is not a lower bound on other architectures.

saved assembler observations: 2026-12-18 15:31:25–21:11:21 PT. [new records](evidence/added.jsonl) extend r02–r05 without refreshing those snapshots. search and detail identities and tier ranges agree. compare the smaller stock reading. consumption is $135.1965 for five. minimums applied after adding placement losses give $145.38730; losses added after minimums give $148.21390. a separate inventory-purchase calculation gives **$156.82530 theoretical only**: `U6` / `C2877858` has 36 listed against a purchase minimum of 37. it covers five placements from stock. no stock reservation or binding quote. fees, board, inspection, shipping, taxes, service fixture, pack, leads, socket and seals are outside these sums.

## next decision

**do not start another one-chip swap or draw this trial.** addressing the count requires changing the input, pack, thermal and output blocks together. the first technical discriminator is whether a complete independent stop can meet the time and residual-energy limits. at a proposed 8 A screening ceiling the assumed circuit allows 2.611 µs from full comparator overdrive through isolation. 3 µs fails. this is not an allowable exposure. obtain independent limits for the emulator, protection parts and eventual load before taking credit for any delay. reject a path whose guaranteed worst-case delay or measured residual exceeds those limits. a missing bound fails.

this ends the pre-schematic study with a hold. the eight acceptance rows remain incomplete. see [engineering checks](engineering.md) for the exact failure tests and what would change the decision. no added hardware is authorized by the tests.

## offline replay

from `bom/stage-2a/r06` run `bash verify.sh`. it verifies inputs first, runs the regressions and reconstructs the reports in memory. it does not refresh prices or write a new manifest. the project root readme is a hashed input to r02; this handoff deliberately does not rewrite it.
