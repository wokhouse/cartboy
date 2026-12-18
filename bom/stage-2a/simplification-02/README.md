# 2a · one standalone validation board · desk study only

## function sketch — before the register comparison

from [product decisions a–i](../../commercial-510-01/product-decisions.md), [architecture 02 §§boundaries, release gates](../../architecture-02/README.md) and [selection](../selection.csv). count a job once, even when several consumers need its result. a job is not a package.

| job | shortest path worth evaluating | what must still work |
|---|---|---|
| accept power | charge-only type c receptacle → protected sink with two independent configuration terminations → current-limited charger/power path | legal source draw including startup, reverse and transient protection, dead pack, both orientations; no data or elevated current required |
| prove vacancy | positive mechanical proof of empty port → default-deny physical load veto and lock input | before contact through complete withdrawal, even dead cable; no dependence on charge status |
| store and distribute | keyed protected pouch + temperature lead → lead protection → separate load and charger branches; system rail → regulated logic + supervision | cold start, brownout, no backfeed, real charge interruption even with charger enable stuck |
| bound temperature | pouch window for charge and discharge; local port and charger windows; output hot stop → applicable physical vetoes | independent of normal software; preserve distinct observations, sensor loss and restart handling; do not assume thermal coupling |
| accept intent | dry pressure path → digital puff switch; temporary button + RGB → one CH32X035G8R6 with local support and bare WCH-LinkE recovery pads | locked on boot/attach, explicit idle unlock, release, idle-only setting, deliberate fixed cancellable preheat, no handoff or repeat; no separate logic board, game processor or fitted peer |
| regulate and observe | protected branch → external interrupt → feedback buck + selector → socket; compare actual output with intended level and permission | low/medium/high or refusal, off-state and wrong-level detection, cell and absolute limits, diagnostics; pressure is not power feedback |
| contain faults | normal off plus independent physical disconnect, deadline for either mode, short/current trip and retained veto | no first retry, stale grant or reset restart; fault clearance locally to locked; charge stop separate from load stop |
| validate | bare service and observation lands; external fixture, socket, seals, harness, pack | no credit for moving electronics off board; no live cell or heater, no build approval |

first choices to investigate: share packaging, not evidence. separate the sink's electrical duties from mechanical vacancy. try local isolated pull pairs before replacing any temperature window. price in physical stops and their bias, supply and memory before calling any reduction real.

## recommendation after comparison

**keep one full board. investigate moving contact conditioning into two separate hardware veto receivers first. keep discrete thermal pulls for now.** no equivalent placement reduction is verified. the best next comparison buys up to **4** positions if those receivers already have to exist. if added only to replace the conditioners, they buy **0**. neither case deletes a detector. [inventory.csv](inventory.csv) is an accounting model, not a fitted parts list.

### what is actually counted

| standalone job | candidate | held, numeric | unknown source rows | important boundary |
|---|---:|---:|---|---|
| charge port and vacancy | 6 | 8 | U1 | separate from charger input switch |
| pack, charging and both stops | 6 | 9 | U2 | keyed header and board fuse included |
| control, service and test UI | 9 | 2 | — | 5 local controller + 2 button + 4 RGB |
| logic rail and supervision | 8 | 1 | — | 6 converter + 3 supervisor |
| actual puff input | 1 | 2 | U3 | switch, bypass, provisional idle bias |
| thermal | 15 | 6 | — | second sensor **interface missing** despite numeric rows |
| regulation and observation | 11 | 8 | U4, U5 | 16 converter/selector/feedback + 3 telemetry |
| interruption | 3 | 5 | U6, U7, U8 | 3 timer + 5 breaker; not a complete stop |
| **source positions in scope** | **59** | **41** | **8** | **100, not a minimum or a build count** |

[screen](../screen-01/register.csv) → [first pass](../simplification-01/decisions.csv): 101 roles, 65 candidate + 42 held. the only exclusion is the future peer: `TXU0202DCUR`, both bypasses, four idle pulls (6 candidate + 1 held) and four peer lands. that is a scope change, **not seven equivalent savings**. reserve PB10/PB11; no peer, even a test adapter, without isolation, ramp, stale-command and link-loss checks. the old 14 core + 6 fixture-displaced supply + 80 later positions coexist on this board. no direct logic feed, extra feed lands or separate logic prototype. leave diagnostics onboard.

