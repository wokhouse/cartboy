# 2a · phase 8 | mechanical and airflow contract

**hold before mating or power.** [route 03c access results](route.md)

- the reference pouch has the wrong plug and no verified signal-wire match for the proposed harness.[3][16]
- the socket study cites 42 N typical spring force. the [cartridge reference](../../../references/cartridge/cartridge.md) gives no force limit.[6][17]
- neither a 510 thread nor a bottom-feed pin establishes a pressure signal.[5][7]

use three separate fixture zones: a removable insulated tray, an open board support and an independent socket panel. only insulated leads and a dry sample line cross between zones. no socket hole in the board. no cover switch. no final enclosure, battery selection, live tests or approval. keep the cell and heater disconnected.

[dimensioned sheet](interfaces.svg) · [supplied evidence and hashes](captures.md) · [offline calculations](check.py)

![stock pouch versus custom bow, socket section, dry pressure path and connector gauges](interfaces.svg)

## what to reserve

all lengths are mm. **reference** means published or archived data. **trial** means a proposed gauge or an assumed tolerance, never a supplier limit. dimensions labelled trial and unsourced allowances are proposals. use finished sizes after insulation, solder, alignment, motion, temperature and wear. use the smaller void and larger obstruction. add errors in the adverse direction. a missing bound keeps the interface open.

`W, L` are the maximum finished board spans. `T` is maximum board thickness. `F, B` are maximum installed heights above the front and below the rear, including solder, tabs and board flex, before fixture hardware. get all five from the revised layout and assembly, not the earlier [placement illustrations](../../../layout/stage-2a/baseline-01/README.md).[12]

- reserve a board core `(W + 2) × (L + 2) × (T + F + 4 + max(B, 4) + 2)`. this allows 1 on each outer side, 4 above the tallest front part for a side-exit cap and at least 4 below for the vent. support only designated insulated edge or backing lands. revise the stack if either fitting exceeds its allowance.
- add the following local volumes to that core by union, not by summing heights. project from the actual feature, not a generic footprint origin. extrude beyond the outline where necessary. check both installed and service states. permit only the named mating parts inside each zone.

| local datum | installed reserve | service and rejection check |
|---|---|---|
| tray inside, after liner | 33 × 90 × 12, each ±0.25 | clear the full tray outline for straight withdrawal. no screw, hot part, hose or lead over a pouch face |
| J2 mated projection centre, front plane | 9 across × 8 along cable × 3.5 high. add the bow below | 12 × 12 × 12 normal approach for jaws and plug. release guides first |
| socket axis, panel front / rear | Ø16 × 65 above panel, Ø26 × 25 below. reserve actual flange plus its locator separately | Ø30 open grip and axial extraction above. Ø32 open tool approach below before fitting leads |
| U4 lid port / board bore | separate 5 × 5 squares centred on each opening. front to 4 above lid, rear to 4 below board | no neighbour, probe, via, legend, adhesive or support on seal lands. keep both tube exits clear |
| J1 mouth centre and mating plane | 17 × 11 approach for 30 outward. add actual shell, anchors and board protrusion | sweep both plug orientations, boots, pull grip and cord. keep port independent of air inlets |
| P+ / P−, TP01–07, SW1, D1 | protect the output joints. reserve the actual switch stroke and an unobstructed indicator view | trial Ø2 × 12 probe approach per test pad. check the complete pin fixture and button tool with leads present |

these are local reservations, not proof that the parts fit together. the layout owner must intersect the transformed volumes with actual parts, mounting features and each other. include the clamp bodies, jaw motion and free wires. record minimum signed clearances for each simultaneous state. a removed service tool need not clear an assembly installed later. never trade a blocked vent for space.

## protected pouch and external harness

use the [product brief](../../../bom/commercial-510-01/product-decisions.md) for the replaceable flat pack and the [interface screen](../../../bom/stage-2a/interfaces-01/README.md) for the family, not its former board header.[1][2]

**reference.** use the [LiPol drawing](../../../bom/stage-2a/interfaces-01/evidence/pack.pdf), sheet 1, title block `FD_6121_10`.[3]

