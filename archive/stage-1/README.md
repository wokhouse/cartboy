# gameyboy-cart · upright 16 mm prototype with flat pouch

**stage 1s · 18 dec 2026 · bench review only. do not order.** [release holds](layout/stage-1-s/README.md) · [editable board](layout/stage-1-s/review/cart.kicad_pcb) · [assembly view](layout/stage-1-s/review/assembly.png) · [bench list](layout/stage-1-s/review/bench-population.csv) · [review archive](layout/gameyboy-cart-1s-review.zip)

[the two supply tracks at `U12.5`](layout/stage-1-s/review/junction.png) now meet without a narrow gap. [the scan](layout/stage-1-s/review/channels.csv) still flags 71 track pairs on 14 nets. [the restart test](layout/stage-1-s/review/receiver-gate.txt) still permits both commands in eight negative cases. no physical tests. keep the battery and heater disconnected. earlier revisions are controls, not assembly options.

**stage 1r · 18 dec 2026 · bench review only. do not order.** [release holds](layout/stage-1-r/README.md) · [editable board](layout/stage-1-r/review/cart.kicad_pcb) · [assembly view](layout/stage-1-r/review/assembly.png) · [bench list](layout/stage-1-r/review/bench-population.csv) · [review archive](layout/gameyboy-cart-1r-review.zip)

[each pull-down now has two ground paths](layout/stage-1-r/review/ground-map.png). both pads retained ground in all 777 simulated single breaks. [other ground losses](layout/stage-1-r/review/ground-holds.txt) can affect the controller, temperature switch and timer. no physical tests. keep the battery and heater disconnected. earlier revisions are controls, not assembly options.

**stage 1q · 18 dec 2026 · bench review only. do not order.** [release holds](layout/stage-1-q/README.md) · [editable board](layout/stage-1-q/review/cart.kicad_pcb) · [assembly view](layout/stage-1-q/review/assembly.png) · [bench list](layout/stage-1-q/review/bench-population.csv) · [review archive](layout/gameyboy-cart-1q-review.zip)

[the new routing](layout/stage-1-q/review/arm-map.png) keeps each input with its pull-down in all 70 sampled signal breaks. [two separate ground breaks](layout/stage-1-q/review/return-gate.txt) still disconnect the resistors from ground. the controller and feedback tests still show restarts. no physical tests. keep the battery and heater disconnected. earlier revisions are controls, not assembly options.

**stage 1p · 18 dec 2026 · bench review only. do not order.** [release holds](layout/stage-1-p/README.md) · [editable board](layout/stage-1-p/review/cart.kicad_pcb) · [assembly view](layout/stage-1-p/review/assembly.png) · [bench list](layout/stage-1-p/review/bench-population.csv) · [review archive](layout/gameyboy-cart-1p-review.zip)

[separate controller outputs](layout/stage-1-p/review/arm-map.png) block the post-use restart after one open contact in the model. [11 simulated track or via breaks](layout/stage-1-p/review/phase-gate.txt) disconnect an input from its pull. unused permission and common controller faults remain open. no physical tests. keep the battery and heater disconnected. earlier revisions are controls, not assembly options.

**stage 1o · 18 dec 2026 · isolated bench only. do not order.** [release holds](layout/stage-1-o/README.md) · [editable board](layout/stage-1-o/review/cart.kicad_pcb) · [assembly view](layout/stage-1-o/review/assembly.png) · [bench list](layout/stage-1-o/review/bench-population.csv) · [review archive](layout/gameyboy-cart-1o-review.zip)

the two chips each read both run signals. [the matched test](layout/stage-1-o/review/crosscheck.txt) found eight unexpected restarts on 1n and none on 1o. the [split traces](layout/stage-1-o/review/split.png) survive both earlier cuts in the model. [a temporary open at the driver](layout/stage-1-o/review/source-joints.csv) can still imitate disarm before a fresh grant and draw. no physical tests. keep the battery and heater disconnected. earlier revisions below are controls, not assembly options.

**stage 1n · 18 dec 2026 · isolated bench only. do not order.** [release holds](layout/stage-1-n/README.md) · [editable board](layout/stage-1-n/review/cart.kicad_pcb) · [assembly view](layout/stage-1-n/review/assembly.png) · [bench list](layout/stage-1-n/review/bench-population.csv) · [review archive](layout/gameyboy-cart-1n-review.zip)

1n blocks the original restart in the simulation. a [different failure](layout/stage-1-n/review/partial-gate.txt) needs a partial disarm, a false inverter output and a fresh grant. [both builds](layout/stage-1-n/review/replay.txt) match on decoded artwork and drills. no physical interruption test. keep the battery and heater disconnected. [1m](layout/stage-1-m/README.md) is a rejected control, not an assembly option. use the 1n bench list for this layout, not the historical r1 list.

[shutdown hold on 1k and 1l](layout/review-1l-restart/README.md): both commands can return without a new grant in a combined fault simulation. no physical interruption test.