`Snnn.u` = [register](../screen-01/register.csv) physical line and individual unit, not a PCB designator. `prior` is provenance, not the new population. `U1`–`U8` below are ledger gaps, not chips. `depends` lists required bundles, not evidence they work. original reason text describes the control; substitutions apply only to the named `swap` group. keep held positions in every matched count. identical codes do not merge packages.

### charge port: 6 electrical + 8 occupancy, not 14 mandated devices

[usb parts](../screen-01/usb/parts.csv) · [source assumptions](../screen-01/usb/notes.md) · [charger evidence §§4–6](../../component-screen-01/power/findings.md)

* electrical: one `TYPE-C-31-M-12`, two separate dead-battery 5.1 kΩ terminations, three `TPD1E10B06DPYR` clamps (bus and each configuration pin). `rd`: a single **isolated** two-element 1% package could make this five. no exact part demonstrated; check pinout, common damage, leakage, ratings and both orientations. never tie CC1 to CC2. a dual CC clamp could also package two channels, but there is no matched leakage, surge or fault-isolation evidence here; no credit. not even the bus clamp solves sustained faults. the archived `TPD6S300RUKR` path adds a chip and two bypasses, still needs normal terminations and bus protection ([R2-007–011](../../../archive/stage-1/bom/stage-1-r2/core-bom.csv)); not a free replacement for two CC clamps.
* for this validation source only: known current-limited 5 V C-to-C, default-power sink after attach, no legacy, data or power negotiation. at the documented 5 V corner, 500 − 498 = **2 mA** outside the charger, not guaranteed over the range. the 441 mA nominal charge setting is not source permission. verify total current, attach, ≤10 µF direct input and downstream surge. count `IN` capacitance and limit programming once under pack. an 18–19 V charger trip cannot protect a 5.5 V shunt. resolve upstream clearing if a clamp fails short; opening a switch downstream cannot clear it.
* occupancy: two normally closed `ESE18R62D` contacts + two separate biases + two `SN74LVC2G14DCKR` packages + two local capacitors. two external captive levers. **physical vacancy is required; this particular mechanism is not.** a dead plug and an empty port can have identical bus, CC and charger readings. one welded contact can also report empty in both histories. one shared actuator, a second pole on it or two inverters in one package does not preserve the fault challenge. keep two independently actuated proofs until equivalent geometry and failure evidence exists.

**`direct` alternative:** change each contact from grounding a pulled-up input to sourcing the supervised rail into its own receiver-side pulldown (`RA`, `RB`). open lead → low, not free. keep two contacts and both levers. use separate Schmitt-input AND packages `VA` and `VB` with `CA` and `CB` as part of the veto logic in *both* versions. precedent only: [audit](../../component-screen-01/audit/positions.csv) `U20/U23` pins 1,2→3, `C34/C37`, `R44`. do **not** copy their shared `CABLE_FREE` node. qualify each local contact with valid reset, require both buffered clearances at each final permission path and provide isolated policy readback with changed polarity. no MCU pin may source either proof. reserve actual gates, loads, readback isolation, extra bias and bypass in U6; no spare gate assumed. any extra packages specific to this change subtract from four.

| demand | required result, both modes |
|---|---|
| empty, valid rails and both contacts closed | eligible only; never a start command |
| intrusion, unpowered, one contact welded or one lever jammed | other channel must drop before occupancy, withdraw both commands and latch lock; repeat with channels reversed |
| open wire, bounce, partial withdrawal, reset or loss of bias supply | no delayed assertion of veto; qualify only restoration. require sustained empty through last withdrawal, fresh idle unlock and release, no held restart |
| both levers bypassed by one plug trajectory, common high injection or coupled package fault | unsafe if both still report free. reject pending geometry, fault and receiver evidence; powered detection cannot rescue the dead case |

validate travel in both orientations, hot-plug sequencing, contact wetting, exposed rail short, thresholds, detached receiver, leakage, return loss and stop latency including residual energy. two closed 10 kΩ paths still cost nominal **660 µA** at 3.3 V. `direct` leaves 10 USB positions, or **9** with `rd`, plus U1. including the four vote positions the matched comparison is **18 → 14 → 13**. do not hide these four in an unknown or count them again downstream.

### thermal: four places to observe, not interchangeable votes

[thermal notes](../screen-01/thermal/notes.md) · [archived analysis, lines 27–64 and sources 1–3, 15, 18–20](../../component-screen-01/thermal/findings.md)