- `LPHD7430085`: protected 1S1P, 2 Ah, approximately 50 g, 10 kΩ ±1% B3435 thermistor.[3]
- body: 30 ±0.5 wide, 86 ±1 long and 7.4 ±0.3 thick.[3]
- lead: 70 ±3 from the pack end datum to the wire side of the housing, not its tip.[3]
- item 60 says `22AWG UL1571`. item 50 says `Molex 43645-0300`. neither the symbols nor the colours prove cavity order or thermistor return.[3]

**trial tray.** screen the 30.5 × 87 × 7.7 maximum drawing box, not the numbers in the model name. for each span use `gap = (bay − 0.25 − box − extra) / 2 − 0.25`. the last term allows centre shift about a centred, unloaded box. with total extra thickness 2.0 and no other growth, the side, end and face gaps are 0.875, 1.125 and 0.775. a 0.50 minimum gap leaves 2.55 total extra thickness including all uncounted layers. this is not an allowable swelling limit.

this is a free-space test against hard surfaces, not proof of retention. check the complete wrapped envelope, protection module projection, seams, lead root, thermistor, replacement grip and worst lifetime growth. recalculate each face if growth is asymmetric. use a smooth insulated carrier with broad support, separate end guards and a lift tab on the carrier. retain the carrier to the frame, never by squeezing foil, tabs or wires. qualify motion, shock, contact load and replacement separately. keep the tray outside the socket and vent zones.

**J2 changes the pack requirement.** the [provided map and JST sheet](captures.md) call for `BM03B-AUHKS-GA-TB(LF)(SN)` and `AUHR-03V-H`.[16]

| circuit, required net | contact and insulation Ø | electrical boundary |
|---|---|---|
| 1 `pack`, protected positive | `SAUH-001G-M0.2`, 22 AWG, 0.98–1.16 | 5 A contact row only [16] |
| 2 `ts`, thermistor to protected negative | `SACH-003G-P0.2`, 28 AWG, 0.50–0.63 | 1 A signal row only [16] |
| 3 `0`, protected negative | same as 1 | same series current, not 10 A [16] |

the 28–30 AWG signal contact excludes 22 AWG.[16]

require a documented custom protected assembly. do not splice, re-crimp the stock pack or assume an adapter. check the key, cavity views, polarity and continuity on an inert equivalent. the real pack must establish the thermistor curve, return, bond integrity and protection limits. qualify the real wire, tooling, crimp pull, insulation, retention, contact heating, fault protection through the leads and pack temperature limits separately.[2][3][16]

[pack drawing](../../../bom/stage-2a/interfaces-01/evidence/pack.pdf), ambient table: charge +10 to +45 °C. do not transfer that range to the custom pack.[3]

keep the cell away from charger, inductors, port and socket heat. map their separate temperatures, gradients and post-stop rise. a pouch thermistor cannot qualify the other zones.[14]

JST pages 1–3: vertical mate, side exit. looking at the mounting surface with three terminals right and wires left, No. 1 is uppermost. the header spans 6.55 across, housing 5.85, mated depth 5.2 and height 1.85.[16]

the centred trial box leaves 1.225 per side across, 1.40 along and 1.65 above before offsets. overlay actual lands, tabs, tolerances and the projecting plug. these nominal differences do not locate the assembly.

### strain relief and reach

one reproducible **custom** trial uses coplanar, parallel wire exits facing each other, 64 ±0.5 apart. set each free wire length to 70 ±1 between exits. this is not the stock 70 ±3. do not assume the wire roots share a centreline with the tray. bend the flat group out of plane with equal paths. the nominal 3 outer-centre span plus 1.16 gives 4.16 across.[16]

reserve 8 clear width and 13 above the exit centreline. keep the lower wire surface off edges throughout. allow 0.25 path drift. check the actual breakout, exit height and floor clearance. reserve the full wire path across the tray end guard.

