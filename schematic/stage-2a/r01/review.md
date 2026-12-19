# 2a / r01 | independent findings and disposition

These are findings on intermediate snapshots, not approval of the final schematic. The input was the [handoff](../../../bom/stage-2a/prepcb-03/README.md) at `28c79a0`. The final [pin table](terminals.csv) controls the replay. The [source register](sources.csv) gives manufacturer page references and document hashes.

## Controller and interfaces

An independent reader checked U1 against WCH V2.3, printed page 11, bottom figure and table 2-1. U1 uses the G8R6, not the G8U6. Keep PC10, PC11, PC14, PC15 and PB5 inactive. They share physical pins with PC17, PC16, PA12, PA13 and PB1. PC17 has a boot pull-down. Require `USER.RST_MODE=00` readback on PC3 before recovery credit. The default `11` is GPIO. PB7 and PB8 are software open-drain pins. No reliance on lot-dependent I2C or ADC3/7/11/15.

- D1 cathodes 1–3 return to ground. Blue, red and green anodes are 4, 5 and 6. SW1 shorts A–B and C–D internally. Press joins the rows.
- J1 uses project IDs 1–12 for the tails. With the mouth down, the sequence is A1/B12, A4/B9, B8, A5, B7, A6, A7, B6, A8, B5, B4/A9, B1/A12. IDs 13–16 are shell connections to ground by design. They are not data contacts.
- [Molex header](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/436/43650/436500324_sd.pdf) sheet 1 gives 3–2–1 with the two nails below. [Housing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/436/43645/436450300_sd.pdf) sheet 1 gives 1–2–3 at the mating face, latch up. [Pack drawing](../../../bom/stage-2a/interfaces-01/evidence/pack.pdf) does not map the signals to those cavities. J2 uses `POS/NTC/NEG` deliberately. Do not assign a numbered footprint from wire colors.
- U3 pin 1 follows the explicit open instruction on page 4 for this study. Page 3 grounds it. Page 5 changes the reel name. The conflict prevents pin freeze. Neither the drawing nor a pull-down proves active-high idle and release behavior. Do not infer a pneumatic connection from the bottom ring.
- [SW2/SW3](../../../bom/stage-2a/prepcb-01/evidence/ESE18L11A.md) are separate normally open contacts. The nominal closed branch takes 300 µA at 3.3 V. Independent travel and coverage remain unknown.

## Monitor pins

A separate reader checked all 85 terminals of U7–U17 against manufacturer pin tables at the integrated `all5` snapshot. The reader found no swap or prohibited strap. The number-to-net assignments carry forward. U11.5 is a switch output. U15.3 and U15.7 are a limit input and delay strap. U17.6 is an open timing output. U17.7 and .8 are the same supply output. The symbol uses one power driver for that pair. Use DCT SSOP for U12 and DSG WSON for U17, not colloquial package names.

U12 and U13 physically pass current in either direction. KiCad models their channels as passive connections, not independently driven digital buses. Modeling them as digital bidirectional drivers generated three conflicts at U12.2/.6 to ground and U13.9 to V33. No project rule or exclusion waives them. Check current and pin voltage separately. `open_collector` represents open drain. Fuse output pins identify the supply after the fuse for electrical checks. They do not assert that power is present. RN1 pairs 1–8, 2–7, 3–6 and 4–5 follow Uniroyal JLC-01-015 page 4.

## Power-only review

`pow03` used the earlier U24 fault-output variant. Its export hash was `5baecf292c8ac34c907f16a6031fbbdf900d2fe6c46f865d06cf89f00eaa2a12`. The reviewer found that a high U44.8 could preserve charge permission through loss and return of the advertised current. The revision now checks `SOURCE_A` at U95.1 and `SOURCE_B` at U102.12. U47 and U107 store separate grants. With U44.8 high and both CC observers losing the same signal, the settled command pair now returns `00`. If one grant itself sticks high, a single command can return. See `held_charge_restore` in [results](results.json). Check current with the other control ineffective before crediting either stop.

U24 now uses the 474L circuit-breaker option, not 470L. Pin 3 is power good. Pin 4 senses R58/R59. The overvoltage threshold is not a clamp. Typical falling threshold at USB_F is 4.7524 V. A previous overvoltage event can prevent recovery at 5 V. R14 follows CHG_IN, whereas TI gives the CE input thresholds at 1.8 V pull-up. Bias during startup and decay remains a hold.

## First integrated review

The reviewer checked `all1` with terminal hash `54b6d7d7ff9dd2986d6503d4bddf62b981609ee5a9020aaf4cb065fe642b4766`. The bits below mean `U17.3 / U11.1 / Q4.1`, not socket current.

1. U91.6 stuck high could give `111` at armed idle. U21.5 now receives a separate `COMMAND_B` through U95, including `ANY_REQ`. The fixed-output sweep still permits a single asserted command. It found no dual command at idle.
2. High demand survived loss of `HIGH_ROOM`. U73 and U95 now revoke on an invalid active selection. Recovery with the request held needs another authorization.
3. Loss of contact after arm did not revoke it. U103.3 now checks the contact window while waiting. U104.3/.6 clear the respective grants. The short between the final sample and first energy remains a physical timing question.
4. `WATCH` stuck low removed timing in both modes. U103.6 now observes both commands separately. U105 checks a second pair of timing capacitors. U106.8 removes `PORT_RST` through U96. U104.11 routes expiry to U81. Minimum pulse width, propagation, comparator loss and simultaneous events remain open.
5. `MISS` canceled its own trigger through `HEALTH`. The live inhibit no longer feeds `MISS` straight back to `WATCH`. U81 stores the severe decision. The model rejects combinational cycles. It cannot prove capture on a collapsing rail.

The editor also reproduced a direct preheat-to-draw transfer with no low request interval. U97 now records the two requests. U98 denies the other mode until rearm. The regression covers both transfer directions. These changes need an independent review of the final export before any release decision.