* `TMP390A2DRLR` at port and charger: each needs the IC, local bypass, hot and cold settings and two distinct alarm pulls. `TMP302ADRLR` at output: device, bypass and its own pull. **6 + 6 + 3 = 15**. `S067.1–5` mean port hot/cold, charger hot/cold, output hot respectively. keep all five signals. nominal 5/40 °C windows (10 °C is cold reset) and 50 °C output trip are comparisons, not limits. no transient gradient or lag bound allows one site to certify another. die shutdown is not a port sensor. keep port and charger vetoes on both charge stops, port and output on load, pack on both; deny while any applicable site is invalid. qualify cross-zone heating before narrowing coverage.
* `pairs`: replace only the first four pulls with two local `2D02WGF1002TCE` packages, isolated 10 kΩ elements 1–4 and 2–3. **13 board** positions; no joined alarms or shared cross-site package. archived zero-stock warning and common damage that could mask both indications block adoption. an open output behind a pull can already look healthy. require startup blanking, open/short and false-healthy diagnosis, fault retention through hysteresis and rail cycling. `TMP303BDRLR` has a different window (0/55 °C), polarity and startup; an inverter does not repair the thresholds. a reporting bus or software thermistors lose autonomous action.
* **6 pouch** positions: `TLV7032DDFR`, bypass, independent sensor bias and three ladder elements. this buys two comparisons, **not** two independent sensing paths. the integral thermistor goes to `BQ25185DLHR` pin 6 only. on the example curve, 45 °C gives at least 173.30 mV, **48.30 mV above** even 125 mV hot entry; at 0 °C the low corner misses 1057.5 mV cold entry by **125.62 mV**. discharge bypasses the charger. no resistor tweak, dummy sensor or sharing this node earns removal. even two physical interrupts fail if a detached sensor supplies both with plausible room temperature.
* keep independent coupling or demonstrable bond-loss shutdown. provision a separate two-wire mate, not an imaginary fourth pin on the keyed three-wire pack. `JT` + `RTH/RTL` add three board positions for that header and two default-deny clearance pulls; `XT` is external. verify both temperature directions, thresholds, offset, sensor self-heating, connector loss, latch behavior, startup and alternate feeds. the comparator also has an archived stock hold. extra filters, fanout bias and fault detection remain open in U2/U6. **21 → 19** with `pairs`, or **24 → 22** with this interface. `ladder` alone could replace three reference resistors by one three-element network. **17 before support / 20 with it** when combined with `pairs` is arithmetic only: no qualified ratios or safe package-failure response. do not target it.

### outstanding hardware, assigned once

| id / line | remaining responsibility after any listed additions | depends on |
|---|---|---|
| U1 / 5 | input isolation, sustained overvoltage, failed-shunt clearing, reverse blocking and controlled surge including support | source, port, switched charger input; not the cable veto |
| U2 / 28 | distinct charge permissions, source grant, thermal integrity, reset, switch support and retained fault routing | valid supply, both board windows and pouch, U1, U7 |
| U3 / 59 | extra puff input conditioning, level translation or isolation if required | actual polarity, drive, edges and power sequencing with the counted idle bias |
| U4 / 89 | prevent unpowered analog input injection on both measurement paths | live battery or socket with logic absent, acquisition and filter lag |
| U5 / 90 | independent actual socket comparison against retained accepted code, permit, startup and off-state bounds; reference and threshold support | selector faults, absolute guards, return sensing and U7 |
| U6 / 99 | remaining physical voting, bias, readback, both enable paths and timer trigger including inversion; excludes counted `VA/VB/CA/CB` | actual breaker command, both vacancy proofs, reset, sensor validity, thermal, U5, IX, U7 |
| U7 / 100 | capture before feedback clears deadline, persistent severe-trip memory, supply and local-only clearance; inhibit first retry | timer, IX, both stops, power cycles and charge restart |
| U8 / 101 | exact `PGTH` and `OVLO` terminations or qualified straps; no assumed free status | breaker suffix, pin tables and input range |
| IX / additional gap | actual short and overcurrent sensing from first conduction, including downstream of buck; sensor, bias, reference, bypass and any necessary discharge or extra interruption hardware | energy path, U6/U7; no current proof from power-good |

these are **unknown quantities**, not one part each. IX exposes a missing owner rather than silently assuming that the trigger or memory detects current. no double count if later integrated. add any needed independent sensor-fault coverage to U2/U6. optional strap-only or direct-input outcomes still need evidence.