- keep 10 straight at each end. place releasable lined guides from 5 to 9 on these tangents. anchor them to the frame and tray, not the connector, pouch or solder. capture each insulation diameter without pinching the thin line. keep guide hardware outside the plug tool path or remove it first.
- for span `D` and free length `S`, join four equal circular arcs with curvature signs `+ − − +`. solve `sin(a)/a = (D−20)/(S−20)` for `0 < a < π/2`. then `R = (S−20)/(4a)` and rise `h = 2R(1−cos(a))`. nominal `R = 14.458`, `h = 10.150`.
- the ratio is at least `43.5/51`, so `a < 0.97` radians. `sin(a)/a` decreases and `(1−cos(a))/a` increases here. conservative bounds give `R > 12.62`, `h < 11.43`. overhead spare exceeds 0.74 after 0.58 wire radius and drift. require at least 10 bend radius **or the wire maker's larger minimum**. reject a kink, tension, shifted guide or failed service sweep.
- release both guides and support the tray before lifting the housing vertically. provide free feed during removal. do not pull the wires. the installed bow does not prove lift travel.

## cartridge, contact and retention

**reference.** [ILEVA FCC01 1.0 ml](../../../references/cartridge/reference.json): Ø10.5 × 61.9 overall, not installed height.[4]
use the [MM510 V2 Squonker ref 624](../../../archive/stage-1/bom/mm510-v2-16/README.md), not Standard. Ø16 × 0.5 top plate, external `M10 × 0.5` for the nut, not the cartridge thread.[6]

**trial.** carry insertion, removal torque and side load through flange, insulating panel, underside washer/return tab, nut, anti-rotation restraint and frame. no extra top washer. neither the board nor the wires react the load. use an independent locator. do not rely on friction to centre the socket.

| worst-case trial | calculation and decision |
|---|---|
| cartridge sweep | bound seated projection above flange by 63, Ø11 including tip, tilt 1°, axis offset 0.25, flange thickness ≤0.60. radial spare `8 − 5.5 − 0.25 − 63 sin(1°) = 1.150`. axial spare `65 − 0.60 − 63 − 5.5 sin(1°) = 1.304`. check the actual seat, inlet heights, tilt and rotational sweep |
| smooth panel hole Ø10.5 ±0.1 | for thread crest ≤10.1, flange ≥15.9 and total eccentricity ≤0.10, radial fit `(10.4−10.1)/2−0.10 = 0.050`. minimum overlap `(15.9−10.6)/2−0.10 = 2.550`. at 0.20 eccentricity fit fails by 0.050. overlap does not prove bearing strength |
| axial stack from flange underside | panel 2 ±0.1, washer/lug/insulation ≤1.2, nut ≤3, full-thread projection ≥0.5. require at least `2.1 + 1.2 + 3 + 0.5 = 6.8` reach plus any unusable thread. check lead-in, runout, full engagement, tightening limits, tab clocking and tool diameter |
| rear sweep | keep combined nut corners, moving pin, seal, insulation and tabs within Ø24 × 24 in the reserved Ø26 × 25. let only protected lines exit into dedicated corridors. check full stroke and nut-tool approach separately |

before mating, measure the free pin recess `u` and seated contact penetration `v` from the same seat, positive into the socket. the whole stroke interval `v_min−u_max … v_max−u_min` must lie inside reliable spring travel without bottoming. include seal drag and wire bias. require force above the contact minimum and below the cartridge and insulator limits throughout. **no such limits here.** use dimensional surrogates first. a failed force window rejects the pairing.

use an insulated centre lead to `P+` and a separate shell-tab return to `P−`. no clamp return. guard both joints from each other, the tap and tools. trial two-wire lane 7 × 4 for wires up to Ø1.5 on 2.5 centres.

place releasable frame anchors on straight sections 8–12 from each fixed termination. isolate a moving pin with a free loop before the first anchor. allow radius ≥10 wire diameters or the larger supplier limit in a separate loop bay. measure the longest path over stroke plus removal slack and bound the shortest-path loop. no lead length or termination fit follows without the board endpoints.

## pressure branch and dry reference

**reference.** [cartridge guidance](../../../references/cartridge/sources.json) requires the inlet and connector to work together.[5]

