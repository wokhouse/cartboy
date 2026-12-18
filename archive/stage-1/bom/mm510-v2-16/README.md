# gameyboy-cart · prior upright 16 mm fit study

[historical parts list](core-bom.csv) · 17 dec 2026 · design reference, not released for fabrication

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

## before layout

- check usable thread length, nut engagement, rotation and board flex on a sample of the intended thickness. determine the allowable tightening torque.
- the maker lists a typical spring force of **42 N**.[1] this is not a cartridge rating. check force over travel against the allowable contact load before mating the reference cartridge. reject an incompatible socket.
- with heater power disconnected, check isolation, continuity and pressure transfer. check that the air inlet stays open, the reference vent stays clear and the draw signal releases after a pressure change. test leaks and condensation. bottom feed alone does not prove draw sensing.

## open parts decisions

proposed defaults, not approvals:

- plan for factory assembly of the onboard electronics, including extended catalog parts. install the socket, pressure seals and keyed pack harness separately. do not assume hand placement of the draw switch.
- start with a protected single-cell pack with a temperature lead and a keyed, replaceable connection. select the actual pack, fuse and charger settings together. the listed pack is a bench candidate only.
- keep three regulated levels. if the battery cannot sustain a setting, indicate that it is unavailable instead of silently changing levels. no preheat. the button alone must never start heating.

keep the sensor pin and assembly conflict, charger timing, usb power limits, independent temperature stops and short-circuit lockout open. verify fault recovery with inert loads before any live test. no game hardware, ordering or assembly release.

## revision history

only the three socket rows changed from the [prior upright study](../vertical-510/README.md). the [press-fit list](../core-bom.csv) is also historical. the [assembly parts cost screen](../five-board-cost.csv) uses the [saved stock and tiers](../assembly-stock.json). it excludes the socket, pack, leads, seals and any missing protection parts. do not reuse the first review’s external subtotal.

Sources:
[1] https://www.modmaker.com/mm510-v2-squonker-ss16mm05mm — modmaker · MM510 V2 Squonker, ref 624
[2] https://jlcpcb.com/capabilities — jlcpcb · rigid pcb capabilities, drilling
