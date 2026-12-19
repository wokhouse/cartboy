# rearm-04 · a held request can start the load after a fault

**hold. do not order, build or power this circuit.** leave the battery and heater disconnected. the [03c board](../../../layout/stage-2a/route-03/README.md) does not implement this schematic.

[editable project](Minimum.kicad_pro) · [drawing](Minimum.pdf) · [pin map](terminals.csv) · [review](review.md) · [parts](parts.csv) · [workbook](non-passive-bom.xlsx) · [project status](../../../MILESTONE.md)

## what the simulation shows

- with `U8.8` stuck low during a draw, each live port signal and pressure release now interrupt the simulated load. the regulator still runs. pressure release no longer adds a timer trigger. see [the comparison](review.md#where-the-old-stop-failed).
- the [load trials](load.csv) show two other failures. recovery of `U11.1` can create a false request edge. a 3 ms pressure gap can restart the load when one whole `U8` package holds its active outputs. the same model denies restart after a 7 ms gap. neither time is an approved limit.
- the [host](host.csv) starts locked. it accepts all three presets after unlock and refuses preheat. only the simulated fixture observes load voltage. the host never grants charging.
- the [charge trials](charge.csv) test the feed and charger enable separately. a new clock can restore charge after a thermal trip. an open sensor can appear valid during startup. the [five release decisions](outcomes.json) remain open.

## why the parts list cannot freeze

[89 proposed placements](parts.csv) include 67 passives and 22 non-passives. 18 are semiconductor packages excluding the indicator. nine bare contacts are separate. the [03 inventory](../rearm-03/parts.csv) has 87 placements. `U16` gives pressure and port detection direct control of timer reset. `C29` bypasses its supply. `RN1` supplies separate bias for the controller request and regulator enable.

[prices](pricing.csv) use 36 archived codes at five boards. 26 extended codes cover 41 placements. the consumption model gives $12.17130 per board, including $11.1068 for non-passives. minimums and losses give $13.79042 per board, up $0.22414 from 03. adding losses after minimums gives $13.99880 instead. eight codes have a placement minimum above consumption. these are not quotes. costs exclude the board, setup, assembly, inspection, taxes, shipping and [external items](../../../bom/stage-2a/minimum-04/external.csv).

against the [eight criteria](../../../bom/stage-2a/acceptance-01/README.md):

1. the [12 open functions](coverage.csv) identify gaps. a fixture cannot replace protection.
2. [nine comparison sites](sites.csv) map functions. all count and cost thresholds need review. the [stop block](budget.csv) alone uses 33 placements. `U9`, `U5` and `U1` cost the most per part.
3. [the pin check](check.py) matches the schematic and codes. `U13` and `U14` still lack footprints. the legacy land library provides no assembly approval.
4. power, startup, controller reset options and [harness polarity](../../../bom/stage-2a/minimum-04/harness.csv) need independent evidence.
5. the [fault tests](vectors.csv) do not prove physical interruption, maximum duration or safe charge.
6. the [13 observation cases](fixture.csv) identify pins, not instrument access. the [measurement log](blank-log.csv) is empty.
7. the sensor test pin, pressure transfer, reflow process and availability remain open. the archived catalog requires standard assembly for `U14`.
8. only the proposed electronics have a price. remaining protection and physical interfaces prevent a total product cost.

## replay from the repository root

```sh
bash schematic/stage-2a/rearm-04/verify.sh
```

use `kicad-cli` 10, python, libngspice and offline `uv` caches for `openpyxl` and `xlsxwriter`. the wrapper checks the source hashes and runs the electrical checks on a disposable copy. the second pass enables skipped classes. the workbook check rejects swapped cost headings and block labels. success means the evidence matches, including the expected failures.

`python3 -B schematic/stage-2a/rearm-04/integration.py --require-release` must print the hold decision and exit 2. [the original probes](contract.md) describe the narrower test that this circuit passes. see [the remaining design decision](review.md#why-a-longer-delay-or-a-wire-change-is-insufficient) before any further work.
