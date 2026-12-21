# Pocket 2c.08 · G4 · 2026-12-21 PT

**Data tracks: one drilled In2.Cu GND component.** All 50 B.Cu segments (0.18 mm wide) project onto it across their full width except at the two actual layer changes. No other trace overlap with non-GND copper or void. Centreline lengths in mm, total / off GND:

- `USB_N` 9.9152 / 0; `USB_P` 10.8527 / 0. `USB_DM` and `USB_DP` are front only.
- `LINK_N` 27.0419 / 0.4779 at (6.58,11.91); `LINK_P` 27.1516 / 0.5039 at (7.00,11.25). Each deficit runs from its own bore through its ring and clearance to first GND, with no subsequent gap.

The through GND via (7.55,13.44), 1.812/2.258 mm from N/P, overlaps both saved pours by ~0.212 mm² each after drilling. Even clipped to x4–8.5, y10–14, it shares each side's local reference under both legs before and after 0.05 mm inward erosion. Erosion preserves common centreline coverage apart from the enlarged via exits, **not full-width margin**: `USB_P` has only 0.0031 mm of nominal ground beyond its edge near (13.562,31.092). `USB_N` and `LINK_P` also lose edge coverage in this control.

**Pads differ from tracks.** U4.3 projects ~0.0507 mm² onto `SYS_3V3` and ~0.0606 mm² onto void; U4.4 projects ~0.00195 mm² onto void. These are pad ends, not exempted fanouts.

**Power: 7/7 share drilled In1.Cu within x1–14.25, y11–26.** P102.1/C102.2 (3,13.4), (3,14.2); J102.3 (3.89,19.84), (4.51,19.84); U101.4 (10.7,19.44); C101.2 (12,24.4), (12.8,24.4). Verified pad-face paths.

Extending to y2 brings in U2's (8.53,3.5), (9.32,3.5), its B.Cu-connected (7.55,13.44), and C5.2's (4.85,8.65): 11/11. Both (2.4,9.2) and (3.2,9.2) also join. Distinguish C20.2's (10.7,2.05): if counted as the fourth instead, **10/11 on clipped In1**. It joins U2 locally on B.Cu and rejoins on In1 when extended to y1. All these groupings survive 0.05 mm erosion after clipping. Independent 10 and 12.5 µm fill scans agree in both requested windows.

Source: `/home/fungj/.hermes/cache/scratch/pocket08.RT2oqsXU/job.HLkeV3/Pocket.kicad_pcb` (09:16 PT, SHA-256 `87bde2cb5cf2d2b11a7ca5a2212f3457fc12257c512d666d9f58d953d7f6d5cf`), lines 12, 58769, 60900, 61423, 62354. KiCad 10.0.6, private copy, no refill. Saved fills plus flashed copper and tracks minus 320 drill openings; coordinates in mm relative to (100,35). Geometry only, not impedance, current capacity or fabrication tolerance.
