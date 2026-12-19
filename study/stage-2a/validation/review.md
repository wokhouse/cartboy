# independent disposition · 03c / minimum-04

**hold.** the routed cutoff is electrically separate from the normal enable in the export. the hardware is not qualified to stop every credible fault. the board below is for disconnected review only. no physical tests were performed.

| export | evidence and decision |
|---|---|
| `93fb58a` / 03 | one open via at (20.68, 29.50) mm disconnected both voltage observers while leaving `U5.10` connected. `U7.3` could lose both drive and pull-down. a via also occupied the rear seal. reject. |
| `9612c0a` / 03b | split the bus feeds. the same open removes only `R7.1`. paired clear transitions and a second switch input via fix those specific losses. review then found either of two single vias could interrupt release from `U10.13` to `U8.13`. the protection logic could lose supply with the controller still powered. reject. |
| `fde4faf` / 03c | added 14 vias and 26 segments without changing the circuit. reviewed [copper](../../../layout/stage-2a/route-03/Minimum.kicad_pcb) and [schematic](../../../layout/stage-2a/route-03/Minimum.kicad_sch) agree on 278 numbered terminals, 71 electrical groups, plus two isolated unnumbered header lands. 839 tracks and 180 vias agreed with export. the reviewer independently reconstructed drilled films at 10 and 12.5 µm. both matched on 184 individual plating-loss trials, including four shield slots. targeted corrections verified; no release. |

review scope: separate read-only desk reviewer, no supplied project scripts executed. 03c board SHA-256 `d5e7f7b9a394b881bdf0704a4c10da7156724d7c4859012fa1979137260a3825`. review snapshot manifest `72aa95608ba444ebfca7b8be47b93f13aabf8748187870ffefcee50deeccfb12` covered 17 inputs. entry and exit checks matched. the 03c board bytes in the checkout match that review. [replay](../../../layout/stage-2a/route-03/verify.py) produces fresh disposable plots and a separate geometry calculation. it is not the independent reviewer's software.

## single open, same seven nets

number of plated-hole openings that separate any intended terminals, not a failure rate. the control retained the drill opening but removed its interlayer connection. the count changed because the copper changed. the in-house replay and independent partitions agreed on these totals.

| net | 03b | 03c | remaining effect |
|---|---:|---:|---|
| `accept` | 2 | 0 | pressure release remains connected |
| `clear` | 0 | 0 | all six terminals remain connected |
| `v33` | 10 | 0 | this does not test a damaged regulator or a brownout |
| `window` | 2 | 1 | `R21.1` can lose connection, not `U9.5 → U7.3` |
| `usb` | 5 | 4 | one inlet terminal, controller divider or charger branch can be lost. `R15.1` retains a path to the inlet |
| `cc1` | 2 | 2 | `U3.10` or `U10.4` can lose observation |
| `cc2` | 2 | 2 | `U3.11` or `U10.6` can lose observation |
| total | 23 of 37 | 9 of 51 | other nets and failure types excluded from this subtotal |

transverse cuts in the common face trace can still isolate `U7.3` or the port veto. a redundant hole does not protect a shared trace. independent review also identified the same enable-restart sequence in all three revisions. `U7` stays commanded on during a brief `EN` drop with pressure held. a new rise before expiry can conduct without fresh pressure. a false pressure assertion is shared by both controls. 4.7 s is only a model input. the 0.38 mm switching throat and component temperatures need qualification. see the [actual fault table](../../../bom/stage-2a/minimum-04/faults.csv) and [full list of design limitations](../../../bom/stage-2a/minimum-04/DESIGN_SPEC.md).

## freeze decision

against the [eight acceptance rows](../../../bom/stage-2a/acceptance-01/README.md), accounting and identity are reproducible for the trial set. physical completeness, equivalence to commercial behavior, the operating envelope, protections, safe observation and sourcing are not established. the cutoff is justified by a frozen enable that layout alone cannot withdraw. its 21 placements push non-passives over the review cost line. neither the assembly path nor the finished cost is confirmed. the [five outcome rows](../../../bom/stage-2a/requirements-01/matrix.csv) all remain held, including positive plug detection. there is no cover switch. a passive, electrically silent plug has no identifying input on this receptacle.

**next design gate:** require a new request after any stop, including a brief enable drop. inhibit restart independently of the controller; check the timer cannot grant fresh energy on brownout. independently block charging and measure temperature without losing the healthy cold-start path. reject any proposed solution that merely restates the firmware policy, or whose protective supply depends on the permission it must first grant. resolve the thermal, output, pressure and assembly rows before a release review. no further via changes can substitute for these circuit decisions.
