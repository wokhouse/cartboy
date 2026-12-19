# stage 2a / r04: the charge path can restart when a request returns

**hold. reject this power substitution.** keep the two-stage release check as a regression test. do not replace the original nine, draw a schematic or connect a cell or heater. this study changes no board.

## what changed in the model

one request dropped while the other stayed high. the first version let the same request close both battery switches again. the revision uses the second half of each existing memory chip. each request now clears its own second permission on release. restoring the request cannot restore that permission by itself.

| event, with the charger forced on | one stage | two stages |
|---|---:|---:|
| authorized | 11 | 11 |
| A released, B held | 01 | 01 |
| A returned, no new authorization | 11 | 01 |
| full denial, both released | 00 | 00 |
| fresh valid sequence | 11 | 11 |

the bits denote modeled conducting poles A and B, in that order. `01` interrupts the series path but leaves B on. this does not measure cell current. a false clock pulse after release still produces `11`. a missed release can do the same. neither design has physical safety approval.

[before and after](results.json) · [timing sweep](timing.csv) · [fault cases](sequences.csv) · [electrical checks](engineering.md)

## why this does not fix the count

this is one matched replacement experiment on [r03](../r03/DESIGN_SPEC.md). all other positions stay in the price comparison, including the rejected programmable guard. it is **not** a proposal to fit that guard. no one reviewed a finished electrical design. the [r01 drawing](../../../schematic/stage-2a/r01/README.md) remains on hold.

| comparison | positions | chips | non-passives | per board at five |
|---|---:|---:|---:|---:|
| r03 power comparison | 45 | 15 | 17 | $10.8112 |
| integrated power comparison | 40 | 17 | 19 | $9.0775 |
| r03 complete trial | 143 | 35 | 44 | $46.7965 |
| integrated trial | 138 | 37 | 46 | $45.0628 |
| [target](../acceptance-01/README.md) | 50 | 10 | 15 | $8 |
| review above | 65 | 15 | 20 | $12 |

`NPM1300-CAAA-R7` combines input detection, power selection, charging and the logic rail. it displaces `U4` and `U6` from the nine in this experiment only. `U1 U3 U11 SW1 D1 J1 J2` stay. moving both physical stops to the battery side lets the checks start from the port before charging. it also puts two voltage drops in the battery return. the 3.60 V startup screen misses reset release by 283 mV. the old 150 mA rail also fails the new power-on current budget. do not treat the 5-position difference as qualified.

the comparison removes 33 positions, adds 28 and changes 3 retained codes. the power subset includes the supply parts, inlet, charge, current monitor, `U2 Ua Ub` and replacements. [audit.py](audit.py) defines both sets. the same supporting parts outside this subset still count in both full totals. the two-stage check uses spare sections, not another placement. if those sections cannot serve locally, split them and recount.

### the next design decision

**change the output and input architecture together.** keeping the r03 controls, sensors, clamps, fuses and regulated selector uses 41 positions and 17 non-passives. that leaves 24 positions, **3 non-passives and $1.2165 of non-passive cost** before review. the original charger alone costs $1.6031. adding its support and the original logic supply leaves only one non-passive slot. that is before the independent stops. these are conditional limits on named parts, not evidence that the requirements are impossible.

use the [29-position row](allowance.csv) as the next comparison boundary, before committing to a converter. above that row, the input, output and enforcement together have 36 positions and 5 non-passive slots before review. the first question is whether a factory-supported regulated power stage can combine preset selection, delivered-current sensing and maintained fault cutoff. count the separate surviving stop and its bias. if that partition fails, reopen the 29-position subset. do not repeat a charger-only or logic-only replacement. a fixed trip that retries, a status flag or a switch before a charged bank does not meet the requirement.

## evidence and replay

- [one conditional inventory](inventory.csv) · [reference changes](disposition.csv) · [cumulative and alternative totals](counts.csv) · [pooled prices](prices.csv). the [capture assignments](capture.csv) supersede the one-stage roles in [ports](ports.csv) and the unused-section labels in the inventory. [controller](controller.csv) keeps the serial and debug pads.
- [catalog additions](evidence/added.jsonl) supplement the pinned r02 and r03 snapshots. 65 distinct codes in the trial. the observations span december 18, 2026, 15:31–18:14 PT. the lower stock count covers consumption and each listed loss scenario. `C25346894` had only six pieces and requires standard assembly. no reservation or quote. the `U3` assembly conflict stays open. no board, manufacturing fees, shipping or external assemblies included.
- [maker pages](evidence/web.csv) · [pdf identities and hashes](evidence/documents.csv). `W01` through `W37` identify manufacturer sections. the web table records locators, not archives of the original bytes. see [r03 coverage](../r03/coverage.csv) for the unchanged requirements and [interfaces](../interfaces-01/README.md) for the pack and socket.
- the [source manifest](inputs.sha256) protects inherited evidence. [comparison.sha256](comparison.sha256) covers the frozen quantity comparison only. the root readme is a pinned earlier input. no redirect.

from `bom/stage-2a/r04`, run without network access:

```sh
sha256sum --quiet --strict -c SHA256SUMS &&
sha256sum --quiet --strict -c inputs.sha256 &&
sha256sum --quiet --strict -c comparison.sha256 &&
(cd ../r03 && sha256sum --quiet --strict -c SHA256SUMS && sha256sum --quiet --strict -c inputs.sha256) &&
(cd ../r02 && sha256sum --quiet --strict -c SHA256SUMS && sha256sum --quiet --strict -c inputs.sha256) &&
python3 -B -m unittest -q && python3 -B audit.py
```
