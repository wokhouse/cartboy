# 2a | decision order

One owner maintains one inventory. [Goals](README.md) are review thresholds. Do not import the old subtotal. Use [site evidence](../kutou04-reference/reference.csv) for comparison, not identification. [Selection register](../selection.csv) is a starting list, not approvals.

1. Map commercial sites below and keep an explicit list of functions missing from the photos. No new controller study.
2. In parallel: (a) settle sensor mounting, default behavior and socket/pressure path; (b) bound the pack, lead, thermistor and load interfaces using the representative cartridge and a supported pack family; (c) verify debug/reset, startup and button/indicator pin budget. Each returns one selection or one blocker with the evidence needed. No final cell dimensions.
3. Use (b) to evaluate BQ25185DLHR, TPS63031DSKR and TPS62827ADMQR as a system. Check input headroom, off states, cold start and unavailable-level behavior. Establish limits before committing to parts whose selection depends on them. Record all mandatory support parts as each part is accepted.
4. One integration review maps [five outcomes](../requirements-01/matrix.csv) to actual hardware and policy, including downstream current sensing, thermal coverage, charge and output stops. Resolve shared dependencies once. Do not award credit twice for one failed signal. Show authorized operation and refusal, stop, held request and recovery for draw and preheat. Reuse 1s counterexamples as tests, not circuitry.
5. Reconcile the [12 open roles](../greenfield-01/bom.csv), query JLC once per distinct part and generate five-board costs. Review the complete circuit against the acceptance checklist before freeze. Bench evidence and release remain separate.

## Commercial site dispositions for selection, not a schematic

| site | 2a decision |
|---|---|
| USB1 | retain power-only role; TYPE-C-31-M-12 candidate subject to plug occupancy and assembly fit |
| LED1 | combine status in RGB if startup and charge indication work without hidden dependencies |
| SW1 | substitute TS-1187A-B-A-B for temporary controls |
| LED2 | substitute 19-337/R6GHBHC-A01/2T for indication |
| U1 | evaluate BQ25185DLHR rather than assume a basic charger meets the pack interface |
| Q1 | replace presumed switching function with regulated output and independent interruption; no part equivalence inferred |
| U4 | CH32X035G8R6 selected; reserve UART, WCH-LinkE pads |
| U10 | allocate cell protection to a documented protected pack, confirm actual coverage |
| Q4 | evaluate with U10 as one pack function; do not credit as an independent board stop |

Added input: YLLCGQ-01-2718-DA1 remains held. Added supply: TPS63031DSKR candidate. Explicitly open all support and safety interfaces until evidenced.

## Stop rule

For each new concern record: initiating event → observable consequence → affected requirement → evidence or discriminating test → decision it changes. Include normal use, foreseeable misuse and credible single faults, including a common cause affecting two channels. Unknown high-consequence cases stay held; stop searching when only measurement or supplier confirmation can resolve them. Archive arbitrary independent fault combinations, unrelated future product features and duplicate paths to an already covered outcome unless evidence changes the boundary. Reopen only for new evidence, changed interfaces or a failed check. Never turn a hypothetical into a component by default.