- the [sensor evidence](../../../bom/component-screen-01/sensor/findings.md), lines 41–45, distinguishes lid Ø0.50, bottom Ø0.20 feature and board Ø0.50 non-plated bore.[7]
- `U4` is the present designator. upper sample and lower reference are **assumptions**, not verified polarity.[16][7]
- check both faces, pin 1 `TM`, `GATE` behaviour, reel, stencil and reflow. keep vacuum pickup, wash, flux and coating off both ports.[7]

1. preserve the original outside-air path through the cartridge to the mouth fixture. identify its actual inlet and measure flow and pressure drop before and after installation. a sealed side tap at the socket must not obstruct the inlet or carry the main flow. if the bottom pin does not communicate with the pressure region, reject this takeoff.
2. sample at the tap `p_t`. use a compliant insulated seal on a verified cylindrical land, independent of pin travel. measure land diameter, runout and stroke before choosing the seal.
3. isolate a removable low-point Ø4 × 4 catch, then a gas-transmitting liquid barrier. reserve Ø12 × 20 for the catch and barrier outside the panel sweep. gross catch volume 50.27 mm³ is not usable containment. require evidence for oil, vapour, tilt, inversion, breakthrough, ageing and replacement. no open drain.
4. on the dry side, trial a Ø0.30 ±0.03 bore × 4 ±0.2 restrictor, then Ø1 ±0.1 bore tubing ≤40 long to the upper cap `p_s`. allow a 5 × 5 lane for tubing up to Ø2.5, bend radius ≥10 or maker minimum if larger. no intentional bleed into the board space. relocate the panel if reach or bend fails.
5. route the rear bore to `p_r` in a separate Ø2 ±0.1 clear duct ≤12 long. shield the outlet from splash with a downturned hood. maintain ≥2 free throat height and ≥3 external clearance. reference clean outside air, not the tray, USB opening, common manifold or cartridge inlet jet. prevent simultaneous hand blockage. measure differential `p_s − p_r` and both ports against independent ambient.

### seal and bore checks

for the socket seal, prefer a fixed takeoff collar, not a boot that pulls on a spring contact. reserve a 3-wide circumferential band on the collar and 1 clearance at each edge. the trial therefore needs at least 5 uninterrupted length outside the moving envelope. size the radial seal only with actual diameter, material, pull, pressure and chemical limits. reject this route if the band intersects a slot, vent or insulated joint.

at `U4`, use an independently supported cap and rear manifold with shimmed hard stops. only the gasket may touch the lid. no hard contact or tube load on the can. qualify its permitted load first. trial gasket free thickness 0.80 ±0.02, assembled gap 0.64 ±0.02 **including** board bow, mask, installed height and stop error. squeeze `1−gap/free` spans approximately 15.38–24.39%.

measure force, compression set, port closure and leakage after cycling. reject unless the actual material and sensor accept the full range.

| loaded gasket, each diameter ±0.05 | radial error `e` | port edge gap | minimum web | required flat radius |
|---|---:|---:|---:|---:|
| lid ID 0.90, OD 1.40 | 0.075 | 0.075 | 0.200 | 0.800 |
| rear ID 1.50, OD 3.50 | 0.100 | 0.350 | 0.950 | 1.875 |

use `(IDmin−0.55)/2−e`, `(ODmin−IDmax)/2` and `ODmax/2+e`. include bulge in loaded diameters. require concentric edges or deduct their relative error from the web. the Ø0.55 maximum opening is a trial. check the lid seam and port offset, not just package width. keep the rear land flat and free of steps.

the [earlier ring check](../../../layout/stage-2a/route-01/README.md) gives `(0.95−0.50)/2 = 0.225` nominal radial copper clearance, below the earlier 0.25 general rule.[7][13]

trial copper ID 0.90, bore 0.55 and registration 0.075 leave 0.100. if the bottom feature needs Ø0.25 clear, a 0.45 bore with an additional 0.05 placement shift fails full containment: `(0.45−0.25)/2−0.075−0.05 = −0.025`. this is a sensitivity case, not measured clipping. inspect the real land, opening and drill limits. inspect the annular joint for a leak between the underside and the reference. do not assume a solder ring seals.

