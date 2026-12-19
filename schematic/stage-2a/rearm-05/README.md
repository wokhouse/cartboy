# rearm-05b · raw request and timer review

**hold.** a false rest can restart the load after expiry. no layout transfer, purchase, assembly or power. keep the battery and heater disconnected. [route 03c](../../../layout/stage-2a/route-03/README.md) is not a board for this schematic.

[decision and fault traces](review.md) · [drawing](Minimum.pdf) · [editable project](Minimum.kicad_pro) · [terminals](terminals.csv) · [parts](parts.csv) · [workbook](non-passive-bom.xlsx) · [plan](../../../MILESTONE.md)

## what the new circuit buys

`U3.17` supplies both grant clocks. the old inverter cannot generate a clock on repair. a 3 ms pressure interruption with the first latch package frozen now leaves 8 µV on the simulated inert load, down from 2.0734 V. a legitimate fresh draw still works. the circuit uses two fewer placements and no new part codes. the earlier `05` trial at `e985d38` is superseded by `05b` in this directory.

**the timeout still fails.** a false high at `U11.1` drops the trigger mask. the model records an extra start before any repair. [the expiry case](load.csv) gives 2.0734 V again before the voltage detector reacts. a late first start and return inside the same window are separate failures. see [why the timer needs a different limit](review.md#three-failures-that-a-single-onoff-reading-misses).

## design review against the eight criteria

1. **scope.** [12 functions](coverage.csv) remain on hold. one `CH32X035G8R6` handles normal policy. the [host](host.csv) tests all three presets. no charging permission, game controller or pressure-free preheat on this profile.
2. **simplicity.** [nine comparison sites](sites.csv) account for the commercial reference. the [budget](budget.csv) includes 31 stop positions. `U15` serves two functions but counts once in charge. removing `R31/C28` reduces the [04](../rearm-04/README.md) count from 89 to 87. 18 semiconductor packages, 22 non-passives and 87 total positions exceed the nested review thresholds of 15, 20 and 65. do not add the subtotals.
3. **completeness.** 65 passives and 22 non-passives, plus nine bare contacts. [the checker](check.py) reconciles 29 changed net labels and four deleted terminals against 04. 391 terminals form 91 groups including intentional opens. electrical rules report zero violations, including with skipped checks enabled. `U13/U14` lands remain withheld.
4. **operating limits.** the [timing comparison](timing.json) rejects an unqualified faster filter. the [preflight screen](preflight.json) rules out changing only `R27` if sustained dual bias must be tolerated. no maximum interruption time or qualified pack or cartridge limit.
5. **protection.** [all five decisions](outcomes.json) remain open. the [guard](guard.csv) refuses a retry from a simulated caller. [the hardware model](charge.csv) still accepts another grant. controller state cannot take credit for interrupting current.
6. **access.** [13 observation cases](fixture.csv) map to actual terminals, not established probe clearance. [no measurements](blank-log.csv). `U4.1`, pressure transfer, recovery pins and [pack polarity](../../../bom/stage-2a/minimum-04/harness.csv) need independent evidence.
7. **sourcing.** [36 archived codes](pricing.csv), not live quotes. `U14` needs standard assembly in that record. no confirmed sensor process, harness or reserved stock.
8. **accounting.** [non-passives](non-passive-bom.csv) cost $11.1068 per board at five boards. `U9`, `U5` and `U1` lead the cost. consumed electronics cost $12.14570. pooling minimums and loss gives $13.76482, down $0.02560. adding loss after minimums gives $13.97320. no board, setup, assembly, inspection, tax, shipping or [external hardware](../../../bom/stage-2a/minimum-04/external.csv) in those figures.

## reproduce the decision

from the repository root:

```sh
bash schematic/stage-2a/rearm-05/verify.sh
python3 -B schematic/stage-2a/rearm-05/integration.py --require-release
```

the first command must return 0. the second must return 2 with the exact hold message. use `kicad-cli` 10, python without optimization, libngspice and offline `uv` caches for `xlsxwriter` and `openpyxl`. the wrapper checks hashes before and after testing. it also checks that the cost workbook rejects a deliberate label swap. the 69 tests include expected failures of the design. the [original contract](contract.md) uses the 04 running vector. use `0101` for the 05b package fault because the first latch now uses its inverted output.
