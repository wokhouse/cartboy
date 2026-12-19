# gameyboy-cart · stage 2a · r02

**verdict: hold before the power schematic.** the nine starting components still fit the product brief. the proposed way to start, supervise and stop them does not fit the budget. it also leaves safety functions without a demonstrated implementation. do not turn this estimate into a schematic, placement plan or order. keep the cell and heater disconnected.

**next decision:** can one protected 5 V inlet power the checks before charging and independently revoke both charging permissions on source loss? first compare a clean 5 V attach with return to 5 V after an overvoltage trip. use a depleted pack, a held request and a charge feed that starts open in the analysis. require a true disconnect and fresh checks after the trip. do not force startup through the charger. evaluate the complete cost and count of that inlet before expanding the design.

[power and permission diagram](architecture.html) · [single parts inventory](inventory.csv) · [responsibility matrix](coverage.csv) · [pin map](pins.csv) · [five-board prices](orders.csv) · [validation plan](validation.md)

## what broke the budget

counts overlap. chip packages exclude the indicator. non-passives include chips, connectors, switches, the indicator and fuse. the last two columns show **only priced consumption** per board at five boards. the support and protection rows are a comparison, not qualified selections.

| cumulative scope | chips | non-passives | positions | non-passives | all priced parts |
|---|---:|---:|---:|---:|---:|
| target | 10 | 15 | 50 | $5 | $8 |
| review above | 15 | 20 | 65 | $8 | $12 |
| original nine + 19 support positions | 5 | 9 | 28 | $6.2183 | $6.7285 |
| two output capacitors instead of one | 5 | 9 | 29 | $6.2183 | $6.7505 |
| reset, boot and indication | 6 | 10 | 35 | $6.9670 | $7.5279 |
| inlet, startup, charge control and pack fuse | 13 | 18 | 58 | $11.0400 | $11.6466 |
| occupancy, draw, selection and measurement | 15 | 22 | **73** | $12.9669 | $13.6192 |
| protection and memory reservations | 23 | 31 | **112** | $18.7428 | $19.9536 |

**the first count failure occurs before the last protection group.** power leaves seven positions to reach 65. the next group needs 15. that triggers architecture review. the final row shows the extra exposure if we kept this approach. it does not approve more parts.

- 29 reference positions plus 83 conditional reservations. 103 have prices. nine have no price. 13 further questions have no fixed quantity. the 112 count is neither a complete board nor a proven minimum.
- the 22 additional non-passives alone take the 29-position start to 51, even with no support. at 65 they leave room for 14 more passives instead of the 61 in this approach. better resistor packing alone cannot solve this.
- the nine original parts plus the proposed source detector and breaker alone cost $9.3236. that already exceeds the $8 non-passive review line. the priced subset costs $99.7680 for five boards before losses. this is not an assembly quote.
- no proven reduction relative to the 422 trial placements in `r01`. the missing checks matter. do not subtract this subtotal from that connected design and call the difference a saving.

## decisions from the seven phases

| phase | result | evidence |
|---|---|---|
| 1 · baseline | keep the original nine. start with 29 rather than the 126 pre-CAD reservations | [reconciliation](selection.md), [running counts](counts.csv) |
| 2 · ownership | one `CH32X035G8R6` owns ordinary behavior. independent physical stops must still work if it hangs. no second controller, programmable logic or duplicate normal state machines | [12 functions and five outcomes](coverage.csv) |
| 3 · power | prefer a separate logic branch before the charge feed. reject charge-dependent boot, 4.2 V selection, unrestricted USB and the thermistor pin as sole protection | [startup states and electrical limits](engineering.md), [corner results](results.json) |
| 4 · interfaces | reserve all 28 pins. lower the analog source impedance. keep physical plug detection. refuse invalid or unavailable levels | [pins](pins.csv), [36 inert-load corners](load.csv) |
| 5 · integration | use integrated source classification and supply selection for the comparison. no candidate combines independent cutoff, timing, retention and sensing with demonstrated coverage | [alternatives, prices and service limits](selection.md) |
| 6 · challenge | apply the earlier failures to this one proposal. preserve independent shutdown and no restart. all 12 implementation rows remain on hold | [73 policy traces](challenges.csv), [27 stop obligations](stops.csv), [fault review](validation.md) |
| 7 · decision | return to architecture review. no permission for capture, fabrication or powered work | [part tiers and stock](prices.csv), [order scenarios](orders.csv), [source documents](evidence/documents.csv) |