### what the measured path would need to do

[earlier model](../../../bom/stage-2a/minimum-03/control.py) and [pressure grid](../../../bom/stage-2a/minimum-03/pressure.csv): 9 of 20 simulated cases assert after three 10 ms samples at or below −100 Pa.[8][9]

the [prior assumption](../../../bom/stage-2a/minimum-02/DESIGN_SPEC.md) uses typical values at 3.7 V, not guaranteed thresholds, release or timing at 3.3 V.[7][15]

the grid assumes release at zero. neither this result nor the typical 12 s limit proves physical release or independent interruption.[8][7]

**trial discrimination only.** treat the tap as a pressure source. model total series resistance `R`, parasitic leak resistance to ambient `Rl` and gas compliance `C` (volume change per pressure). a single settling time gives `k = Rl/(R+Rl)`, `τ = kRC`, and sample gauge pressure `k p_t (1−exp(−t/τ))` from rest. a leak to the reference, flexible membrane, trapped volume or multi-stage response can invalidate this model.

- aim for `Rl ≥ 4R` and `R ≤ 10¹⁰ Pa·s/m³`. limit effective downstream volume to 100 mm³ at 100 kPa absolute. the isothermal estimate `C = V/P` gives `10⁻¹² m³/Pa`, `k ≥ 0.8` and `τ ≤ 10 ms`. include tube (≤38.02 mm³), cap, probes, barrier and sensor compliance. measure the whole response.
- for straight, laminar round passages only, `128 × μ × L/(π × d⁴)` with trial air viscosity `1.8 × 10⁻⁵ Pa·s` and lengths in metres gives `6.243 × 10⁸ Pa·s/m³` at the restrictive corners combined. that leaves about `9.376 × 10⁹ Pa·s/m³` under the trial ceiling. this estimate excludes the barrier, joints, bends, ports and source loading. do not apply it to main cartridge flow.
- budget ±5 Pa total for reference error and measurement uncertainty. a −170 Pa tap step gives at least 117.59 Pa magnitude before error at 20 ms. that leaves 12.59 Pa beyond the model threshold. three subsequent sample opportunities fit by 50 ms. from ≤220 Pa magnitude, residual plus error at 40 ms is ≤9.03 Pa. use these for fixture comparisons, not sensor deadlines or a safety limit.
- at steady −130 Pa and `k=0.8` the adverse margin is −1 Pa. at −170 Pa and `k=0.6` it is −3 Pa. even favourable error at −80 Pa and unity gain misses by 15 Pa. do not infer the real tap pressure from mouth pressure or count a marginal model hit as reliable.

## USB access and later evidence gates

`J1` is power only. the [earlier 11 × 10 allocation](../../../bom/stage-2a/minimum-03/area.csv) is not an aperture. the trial 0.5 overhang is not a new datum.[11][12][16]

centre the approach on the actual mouth. trial a 14 × 8 plug and boot gauge in a 17 × 11 window. allow ±0.2 per window span and 0.5 total offset per axis. straight side and vertical gaps are each 0.90. additional 2° drift over 30 consumes 1.048 and fails by 0.148. keep the approach open or enlarge it for the measured sweep.

keep nearby edges at least 0.50 behind the mouth. check full insertion depth, grip, withdrawal, cable bend and reaction at shell anchors, not contact tails.

no cover or switch. [electrical detection](../../../bom/stage-2a/minimum-03/DESIGN_SPEC.md) cannot prove vacancy for a silent plug. the [physical occupancy requirement](../../../bom/stage-2a/requirements-01/matrix.csv) stays unresolved, not waived.[10][14]

**future tests only, subject to separate review.** no human draw. begin with disconnected dimensional surrogates. record part and lot, datums, instrument uncertainty, extremes and before/after measurements. missing supplier limits, uncertainty across a boundary or an untested service state means hold.