**stage 1l · 18 dec 2026 · isolated bench alternative only. do not order.** [pad comparison](layout/stage-1-l/review/pad-trial.png) · [process limits](layout/stage-1-l/process.md) · [editable trial](layout/stage-1-l/review/cart.kicad_pcb) · [checks](layout/stage-1-l/README.md) · [review archive](layout/gameyboy-cart-1l-review.zip)

1l tests 0.25 mm copper on 30 pads. it meets both factory limits at equality but differs from the chip maker’s examples. 1k remains the reference. do not mix layers. the [process question](layout/stage-1-l/review/inquiry-unsent.md) remains unsent. no battery or heater.

**stage 1k · 18 dec 2026 · isolated bench review only. do not order.** [release holds](layout/stage-1-k/README.md) · [manufacturing checks](layout/stage-1-k/process.md) · [editable board](layout/stage-1-k/review/cart.kicad_pcb) · [tscircuit source](layout/stage-1-k/cart.board.tsx) · [assembly](layout/stage-1-k/review/assembly.png) · [review archive](layout/gameyboy-cart-1k-review.zip)

[`U2` to `C5` clearance](layout/stage-1-k/review/clearance.png) increased from 0.894 to 1.322 mm. [all five extra checks](layout/stage-1-k/review/final-full.json) now run. the package examples and factory rules disagree on 30 pads at `U2/U3`. [measured artwork](layout/stage-1-k/review/process.json) · [timing limits](layout/stage-1-k/electrical.md). the [bench population](layout/stage-1-k/review/bench-population.csv) omits `J2 F1 Q2 Q3 U5 U6 U8 L2`. no battery or heater. [probe map](layout/stage-1-k/review/probes.csv) · [previous revision](layout/stage-1-j/README.md). r1 files below are historical allocations, not assembly instructions.

[current parts list](bom/stage-1-r1/core-bom.csv) · [workbook](bom/stage-1-r1/core-bom.xlsx) · [engineering review](bom/stage-1-r1/README.md) · [holds](bom/stage-1-r1/holds.csv)

**stage 1 / r1 · 17 dec 2026 · not released for ordering.** the working design uses a standalone `CH32X035G8R6`. the game processor is deferred. the draw sensor process, direct charger temperature input, independent interruption and other checks remain open.

non-passive bom · [review](bom/stage-1-r1/non-passive-bom.md) · [workbook](bom/stage-1-r1/non-passive-bom.xlsx) · [csv](bom/stage-1-r1/non-passive-bom.csv)

[factory quantities and prices](bom/stage-1-r1/five-board-cost.csv) · [change by subsystem](bom/stage-1-r1/comparison.csv) · [check results](bom/stage-1-r1/results.txt)

## board plan and cartridge · 18 dec 2026

use the [ILEVA FCC01, 1.0 ml](layout/stage-1-a/cartridge.md) for design checks instead of the `TH2-EVO` example in `R1-081`. the r1 purchasing list stays unchanged. keep `G6` open.

[board plan](layout/stage-1-a/floorplan.png) · [source and checks](layout/stage-1-a/README.md). use a roomy 130 × 84 mm outline for the first pass. group by function and leave room for probes. defer enclosure fit. the socket cutout and both-face clearance are provisional. this is not a routed board.

## airflow sensor • U5

**18 dec 2026 · use the original YTL `YLLCGQ-01-2718-DA1` (`C49230424`) for `U5`.** continue design with r1. ask jlcpcb when preparing the order, not before layout. treat the footprint and the `TM` pin assignment as provisional.

before submitting an order ([G5](bom/stage-1-r1/holds.csv)):

- [ ] review the [unsent inquiry](bom/stage-1-r2/jlcpcb-request.txt) against the final board and order quantity. get approval before sending it.
- [ ] resolve the pin and reel discrepancies. the catalog lists wave soldering. ask jlcpcb to confirm machine placement, reflow and the [pressure port and stencil](bom/stage-1-r2/lands.png) in writing.
- [ ] do not submit the order until you resolve all [open issues](bom/stage-1-r1/holds.csv).

[stage 1 / r2](bom/stage-1-r2/README.md) is a separate, all-SMT catalog alternative for a disconnected dry-air bench. [workbook](bom/stage-1-r2/core-bom.xlsx) · [parts](bom/stage-1-r2/core-bom.csv) · [checks](bom/stage-1-r2/results.txt). it requires a two-port pressure interface and costs more. no production substitution, sensor safety credit or factory acceptance. do not combine footprints or stencil data between revisions.

## selected socket

