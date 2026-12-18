# gameyboy-cart · prior upright 510 study

[historical parts list](core-bom.csv) · 17 dec 2026 · fit study only

the cartridge stands perpendicular to the top face. the socket passes through the board. the nut takes the threads, not the board. no bracket or press-fit carrier.

```text
            cartridge
                │
          ┌─────┴─────┐
          │ 510 socket│
       ───┴───────────┴───  flange
  ═══════════╡   ╞═══════════  pcb with smooth clearance hole
           ┌─┴───┴─┐
           └───┬───┘        backer nut and return ring below
               │            insulated hollow contact
```

## trial hardware

use the [varitube bottom-feed 510](https://varitube.com/vt-510-bottom-feeding-510-self-adjusting-or-manual/) as the fit reference. the black 22 mm option has seller code `163-BL`.[1]

the external `M10x0.5` thread accepts a brass nut. the kit includes a ground ring and has a hollow center pin.[1]

reserve the flange area above and space below for the nut, ring, tool, insulated leads and pressure connection. keep copper, vias and components out of the cutout and clamp areas on both faces. use separate leads for the center contact and shell ring. do not use clamping pressure against pcb copper as the return path.

## proposed opening, not a released footprint

try one **10.5 mm diameter** unplated circular cutout on the mechanical outline. do not add a second drill at the same location. jlcpcb routes holes at or above 6.3 mm.[2]

against a nominal 10.0 mm body, the centered radial gap is `(10.5 − 10.0) / 2 = 0.25 mm`.[1]

this is a trial size, not a specified panel cutout. the linked assembly guide required sign-in. the maximum thread diameter, allowable panel thickness and tightening torque remain unverified.

## before layout

- measure the threaded body and usable length. check fit on a sample board with the intended thickness, nut and ring. confirm thread engagement, tool access, anti-rotation and board flex during cartridge changes.
- with heater power disconnected, check center-pin force and travel, shell continuity and insulation between contacts with the cartridge removed. check that the installed cartridge does not block the air inlet.
- test draw detection with the reference vent open and the sensor protected from liquid. confirm the signal releases. a hollow pin alone does not prove pressure transfer.

the [first parts list](../core-bom.csv) is historical. only its socket rows changed in this revision. reuse the [assembly-only cost screen](../five-board-cost.csv), not the old external-parts subtotal. the socket and leads are outside the jlc assembly estimate. no order, assembly process or manufacturing files approved.

Sources:
[1] https://varitube.com/vt-510-bottom-feeding-510-self-adjusting-or-manual/ — varitube · VT 510 bottom feed, 163-BL
[2] https://jlcpcb.com/capabilities — jlcpcb · rigid board capabilities, drilling and routing
