# stage 2a · part freeze and five-board cost

**hold.** [orders.csv](orders.csv) uses the final [minimum-04 parts](../../../bom/stage-2a/minimum-04/parts.csv), not the earlier audit. `R18` now matches `R17`: `C95204`, 10 kΩ ±0.1%, 0603. its nets remain `v33 clear`. the old 100 kΩ `C25803` row is not used for `R18`. no footprint is frozen. manufacturing, unresolved lines and the finished board cost are unknown.

## historical parts only

<!-- cost:start -->
| five boards, usd | 03 lot | 04 pieces | 04 lot less `U4` | 04 lot | 03 → 04 per board | change per board |
|---|---:|---:|---:|---:|---:|---:|
| consumed | 36.9745 | 325 | 50.2195 | 51.0245 | 7.39490 → 10.20490 | +2.81000 |
| pooled | 40.9036 | 510 | 56.9764 | 57.7814 | 8.18072 → 11.55628 | +3.37556 |
| after | 42.0774 | 586 | 58.1153 | 58.9203 | 8.41548 → 11.78406 | +3.36858 |
| with_patch | 40.9036 | 510 | 56.9764 | 57.7814 | 8.18072 → 11.55628 | +3.37556 |
| purchase | 40.9036 | 510 | 56.9764 | 57.7814 | 8.18072 → 11.55628 | +3.37556 |

- minimum-03: 44 sites (7 semiconductor, 11 non-passive, 33 passive); 18/26 extended codes (24 sites).
- minimum-04: 65 sites (11 semiconductor, 15 non-passive, 50 passive); 22/32 extended codes (33 sites). 31/32 codes (64 sites) list surface mount.
- per board, consumed: stop additions $3.11400; `J2` header change -0.30400 usd. non-passives $6.61350 → $9.22370 ($10.09266 pooled).
- `U4` is conditional ($0.8050 per pooled lot). excluding both `U4` and `J2` leaves $53.1174 pooled, not a complete board.
- if `leastPatchNumber` governs fitted quantities, 9 lines fall short. pooled lots at implied minimums: 04 $185.0687 (20 boards), 03 $130.9689 (20 boards).
<!-- cost:end -->

pool each code across blocks, not revisions. `q` = five times fitted packages, `m` = `leastNumber`, `l` = `lossNumber` once per code. consumed = `q`; pooled = `max(m,q+l)`; after = `max(m,q)+l`. `with_patch` and `purchase` floor pooled at `leastPatchNumber` and `minPurchaseNum` respectively. these are alternatives, not factory rules. tiers are inclusive (`-1` open-ended). csv amounts and deltas are per lot except `unit_USD`.

[review thresholds](../../../bom/stage-2a/acceptance-01/README.md): the count reaches the 65-site review boundary. the extra stop parts put non-passives above the $8 review line even without `U4`. electronics exceed the $8 target but stay below $12 in the five-board cases. buying spares cannot fix a minimum on physical placements. at 20 boards the historical `U4` supply is exhausted. the separate preorder field `preMinPurchaseNum` would require 58 units, not covered.

## holds

[archived records](../../../bom/stage-2a/minimum-04/evidence/catalog.jsonl): 25 carried plus [seven additions](../../../bom/stage-2a/minimum-04/evidence/cutoff.jsonl), 2026-12-18 15:31:22 to 2026-12-19 01:36:01 pt. each row retains search, detail and page times, both stock readings and the lower reading less maximum five-board demand. tightest stock / need: `U4` 20/5, `U10` 34/9, `U8` 122/9. nothing reserved. refresh and confirm service and billing together.

- [`U4`](../../../bom/stage-2a/screen-01/puff/notes.md): both services list wave, detail `manualWeld/THT`. bottom pads need reflow. resolve reel, `TM` open vs ground, ring and unplated bore, pickup, stencil and profile. no hand-fit assumption.
- [`J2`](../../../bom/stage-2a/minimum-04/evidence/JST-AUH.pdf) pp. 1–4: reconcile “Right Angle” and “1A” with top entry and side-exit wires. `(LF)(SN)` is label text. outer contacts allow 5 A with 22 AWG; center signal 1 A. verify polarity, [custom mate and crimps](../../../bom/stage-2a/minimum-04/harness.csv), not the former molex pack.
- [drawing index](../../../bom/stage-2a/minimum-04/evidence/sources.csv) and [prior patterns](../../../layout/stage-2a/baseline-01/README.md#pattern-references) are not board verification. see `footprint_hold`, especially `U7`–`U10` order/land page pairs, `RN3` family-only evidence and `J1` shield joints. check side, rotation, paste and inspection. flags do not quote fabrication, panel minimums, setup, feeder loads, assembly, inspection, programming, freight or tax. [externals](../../../bom/stage-2a/minimum-04/external.csv) stay separate.

## offline replay from project root

```sh
python3 -B study/stage-2a/assessment/check.py
python3 -B study/stage-2a/assessment/test_check.py
```

standard library only. the checker reprices from archived tiers and reconciles every row with [03 pricing](../../../bom/stage-2a/minimum-03/pricing.csv) and [04 pricing](../../../bom/stage-2a/minimum-04/pricing.csv). exit 0 verifies the comparison, not a release. default replay is read-only. use `check.py --write` (alias `--regen`) to regenerate `orders.csv` and the marked cost block here. `--csv` prints the final order sheet. `--old` and `--new` override the input directories.