use the [ModMaker MM510 V2 Squonker](https://www.modmaker.com/mm510-v2-squonker-ss16mm05mm), ref `624`, without an extra top washer. do not substitute the standard version.[1]

the stainless top plate is 16 mm across and 0.5 mm thick. the external mounting thread is `M10x0.5`.[1]

the cartridge stands perpendicular to the board. the retaining nut threads onto the socket below the board, not into the board itself.

```text
             cartridge
                 │
            ┌────┴────┐
            │   510   │
         ───┴─────────┴───    16 mm top plate
   ═══════════╡     ╞══════════   pcb, unplated cutout
            ┌─┴─────┴─┐
            └────┬────┘       securing nut below
                 │            center contact
```

the maker lists a brass securing nut and copper solder tabs.[1] use an insulated positive lead and a separate return from the negative tab. verify both terminations and keep the center passage clear. do not use the board clamp as an electrical connection.

## proposed opening

try a **10.5 mm unplated circular cutout** in the board outline. do not duplicate it in the drill file. jlcpcb routes holes at or above 6.3 mm.[2]

| nominal, centered geometry | calculation | result |
|---|---|---:|
| gap from body to cutout | (10.5 − 10.0) / 2 | 0.25 mm |
| top plate overlap beyond cutout | (16.0 − 10.5) / 2 | 2.75 mm |

these are trial dimensions, not guaranteed margins or a maker-specified opening. overlap does not establish bearing area. reserve the full clamp, nut, tabs, tool, wiring and pressure connection on the appropriate faces. keep copper, vias and parts out of the clamp areas. do not shrink the underside clearance to the top plate diameter.

## before locking the socket footprint

- check usable thread length, nut engagement, rotation and board flex on a sample of the intended thickness. determine the allowable tightening torque.
- the maker lists a typical spring force of **42 N**.[1] this is not a cartridge rating. check force over travel against the allowable contact load before mating the reference cartridge. reject an incompatible socket.
- with heater power disconnected, check isolation, continuity and pressure transfer. check that the air inlet stays open, the reference vent stays clear and the draw signal releases after a pressure change. test leaks and condensation. bottom feed alone does not prove draw sensing.

## confirmed design choices

- prefer one integrated component over several lower-priced parts when it meets the same requirements. keep separate parts where a common failure could defeat independent stops. simplify first, then minimize cost.
- use one protected flat lithium-polymer pouch cell. make it replaceable without soldering via a keyed connector with positive, return and temperature leads. select the exact pack, harness, protection and charger settings together. the r1 pack is a conditional selection, not an approved electrical or mechanical interface.
- **jlcpcb must source and assemble every onboard electronic component**, including the controller, draw sensor and board-side battery connector. economic or standard assembly and extended library parts are acceptable. require an exact assembly code and compatible factory process. no separately purchased chips, customer-supplied parts or hand-fitting missing electronics.
- keep the 510 socket, seals, pouch and external harness as separate final assembly.
- provide three regulated levels, with no preheat. change levels only while idle. if the selected level is unavailable, inhibit the heater and indicate that state instead of silently changing levels. the button alone cannot start heating. no specific operating voltages are approved.

the old `CU-JAS427` bench example uses two cells, not one.[5] its price, capacity and charge-time assumptions do not carry over. the [r1 review](bom/stage-1-r1/README.md) prices `CU-J484` and its proposed connector parts separately and records the charger and pack conflicts.

## socket sourcing · 17 dec 2026

**selected supplier: ModMaker direct (uk).** use the 16 mm `MM510 V2 Squonker`, ref `624`, listed at £7.00.[1] no domestic substitute selected.

modmaker names dhl for us delivery.[3] dhl express lists electronic cigarettes and accessories as prohibited goods.[4] the listing alone does not establish that the carrier accepts this bare connector. confirm eligibility for this exact item before counting on delivery. do not substitute a larger flange without a fit review.

keep the draw sensor pin and assembly conflict, charger timing, usb power limits, independent temperature stops and short-circuit lockout open. verify fault recovery with inert loads before any live test. no game hardware, order or manufacturing release.

## revision history

the [previous pouch list](bom/mm510-v2-16-pouch/core-bom.csv), [standalone comparison](bom/stage-1-standalone/README.md) and [timing study](bom/simplification-01/README.md) are historical. their calculations do not release r1.

the [previous 16 mm study](bom/mm510-v2-16/README.md) retains the historical bench pack. the [assembly parts screen](bom/five-board-cost.csv) and [stock snapshot](bom/assembly-stock.json) belong to the previous design, not r1. they exclude the socket, pack, mating connector, leads, seals and unresolved protection parts. they are not a delivered price.

Sources:
[1] https://www.modmaker.com/mm510-v2-squonker-ss16mm05mm — modmaker · MM510 V2 Squonker, ref 624
[2] https://jlcpcb.com/capabilities — jlcpcb · rigid pcb capabilities, drilling
[3] https://www.modmaker.com/content/delivery — modmaker · us delivery
[4] https://www.dhl.com/us-en/home/express/help-and-support/frequently-asked-questions/getting-started/what-can-i-ship.html — dhl express · prohibited goods in the us
[5] https://www.batteryspace.com/polymer-li-ion-battery-pack-3-7v-3000mah-11-1wh-5a-rate.aspx — batteryspace · prior bench pack CU-JAS427