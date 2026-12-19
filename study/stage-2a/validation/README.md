# prototype preparation · no release

**do not fabricate, populate, connect or power this revision.** this is a test design and a decision record, not a live procedure. the automated checks read files and simulate behavior only. the [fixture matrix](fixture.csv) names the comparisons still needed. [blank log](blank-log.csv) contains no measurement rows.

## what can be checked now

- compare the [native drawing](../../../layout/stage-2a/route-03/Minimum.pdf), [labeled review board](../../../layout/stage-2a/route-03/map.png), [parts](../../../bom/stage-2a/minimum-04/parts.csv), [terminal groups](../../../bom/stage-2a/minimum-04/terminals.csv) and [assembly evidence](../assessment/README.md). only the board-side connector has changed to JST. no matching finished pack is verified.
- the [four-layer verifier](../../../layout/stage-2a/route-03/verify.py) exports process-independent copper views and IPC connectivity privately into a temporary directory. it plots, refills, replots and compares the drilled copper. that is not a delivered manufacturing set. the local footprints omit paste apertures and exclude machine placement. no Gerber, stencil, drill, pick-and-place or order package is approved. regenerating those from the review board does not remove the hold.
- the [mechanical study](../mechanics/route.md) specifies separated tray, socket and board regions. `P+.1/P-.1` in the matrix mean `P1.1/P2.1`. a load belongs to an external isolated fixture only. `TP01` is signal return. `TP02` is a high-impedance 3.3 V observation point, never a power feed. `TP03/04/05` reserve debug data, clock and reset; `TP06/07` reserve private TX and RX. no debug or game adapter may source an unpowered pin.

## disconnected failure witnesses

`python3 -B outcomes.py` compares the reproducible [model observations](observations.json) to the held [outcome matrix](../../../bom/stage-2a/requirements-01/matrix.csv). `--require-release` exits 2 on this held revision. this is an explicit engineering disposition, not an automated certification rule. an unexpected result or missing artifact is an error, not permission.

- **USB:** no simultaneous heat and charge commands in the normal trace. with enable frozen high, each live indication separately drops the modeled tip to zero. a silent plug instead leaves 2.0734 V. pin detection cannot prove vacancy.
- **TEMP:** the archived B3435 recovery calculation misses the cold boundary by 43.0 mV and the hot boundary by 30.1 mV. the negative margins include the resistance and bias corners but not beta spread or physical lag. [prior arithmetic](../../../bom/stage-2a/prepcb-03/reconcile.py) and [pack source](../../../bom/stage-2a/interfaces-01/README.md).
- **LEVEL:** a healthy low request into the inert model gives 3.071 W. forcing only selector output A low gives 4.386 W. the controller has no independent accepted-vs-actual monitor.
- **FAULT:** after deliberate simulated unlock at rest, a false rising `GATE` held high starts the output with zero physical-pressure stimulus. a distinct enable drop and return reasserts 2.0734 V inside the existing window. true expiry, in contrast, stays off. a pass means the defects were reproduced.
- **CHARGE:** about 441 mA flows into the simulated cell with charge disabled and the enable input shorted low. the healthy control has a small net discharge. interruption is not independent.

the stress cases are separate unless specifically identified as combined controls. they are behavioral endpoints, not data from a product. `fixture.csv` lists what still needs physical evidence. no trial number is a user operating recommendation.

## before any physical work

1. correct the release blockers in [the review](review.md). repeat independent review on the exact revised export. qualify the assembly service, sensor variant and installation process, keyed harness and actual pack limits. obtain approved numerical thresholds for temperature, fault energy, allowable output, shutdown latency and leakage. **missing thresholds fail closed**. the simulated values are not limits.
2. define and review the instrumentation revision. use distinct source and load disconnects independent of the controller, separately limited and isolated source emulators, an inert load, protected nonloading sense points and synchronized recording. keep a real cell, cartridge, heater and peer absent. several matrix entries reference IC pins, **not** accessible test points. this board has no proven probing solution for those signals. add safe breakout access before considering a powered test.
3. verify reference, burden, bandwidth, triggering, current sign and instrument fault behavior on the isolated fixture independently of the device. require a source/sink simulator for cell-current evidence. measure the charge branch and output separately: net pack current can hide simultaneous flows. distinguish a logic transition from measured zero current. integrate actual load voltage times current through residual decay. missing time intervals, clipping, lost probes, reference errors or unknown uncertainty invalidate a record.
4. request separate approval for any dry physical inspection or powered simulator campaign. a future qualified plan starts with unpowered inspection and isolation, then limited cold-start and recovery with load disconnected, then the separately reviewed inert-load matrix. no destructive short, thermal stress, connection to a cell or use of a cartridge is authorized here. stop at the first uncontrolled state, overlap, excursion, unexplained reading or missing stop. isolate the fixture; do not retry on a timed reset.

## disposition

the visual fit, lock simulation, cost comparison and copper agreement are design evidence only. no application code on the controller, actual power measurement, assembled article, physical inspection, machine quote or approval exists in this package. manufacturing preparation stops at this decision. a subsequent release needs its own reviewed files and sign-off. passing one demonstration never promotes a held design.