## what has to change

1. **power first.** the breaker comparison can admit a clean 5 V input but stay off when the same 5 V returns after a trip. changing its divider alone cannot guarantee both a trip by 5.5 V and reset at 5 V. the source detector also has a false-grant failure. prove a bounded first supply, source withdrawal, charger disable through ramps and an independent feed stop. a lost grant must erase permission.
2. **then prove a maintained stop.** independent timing must see both final commands. the proposed timer releases when its trigger clears. opening the series switch can leave enough stored voltage for another converter attempt. compare the actual socket with the accepted setting. bound interruption time and energy before any retry. a persistent marker alone cannot authorize a clean restart.
3. **resolve external evidence without guessing.** require the keyed pack cavity map, protector and fuse curves, temperature coupling, and matching puff-sensor reel and pin instructions. require dry pressure and barrier travel evidence. these block their own sheets. no production cell size or heater setting is due now.
4. **count again before drawing.** challenge any proposal above the review thresholds with a smaller alternative. no deletion without equivalent coverage. do not add a string of logic parts to rescue this estimate. if a combined inlet still misses, request an explicit architecture or budget decision. do not silently change the product requirements.

## review boundary

| complete-parts criterion | status | reason |
|---|---|---|
| 01 scope | hold | all functions assigned, physical guards incomplete |
| 02 simplicity | partial | nine commercial sites reconciled. no demonstrated passing minimum |
| 03 completeness | fail | missing quantities, values, independent guards and footprint checks |
| 04 envelope | partial | static calculations only. no measured dynamic or thermal limits |
| 05 protection | fail | unresolved current, first-feed, retention and recovery cases |
| 06 access | partial | controller and fixture access reserved, not physically checked |
| 07 sourcing | hold | missing lines, sensor process conflict and timer stock exception |
| 08 accounting | partial | priced subset and minimum scenarios, not a complete quote |

[product decisions](../../commercial-510-01/product-decisions.md) · [architecture](../../architecture-02/README.md) · [outcome matrix](../requirements-01/matrix.csv) · [count rules](../acceptance-01/README.md) · [pre-CAD corrections](../prepcb-03/README.md) · [prior failure record](../../../schematic/stage-2a/r01/review.md)

one owner prepared the proposal and performed the self-checks. the previous power and command reviewers examined `pow03` and `all1`, not this revision. earlier pin reviews do not qualify these parts. the [earlier independent brief](../prepcb-03/independent.md) did not assess a complete design. no independent sign-off applies here.

## replay

from this directory, with the unchanged local checkout at `28c79a0` plus the existing `r01` study:

```sh
sha256sum --strict -c SHA256SUMS
sha256sum --strict -c inputs.sha256
(cd ../../../schematic/stage-2a/r01 && sha256sum --strict -c SHA256SUMS)
(cd ../../.. && sha256sum --strict -c bom/stage-2a/prepcb-01/sources.sha256 && python3 -B bom/stage-2a/prepcb-03/reconcile.py)
python3 -B review.py
python3 -B -m unittest discover -v
```

`review.py` checks the stored outputs without writing by default. [inventory](inventory.csv) is the only source of quantities. [catalog observations](evidence/catalog.jsonl) are frozen price inputs from 2026-12-18 PT. the checks do not contact a supplier. the scripts test accounting, corner calculations and abstract policies. they do not test a circuit. preserve this study and start a separate revision for changes.