for a like-for-like support budget, add **4** veto receiver positions and **3** pouch interface positions above, plus **7** for separate absolute limits: `TPS3701DDCR`, local bypass, two divider pairs and one dedicated pull on its combined fault output (not the output-temperature pull). [thermal analysis lines 16–21, 35](../../component-screen-01/thermal/findings.md) and [audit U15](../../component-screen-01/audit/positions.csv). verify startup, shared output failure, validity, divider errors and loaded margins. these are explicit held allowances, not mandated packages. a qualified U5 implementing both absolute limits could supersede this entire allowance; do not automatically add it there too.

| case | source positions replaced | new packages | source-comparable | with same 14 support |
|---|---:|---:|---:|---:|
| control | 0 | 0 | 100 | 114 |
| direct alone | 6 | 2 | 96 | 110 |
| direct + isolated CC pair + local alarm pairs | 12 | 5 | 93 | 107 |
| also integrate ladder, sensitivity only | 15 | 6 | 91 | 105 |

all cases still owe U1–U8 and IX. the 107 in the third row is **not** the screen's 107. changed receiver, mechanical or filtering costs can erase any apparent gain. no verified complete total, and no credit for dropping diagnostic pulls or putting them on a fixture.

### validation access and holds

* **39 bare lands proposed:** 12 retained (5 service, 3 supply, 4 protection) + 27 additional (5 USB, 8 thermal, 3 charge, 1 puff, 10 regulation/absolute). `SYS` and switched buck input already have access. raw contact and post-gate proof are distinct. verify placement, probe returns, loading, reset, isolation, physical current measurement and any additional test access later. **14 external units/sets** = 13 source including two levers, pouch/housing/three terminals/lead protection, programmer, socket and dry manifold, both thermal contacts + one new mating harness set. includes required but unavailable items and nested pack features, not a purchase count. fixture equipment, test leads, instrumentation and any extra mechanics unquantified.
* [control](../screen-01/control/notes.md) and [rail](../screen-01/logic/notes.md): service order ground, target monitor, `PC18/28 SWDIO`, `PC19/1 SWCLK`, `PC3/8 RESET_N`. target self-powered; leave both WCH-LinkE supply outputs disconnected. high-impedance monitoring, isolated drives and separate open-drain reset. require `RST_MODE=00` readback, boot bias, corrupt-image recovery, simultaneous pin fit and default off during programming. retain `TPS63031DSKR` rail and supervisor. forced switching screens at 73 mV reset headroom vs 7 mV in power save, not measured margin. prove cold start, standby and partial power.
* [puff](../screen-01/puff/notes.md) and [catalog](../screen-01/catalog/notes.md): `YLLCGQ-01-2718-DA1` still conflicts with factory wave/manual classification vs reflow. resolve reel, pin 1, placement, release/retry, blocked paths, condensation, shell return and dry pressure transfer on FCC01. no simulated request substitution. keep button release and RGB limits. no factory exception or live availability assumed.
* [charge](../screen-01/pack/notes.md): A drops the sink so `CE_N` rises with valid bias; B opens the reverse-blocking input even with `CE_N` grounded. with B welded prove A stops actual cell current including detection pulses. check dead-pack bootstrap when B defaults open, alternate feeds, stored charge and timer resets. neither stops the independent battery load branch. coordinate pack protection, source-side lead clearing, harness and board `F1` against finished pack limits.
* [output](../screen-01/regulator/notes.md) and [protection](../screen-01/protection/notes.md): `00` low, `01/10` medium, `11` high; none means off. prove loop stability, loaded headroom and refusal, not just power-good. buck disable plus independent series interruption must survive a stuck command or failed path. `TPS3420DDRYR` needs continuous low from actual enable for either mode; the proposed shared 6–9 s window is unqualified. latch before trigger release. [breaker evidence lines 19–27](../../component-screen-01/switch/findings.md): `TPS259474LRPWR` can reclose after 30 µs; an output short can cycle the buck without an input trip. require maintained stop before earliest reclosure or replace the breaker. prove residual energy decay, no held or next-edge restart without fresh permission, severe faults retained through rail loss, local service to locked only.

run `./check.py` from this directory. it checks pinned local inputs, source units, bundles, disjoint substitutions, additions, non-board counts and negative controls. not an electrical test. no new sourcing, CAD, contact or physical tests. follow [architecture release gates](../../architecture-02/README.md) before any further validation; no approval to build, order, connect a cell or heater, or energize.