| sequence | evidence needed to proceed |
|---|---|
| 1 · dry stack | gauge largest parts and smallest clearances. check face gaps, no pouch point load or migration, both guide releases, key and vertical extraction. apply qualified pull, bend and replacement cycles to inert harnesses. reject wire slip, exposed copper, pin motion or force at terminations |
| 2 · panel first | measure thread, bearing and contact curves on gauges before any cartridge. qualify torque, side load and removal cycles. require no rotation, flex-induced seal loss, pin bottoming, tab short or blocked passage. check shell continuity and centre isolation with no load |
| 3 · dry fixture | compare open inlet and installed path at matched fixture flow. record flow, mouth, tap, upper, reference and ambient together. sweep both pressure signs, step, sustained hold and release across orientations. compare gain, timing and residual with the trial bounds. require pressure and force ratings before applying stimuli |
| 4 · contamination and faults | challenge detached barrier coupons for ingress and drift. on a dry surrogate block each port separately, leak, reverse pressure, pulse both sides, pinch a tube and clear a blockage. reject liquid crossover, trapped differential, false demand, missed release or unintended restart. check a fresh valid response after recovery |
| 5 · access and signals | sweep dead, partial and full plug gauges both ways. check simultaneous button, light, probes and air paths. later authorised isolated instrumentation must correlate `GATE`, actual interruption and charge current with pressure and plug travel. include held pressure, reset, cable removal, charge completion and each configuration pin alone. require no heating during charge or sensed attachment and no restart without release and fresh intent. score physical occupancy separately from first intrusion through full withdrawal |

### scoring a future dry trace

use an unpowered inert equivalent and a calibrated pressure fixture. no cell, heater or inhalation. set an approved flow range and maximum added draw resistance before scoring. compare baseline and installed pressure drop at identical flows across that range. block the decision if the range or limit is missing.

- synchronise pressure channels to ≤1 ms. collect zero, both signs, the five earlier negative steps and returns to zero. stay within independently approved pressure limits. use the actual tap trace as input. check the full hold for decay, not just onset.
- measure `k = |p_s − ambient| / |p_t − ambient|` at the steady negative plateau. subtract uncertainty before comparing to 0.8. require the expected sign, the reference budget and the transient bounds together. repeat after occlusion and recovery. compare measured onset and release separately with qualified `GATE` limits when available.
- a shuttered reference or trapped sample can preserve a false differential. reject a false edge on clearing, sustained request after release or restart on reattachment. record raw sensor response, not only a controller command. never credit the pressure switch as an independent shutdown.

## replay

from this directory run `python3 -B check.py`. after copying, `python3 -B check.py --repo ../../..` also checks the pack, cartridge, earlier pressure code and all 20 grid rows. the [capture index](captures.md) describes the optional supplied-file check. append `--board W L T F B` with five actual numbers for the board core. no defaults represent the board.

the script checks 231 bow cases plus continuous bounds and adverse examples. a zero exit means the arithmetic reproduced, **including the negative margins**. no assembly, clearance overlay, seal, pressure response, electrical safety or build release follows.

## Sources

[1] ../../../bom/commercial-510-01/product-decisions.md

[2] ../../../bom/stage-2a/interfaces-01/README.md

[3] ../../../bom/stage-2a/interfaces-01/evidence/pack.pdf

[4] ../../../references/cartridge/reference.json

[5] ../../../references/cartridge/sources.json

[6] ../../../archive/stage-1/bom/mm510-v2-16/README.md

[7] ../../../bom/component-screen-01/sensor/findings.md

[8] ../../../bom/stage-2a/minimum-03/control.py

[9] ../../../bom/stage-2a/minimum-03/pressure.csv

[10] ../../../bom/stage-2a/minimum-03/DESIGN_SPEC.md

[11] ../../../bom/stage-2a/minimum-03/area.csv

[12] ../../../layout/stage-2a/baseline-01/README.md

[13] ../../../layout/stage-2a/route-01/README.md

[14] ../../../bom/stage-2a/requirements-01/matrix.csv

[15] ../../../bom/stage-2a/minimum-02/DESIGN_SPEC.md

[16] captures.md

[17] ../../../references/cartridge/cartridge.md