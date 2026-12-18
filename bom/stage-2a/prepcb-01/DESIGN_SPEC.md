# 2a · pre-CAD decision record 01

**Disposition: hold the complete BOM and layout. Next engineering activity is electrical schematic work, not another component search.** This revision is a comparison and design input only. No energized tests, purchase, upload, schematic, placement or routing. Earlier stage 1s remains held. No additional product choice requested. Do not confuse an allocation with a selected footprint.

## Fixed at this boundary

One standalone validation board, not a reduced logic-only board. One CH32X035G8R6 for policy, no fitted game electronics or USB data. Reserve UART and bare recovery pads. Firmware defaults locked; remove power permission on reset, invalid input, cable or fault. Separate normal operation from deliberate one-shot preheat. Keep autonomous authorized draw, no automatic restart or queued command. Preserve a separate physical stop in both modes. Retain the nine [core and interface decisions](../commercial-delta-01/README.md), except this budget chooses the documented **two 10 µF** output option instead of one nominal 22 µF. No duplicate pack protection credited. No promise of safety equivalence from commercial photos. Sensor SMD assumed, process check at order prep. Choose **Standard** assembly for budgeting because U5 C2680319 is Standard only. No further chamber, enclosure, display or game decisions here.

Concept: authorized input → independent charge-feed break → charger → SYS → logic. Pack → protection → separate physical feed break → regulated stage → observed socket. Both draw and preheat observe real stop signals. Charger and load measured at different terminals. The supply must start locked without depending on a downstream grant that requires that same supply. No dead-pack bootstrap assumed. Refer to [power screens](calculations.md), [one integrated review](safety.md) and [scope crosswalk](requirements.csv). References are local, not 1s designators.

## What is resolved and what is not

| step | result | remaining evidence |
|---|---|---|
| 4 operating envelope | reference pack, source, monitor, dummy load and refusal conditions specified | no real cartridge thermal profile, hot loss or contact proof |
| 5 single review | five outcomes mapped to discriminating tests, no arbitrary trace fracture studies | no independent physical current interruption or retention proved |
| 6 gap selection | one proposed allocation per function, hold incompatible choices | seven unquantified bundles X1–X7; no dummy part numbers |
| 7 passive and sourcing | [unit inventory](bom.csv), [commercial delta](commercial-delta.csv), [sourcing](sourcing.csv), [cost](cost.csv) | F1, R26–29, R44–47, R49–50 unpriced; capacitor derating, stability, thresholds and switch response need actual circuit |
| 8 acceptance | no freeze | [gate sheet](acceptance.csv), [validation](validation.md), [pin budget](pin-budget.csv) |

**Do not route this allocation.** Use it to test a circuit, not as an instruction to populate every reserved package. First prove source and startup plus temperature inhibition with simulator definitions, then both-mode interruption including stored charge, then feedback and selector stability, then close pin mapping, de-duplicate real gates, reconcile all parts to schematic and review before footprint freeze. Mechanical interlock and pressure interface require physical evidence. Only reopen decisions that fail these checks.

## Accounting

126 provisional positions, not a build count. Of these 33 non-passive including the unresolved fuse (26 semiconductors counting two clamp diodes, excluding RGB); rest passive. Seven additional X rows are unknown quantities, never zero. 115 priced positions, 44 distinct codes, 32 Extended. Over preferred count by 76 and non-passive target by 18; all review triggers crossed. Main cause is the monitor, observation and independent interruption allowances. No claim they form a minimum design. Do not silently delete functions to fit the budget. [Non-passive register](non-passive-bom.csv).

Five-board USD consumption for priced subset: $82.9570 total, $16.5914/board ($15.4008 non-passive; $16.4304 electronics excluding held sensor). Original targets $8/$5. No minimum-charge guarantee: if q=5×placements, m=max(leastNumber,leastPatchNumber), l=lossNumber, two alternatives max(m,q+l) and max(m,q)+l give $17.48884 and $17.60764 per board. Separate purchase scenario also imposes minPurchaseNum and fails timer availability: 5 in stock vs 17 minimum purchase. No loss reserve for five from stock. Do not use purchase model as quote. Prices from archived Dec 17–18 PT and new exact gap checks; no reservation. Missing hardware, external assemblies, special handling, stencil, PCB, loading, assembly, shipping and tax not included. No extrapolation to complete price.

Run `python3 -B check.py` here; from project root `sha256sum -c bom/stage-2a/prepcb-01/sources.sha256`. For workbook exports use `uv run --offline --no-project --with openpyxl python workbook.py`. Counts and model checks are not physical validation.
