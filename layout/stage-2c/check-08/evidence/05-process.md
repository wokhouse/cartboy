# Pocket 2c.07 · 05 — JLCPCB process review

**Do not release for assembly.** A four-layer, two-sided Standard build is a published service.[8]
That does not approve this artwork.[8]

**Decision on the exceptions:** U105 meets the published 0.25 width and 0.15 gap exactly (§8).[1][7]
J4 clears its 0.23 locator rule by only 0.000094, and its four shell rings sit at the 0.15 absolute minimum (§§13–14).[1][3][7]
U104 has no such exception: its ring starts 0.225 from the bore, while the nearest actual track is 0.255 away (§15).[1][3]

Resolve the U1/U2 narrow lands, real same-net gaps, U104 ring and production stencil, J4 retention joints, edge placements and panel before release.[1][7][10]
For the next routing study, freeze a named 1 oz outer / 0.5 oz inner construction and restore the adjacent USB return.[1][5][9]
Do not substitute 2 oz outer copper: both shell rings and fine-pitch mask limits change.[1][7][9]

**Evidence.** 2026-12-21 PT · `/home/fungj/projects/gameyboy-cart` · `layout/stage-2c/pocket-07/` at assigned baseline `62c92b5`.[1]
PCB SHA-256 `ce82c2b2c1cbe5a569f122cf702f052fc17d232a501fdeaa90b9090893dbb9fb`.[1]
I measured the saved board, not a proposed revision. Dimensions are mm unless stated. Positions are native front-view coordinates, including back parts. Values below are nominal design geometry; process limits are not measured finished tolerances. Links and source dates follow the findings.

## 1. Construction and impedance

1. **Select the process.** The board says 1.6, F.Cu / In1.Cu / In2.Cu / B.Cu, no physical stack identifier.[1]
   Of 135 positions, 118 fit (66 front, 52 back); 17 are bare.[1][4]
   Standard printed circuit board assembly (PCBA) accepts both faces, mixed surface and through-hole mounting, 1–32 layers, all stack-ups, no extra thickness restriction in that column, 2–80,000 pieces.[8]
   Economic is single-sided.[8]
   This does not override fabrication limits.[8]
   Rigid FR-4 at 1.6 has ±10% thickness (1.44–1.76).[7]
   Published multilayer outer options are 1 or 2 oz; inner 0.5 default, 1 or 2 oz, subject to thickness/layers.[7][27]

2. **Stack options.** The public *4-Layer Impedance Control Stackup* table had **1.6 mm, 1 oz, 0.5 oz** checked.[9]
   I read all 19 entries, not other selector combinations.[9]
   They give 18 distinct dielectric constructions, 16 distinct outer-to-inner distances and one copper tuple: **35 / 15.2 / 15.2 / 35 µm**.[9]
   In the table, each ply is glass style (pressed thickness).[9][26]
   Read from either outer foil toward the adjacent inner copper; `h` is the sum per side, not the sum of both sides.[9]
   Core excludes its copper.[9]
   Entry 1 reproduces entry 2 here; “No requirement” is not a controlled construction selection.[9][26]

| # | Public option | Outer → inner prepreg | h | Core |
|---:|---|---|---:|---:|
| 1 | No requirement | 7628 (0.21040) | 0.21040 | 1.065 |
| 2 | JLC04161H-7628 | 7628 (0.21040) | 0.21040 | 1.065 |
| 3 | JLC04161H-3313 | 3313 (0.09940) | 0.09940 | 1.265 |
| 4 | JLC04161H-1080 | 1080 (0.07640) | 0.07640 | 1.265 |
| 5 | JLC04161H-7628A | 7628 (0.218) + 1080 (0.07640) | 0.29440 | 0.865 |
| 6 | JLC04161H-3313A | 3313 (0.107) + 3313 (0.09940) | 0.20640 | 1.065 |
| 7 | JLC04161H-1080A | 1080 (0.084) + 1080 (0.07640) | 0.16040 | 1.065 |
| 8 | JLC04161H-7628B | 7628 (0.218) + 7628 (0.218) + 2116 (0.11640) | 0.55240 | 0.4 |
| 9 | JLC04161H-2116A | 2116 (0.124) + 7628 (0.218) + 2116 (0.11640) | 0.45840 | 0.6 |
| 10 | JLC04161H-2116B | 2116 (0.124) + 7628 (0.21040) | 0.33440 | 0.865 |
| 11 | JLC04161H-2116C | 2116 (0.124) + 1080 (0.07640) | 0.20040 | 1.065 |
| 12 | JLC04161H-1080B | 1080 (0.084) + 1080 (0.084) + 1080 (0.07640) | 0.24440 | 1.065 |
| 13 | JLC04161H-7628G | 7628 (0.218) + 7628 (0.218) + 1080 (0.07640) | 0.51240 | 0.5 |
| 14 | JLC04161H-2116 | 2116 (0.11640) | 0.11640 | 1.265 |
| 15 | JLC04161H-7628E | 7628 (0.218) + 7628 (0.21040) | 0.42840 | 0.6 |
| 16 | JLC04161H-2116D | 2116 (0.124) + 7628 (0.21040) | 0.33440 | 0.7 |
| 17 | JLC04161H-7628F | 7628 (0.218) + 7628 (0.218) + 7628 (0.21040) | 0.64640 | 0.25 |
| 18 | JLC04161H-2116E | 2116 (0.124) + 2116 (0.11640) | 0.24040 | 0.865 |
| 19 | JLC04161H-7628C | 7628 (0.218) + 7628 (0.218) + 7628 (0.21040) | 0.64640 | 0.15 |

3. **Use the selected construction, not nominal weight arithmetic.** Effective dielectric constants: 7628 4.4, 3313 4.1, 1080 3.91, 2116 4.16, core 4.6.[9]
   Mask 3.8; above substrate / trace / between traces 1.2 / 0.6 / 1.2 mil (30.48 / 15.24 / 30.48 µm).[9]
   The laminate guide's finished-copper table instead says 1.6 mil outer at 1 oz (40.64 µm), 0.6 mil inner at 0.5 oz (15.24 µm), 1.2 mil inner at 1 oz (30.48 µm).[26]
   Its note 4 explains 17.5 µm supply → 15.2 µm processed inner; it does **not** reconcile 40.64 vs 35 outer.[26][27]
   Use the named table for modelling pending a controlled build sheet.[9]
   These values are not guaranteed local minima.
   Copper coverage affects lamination; JLC recommends filling empty areas below 25% coverage.[29]
   I did not qualify copper balance, warpage or current capacity.[9][29]

4. **USB.** JLC's differential-pair guide §3 gives typical USB 90 Ω differential, close length match, controlled width/spacing, managed transitions and solid ground beneath the pair.[24]
   It does not prescribe a universal width.[24]
   Rigid capabilities list ±10% standard, ±5% on special request; the laminate guide calls standard free **testing** ±20% and offers precision testing.[7][26]
   At 90 Ω these correspond to 81–99, 85.5–94.5 and 72–108 Ω respectively.[7][26]
   Do not equate a test window with the fabrication commitment or the assembly tier.[7][26]
   **Routing input, not approval:** carry `JLC04161H-3313` (h 0.09940) as a specific thin-dielectric candidate and compare `JLC04161H-7628` (0.21040).[9]
   At the actual 0.18 width, width/h changes from 1.811 to 0.856.[1][9]
   Neither ratio proves impedance.[1][9]
   All six USB data nets use 0.18 tracks.[1]
   Minimum same-layer stroke gaps by pair: `USB_N`/`USB_P` 0.320, `LINK_N`/`LINK_P` 0.160, `USB_DM`/`USB_DP` 0.187696.[1]
   These are local minima, not constant pair spacing.[1]
   `LINK_N`/`LINK_P` B.Cu centre lines sum to 31.058683 / 33.299252.[1]
   The baseline film record gives only 7.3168 / 8.4032 over In2 ground, 7.8799 / 7.1487 over PACK.[5]
   In1 is not the adjacent B.Cu reference.[1][6]
   These projections are inherited, not a new return-path proof.[1][5][6]
   Recheck continuous drilled reference under each changed span (F→In1, B→In2), transitions, separation, mask and etched widths. Require a stack-specific pair prescription, tolerance and test/coupon agreement before claiming control. No calculator or impedance test used.

## 2. Copper, mask and exceptions

5. **Rule hierarchy.** Project minima: track / clearance 0.16 / 0.16, via diameter 0.60, hole 0.30, via ring 0.13, hole-to-hole 0.30, copper-to-edge 0.50 and hole clearance 0.23.[2]
   Default track 0.18 is not the minimum.[2]
   `.kicad_dru` lines 2–9 ask for 0.25 hole clearance generally, 0.23 only for J4 mechanical NPTH to its pads 1/12, and 0.15 clearance only for eight specified U105 pad pairs.[3]
   Those predicates do not change fabrication capability, or establish what a particular rule engine checked.[3]

6. **Do not use a trace rule for a land.** JLC's multilayer 0.5/1 oz track width and spacing are 0.09/0.09 (3.5 mil = 0.0889), not the 1/2-layer 0.10 headline.[7][27]
   Track width tolerance ±20% gives 0.128–0.192 on 0.16 and 0.144–0.216 on 0.18.[7]
   No corresponding ±20% pad or pitch tolerance is stated here.[7][27]
   Across 1,984 native segments, minimum width 0.16.[1]
   Different-net segment gaps F / In1 / In2 / B: 0.168553 / 0.190 / 0.170 / 0.160.[1]
   Nearest surface-mount (SMD) land to foreign track: U3.13 to `PCM_WS` 0.161556 vs 0.10 required, and vs 0.09 opening-to-trace at 1:1 mask.[1][7]
   At 2 oz the multilayer table says 0.15 (6 mil = 0.1524), the copper guide says 0.16 (6.5 mil = 0.1651) on any layer.[7][27]
   The observed 0.16 is 0.0051 below that stricter mil value.[1][27]
   J4 ring and U105 dams independently block a blind upgrade.[7][27]

7. **Published land conflicts.** Rigid → Traces gives minimum SMD pad **0.25 × 0.25** and different-net SMD pad gap **0.15**.[7]
   Standard's **0.35 IC lead pitch** is not a land-width exception.[8]
   BGA diameter allowances do not qualify non-BGA lands.[7]
   - U1, PCB lines 313 onward: 60 perimeter lands 0.20 × 0.80 at 0.40 pitch, gap 0.20.[1]
     Width misses by 0.05.[1][7]
     U2 lines 27945–28179: 14 terminals 0.24 × 0.60 at 0.50 pitch, gap 0.26 minimum to a different net.[1]
     Width misses by 0.01.[1][7]
   - U2.15 adds eight 0.23 × 0.85 fingers, 0.02 below the width if applied individually.[1][7]
     They overlap the common 1.58 × 2.85 centre by 0.075.[1]
     These are not eight independent pins.[1]
     Get explicit acceptance of the composite land and both packages; do not enlarge production lands solely to satisfy a generic row.[1][7]
   - J4's 12 surface contacts (eight 0.30 × 1.14, four 0.60 × 1.14) have 11 adjacent gaps of 0.20.[1]
     J2's 30 signal lands are 0.30 × 1.30 on 0.50 pitch.[1]
     Passing copper spacing is not connector or stencil acceptance.[1][6][7]

8. **U105 is exactly on two limits.** `BQ25185DLHR`, B.Cu, lines 21224–21421: ten 0.25 × 0.50 contacts, 0.40 pitch, 0.90 × 1.50 centre pad 11.[1][4]
   Of 55 physical land pairs, only 1–2, 2–3, 3–4, 4–5, 6–7, 7–8, 8–9 and 9–10 reach **0.150**.[1][3]
   They are different nets, 0.010 below the normal project clearance, equal to both the local rule and factory minimum.[1][3][7]
   Centre-to-contact minimum 0.350; nearest foreign segment 0.165.[1][3][7]
   At fixed pitch, uniform widths 0.249 / 0.250 / 0.251 give gaps 0.151 / 0.150 / 0.149.[1][7]
   Narrowing breaks width; widening breaks gap.[7]
   The 0.050 pitch margin over 0.35 is not process reserve on either edge.[1][7][8]

9. **Fine-pitch mask.** Board setup lines 46–60: zero pad-to-mask expansion, no footprint bridges allowed, vias tented both sides.[1]
   JLC’s laser direct imaging permits 1:1; keep ≥0.09 from openings to neighbouring traces. Its bridge diagram shows a 0.10 web between openings, distinct from the pad spacing by colour.[7]
   Its mask article describes ±0.02 alignment, not a guarantee of full exposure on every pad.[1][7][17]
   At 1 oz, minimum pad gaps for dams are 0.10 green/red/yellow/blue/purple and 0.13 black/white.[7][17]
   At 2 oz: 0.20 all colours.[7][17]
   The paired mil values 4 / 5.1 / 8 give 0.1016 / 0.12954 / 0.2032.[17]
   At U105, metric margins +0.050 / +0.020 / −0.050.[1][7]
   The last case fails even before expansion. At 2 oz the 0.20 J4 gaps are at the metric limit but 0.0032 below 8 mil.[1][17]
   For U105's gap, web = 0.150 − 2a for opening expansion `a` per side.[1]
   To retain 0.100 web requires `a ≤ 0.025` (0.0242 for 4 mil).[7][17]
   Traditional 0.050 expansion leaves 0.050.[17]
   Common mask shift does not thin the web, but 1:1 leaves zero reserve for complete pad exposure.[17]
   Full exposure under a 0.020 shift would require `a ≥ 0.020` before size error.[17]
   This is a sensitivity check, not a new mask prescription.
   Prefer green 1 oz, preserve 1:1 and explicitly require separate dams in production data.[7][17]
   JLC warns they may otherwise be omitted.[14]
   Do not apply the separate ≥3 mil overlap instruction for intentionally mask-defined lands to this 1:1 pattern.[14][25]

10. **Same-net copper needs a separate check.** JLC shows ≥0.25 between adjacent same-net tracks, including branches and hairpins.[7]
    The project's different-net clearance cannot establish this.[7][2]
   - **Actual open F.Cu channels, `SYS_3V3`:** lines 35192/36040, 0.24-wide runs on x 110.05/110.45.[1]
     At y 42.34 the interval x 110.17–110.33 is open: 0.160, short by 0.090.[1][7]
     Lines 35456/35480 have a short diagonal sliver, 0.29/√2 − 0.12 − 0.08 = **0.005061** at (108.703603,46.676103) → (108.707181,46.679681).[1][7]
   - I checked each transverse section against other full strokes, lands, via disks, holes and saved fills.[1]
     Control: the apparent 0.16 at 35304/35856 is occupied by 35312.[1]
     These are local examples, not a board-wide same-net minimum.
     Close or widen unwanted slivers in the sibling and recheck; not a short between different nets.[1]
   - B.Cu `BUS_ADC`, RN111.2 versus line 52128: opening edge x 117.56 to stroke edge 117.57 at y 70.04, **0.010** open.[1]
     The next segment 52120 enters the pad.[1]
     The non-entering leg is 0.080 short of 0.09 if “neighboring” includes a nearby leg of the same connection.[1][7]
     Confirm the interpretation or remove the near miss.[1][7]
   - Legend is independent.
     Project silk clearance 0.10; JLC pad-to-silk 0.15, character stroke 0.15 and text height 40 mil (1.016; shown as 1.0).[2][7]
     Example R22 B.SilkS line 20835 is a 0.12 graphic about 0.100 from the pad.[1]
     Treat as a clipping risk, not proof of failed text.
     Review final ink after mask priority.[1][7][14]

## 3. Drills, plated slots and the pressure port

11. **Read the right datum.** Rigid → Drilling lists ordinary multilayer drill 0.15–6.3, round non-plated hole (NPTH) minimum 0.50, hole position ±0.075, average plating 18 µm.[7]
    The 0.10 microvia option requires ≤1 thickness and ENIG/OSP.[7]
    The 18 µm average is not a guaranteed minimum local barrel wall.[7]
    Pad through-holes +0.13/−0.08; the guide recommends nominal hole ≥ maximum pin span +0.10.[7][20]
    Circular press-fit ±0.05 is a specified multilayer ENIG option for finished 0.55–2.0 holes, not a blanket tolerance.[7]
    The separate HDI FAQ's ±0.05 NPTH and ±0.076 plated component values do not certify this conventional board.[31]
    No distinct ordinary NPTH size tolerance established here.[7][20]
    The capability drawings measure hole spacing edge-to-edge, pad-to-track from **land** edge, and via/plated through-hole (PTH)/NPTH-to-track from **bore** edge.[7]
    In `pth-to-track-clearance-limit.webp`, “Min. 0.5mm” spans the hole, not the clearance.[7]
    The NPTH-to-track row does not specify an NPTH-to-SMD-land rule.[7]

12. **Vias and hole classes.** All 306 are through vias, 0.30 bore / 0.60 land (0.15 radial).[1]
    Multilayer minima 0.15 / 0.25; preferred bore ≥0.20, land diameter at least 0.10 larger, 0.15 preferred.[7]
    Actual excess 0.30.[1]
    Bore-to-foreign-track minimum 0.314178 vs 0.20.[1][7]
    Inner bore to foreign copper minimum 0.314472 vs 0.20, including fills and lands.[1][7]
    Nominal hole-edge minima: via/via 0.470260 vs 0.20; component-hole/component-hole 0.835 vs 0.45 (J4 locator to slot); plated slot/slot 2.630.[1][7]
    The **mixed** minimum is 0.438460 at SW1 Ø0.90 (132.38,73.35) to via (132.10,72.35), lines 17541/50560.[1]
    It clears project 0.30 but is 0.011540 short **if** the 0.45 pad-hole rule includes mixed pairs.[1][2][7]
    No explicit mixed row; move the via or resolve with fabrication.[1][2][7]
    Vias can be resized and have no specified finished diameter tolerance.[18][20]
    Do not give them the component-hole window or count the CAD bore as guaranteed capacity.
    Tenting guide: ideally ≤0.4, no larger than 0.5.[18]
    Tenting is not plugging or a pressure seal.[18][20]
    Saved film results F/B via bore to mask and to paste: 0.25368 / 0.25202.[5]
    My analytic pad-contour minima are 0.252033 / 0.251556 (C7.1 / C26.2), slightly smaller; not identical measurement models.[1]
    Do not round either to a 0.35 pass.[1][5]
    Ink plugging, **not** ordinary tenting, calls for ≥0.35 from other openings and no openings on either face of the via.[7][18]
    Already 134 unique bores fall below 0.35 to pad windows on either face by this nominal bore-edge test.[1]
    Do not silently substitute plugged vias.[1][7][18]

13. **J4 — two locator exceptions, not a general waiver.** `TYPE-C-31-M-12`, B.Cu, PCB 29702–30049.[1][4]
    Two Ø0.60 NPTH centres x 105.79, y 69.34 / 63.56, pitch 5.78.[1]
    Each nearest outer GND pad (1 or 12) is rectangular 1.14 × 0.60 in board axes.[1]
    Offsets 1.10 and 0.31 give `hypot(1.10−0.57,0.31−0.30)−0.30` = **0.230094**.[1][4]
    That is +0.000094 over the special 0.23, −0.019906 versus 0.25.[1][3]
    Do not claim 0.25 or apply the 0.20 track value to these lands.[7]
    Moving the whole part preserves the gap.
    The adjacent VBUS tracks 48880/48912 are **0.251249** from each bore: +0.001249 over project 0.25 and +0.051249 over JLC NPTH-to-track 0.20.[1][3][7]
    Registration sensitivity, not process yield: a 0.075 radial shift toward a land leaves 0.155094 at nominal bore; toward VBUS leaves 0.176249.[1][7]
    At both +20% symmetric trace width and that adverse shift the track gap is 0.142249.[1][7]
    If the general +0.13 diameter window also applies to locators, subtract another 0.065 radius; the land case becomes 0.090094.[7][20]
    Require the finished drill, tool, registration and peg envelope.
    Derived bound for equal rigid posts and equal holes at optimal centring: post Ø cannot exceed minimum hole Ø minus maximum pitch mismatch.
    Post size and mismatch not qualified.[1][7][20]

14. **J4 — all four plated GND stakes.** Pads 13/14: 0.90 × 2.00 lands around 0.60 × 1.70 slots; 15/16: 0.90 × 1.70 around 0.60 × 1.40.[1]
    Round-ended, cutter travel 1.10 / 0.80, overall length/width 2.833 / 2.333.[1]
    JLC's multilayer width cell says 0.35, but its text, pattern and ordering instructions say **0.50** and overall length ≥2× width.[7][14]
    Both designs meet the stricter nominal reading.[1]
    Plated slot size +0.13/−0.08 gives width 0.52–0.73; if also applied to overall length, 1.62–1.83 and 1.32–1.53.[7]
    Independent shortest/widest corners leave +0.16 / −0.14 against 2W.[1][7]
    The ratio is design guidance, not a promise of finished shape.[7][14]
    **Side and end rings are 0.150** on all four.[1]
    Multilayer 1 oz detailed row: absolute 0.15, recommended 0.20 (headline ≥0.20).[7]
    Zero nominal reserve to the absolute limit, 0.05 below recommendation.[1][7]
    At 2 oz the row requires 0.254, short 0.104.[1][7]
    Confirm the PTH rule's use on slots.
    At 0.73 width and 0.075 relative shift, isolated side ring `(0.90−0.73)/2−0.075` = 0.010 before etch effects; not a preplate capture guarantee or proof of breakout.[1][7]
    Closest foreign stroke from bore: 0.315 F.Cu (15 vs `SYS_3V3`, 35784), +0.035 over 0.28, −0.035 vs recommended 0.35.[1][7]
    Land gap 0.165 vs 0.10.[1][7]
    Inner hole to foreign copper 0.316500 vs 0.30 (13 vs `BUCK_EN` In1, 14 vs `KEY_LEFT` In2), only +0.016500.[1][7]
    A registration limit is not an additional artwork rule.
    Do not stack unknown independent errors or subtract average plating twice.[1][7]
    J4 is marked `through_hole` but has 12 B.Paste contacts and **no** shell-slot paste.[1]
    The capabilities FAQ describes typical wave soldering; the assembly FAQ says parts marked “wave soldering” are assembled manually. Neither establishes the treatment of this mixed footprint.[8][13]
    Require actual tail projection and fit across 1.44–1.76, slot fill/wetting and retention method, plus surface-contact printing and placement.[7][12]
    Neither “mixed assembly supported” nor through-hole classification proves both jobs.[1][8][12]

15. **U104 — nominal bore size does not settle process.** `YLLCGQ-01-2718-DA1`, `Trial65:YTL_2718_trial`, lines 29329–29690.[1][4]
    Native `smd` on B.Cu, three printed electrical lands (0.40/0.30/0.40 × 0.60 on 0.65 pitch), plus GND ring 4 with four paste cuts.[1]
    The Ø0.50 unplated hole at (114.50,76.70) is an airflow port, **not** a solderable lead.[1][4]
    It equals the NPTH minimum.[1][4][7]
    Pad 4's Ø0.18 anchor lies inside a radius 0.600, width 0.250 circular stroke.[1]
    Copper/mask radii **0.475–0.725**.[1]
    Bore wall to copper = **0.225**, short 0.025 vs the written general 0.25 and 0.005 vs project 0.23.[1][2][3]
    There is no named U104 exception.[3]
    This is a geometric measurement, not a claim that KiCad flags a custom-pad/NPTH pair.[1][2][3]
    JLC's 0.20 **track** test actually sees 0.255 to B.Cu GND line 38752, then 0.256396 to In2 `SYS` 52600.[1][7]
    Saved fills approach 0.2505.[1]
    Its NPTH-pad ring drawing recommends 0.45 and describes removing 0.20 for sealing film.[7]
    Here the bore already has 0.225 bare separation, outer radial span 0.475 from the wall but only 0.250 of actual ring metal.[1]
    These are separate objects, not a solid NPTH pad.[1]
    Require confirmation of retained copper, opening and no extra relief; neither row automatically accepts or rejects the ring.[1][7]
    A 0.075 radial shift leaves 0.150 to ring and 0.180 to the closest nominal track.[1][7]
    With +20% symmetric trace growth too, the adverse minimum changes to **0.155396** at In2 line 52600.[1][7]
    Keep these stress cases distinct from nominal design limits.[1][7]
    The four B.Paste sectors are independent 82-vertex polygons, not four Ø0.08 anchors.[1]
    Each area 0.183850 mm²; combined **78.03%** of the 0.942478 mm² ring.[1]
    Minimum inter-sector web ≈0.200; radii 0.475951–0.724001, so only ≈0.00095 radial reserve for complete print containment.[1]
    Nearest paste-to-port wall **0.225951**, 0.024049 below a 0.25 comparison, not a published JLC paste rule.[1][7]
    No movement of the entire footprint fixes the internal geometry.[1]
    Require explicit surface-print and reflow agreement on **all seven** openings, no paste/flux/solder or fixture obstruction in the port, pickup and cleaning restrictions, and the permissible number of heat cycles.[1][12]
    A “wave” listing, **if applicable**, means manual assembly per the PCBA FAQ, not a reflow or hidden-ring commitment.[13]
    No catalog status inferred.
    First article: inspect annulus wetting, bore patency and seal alignment before any functional use.[8][12][13]

## 4. Stencil, placement and panel

16. **Production stencil and heat.** JLC makes assembly apertures from verified SMT data, not directly from supplied Gerbers.[12]
    It normally prints selected SMT components only; through-hole components get no default apertures.[12]
    The ordering guide's paste-file statement is about a stencil order, not proof of PCBA output.[14]
    Explicit custom apertures and a step stencil are separate decisions.[12][14]
    At U105, ten independent 0.20 × 0.50 rounded paste cuts (radius 0.05) leave 0.20 between cuts, 0.025 per side across each land and no length allowance.[1]
    Centre cut 0.85 × 1.38 over 0.90 × 1.50.[1]
    Area coverage ≈79.65% and 86.87% respectively after corner corrections.[1]
    For comparison only, straight-wall area/(perimeter × foil) at 0.10 / 0.12 foil: lead 0.745 / 0.621; U104 sector 0.926 / 0.771.[1][14]
    Neither foil nor transfer efficiency established.
    Verify production cuts, local foil, print alignment, hidden joints and uncovered J4 stakes separately.[1][12][14]
    Standard table 240 ±5 °C, Economic 255 ±5 °C.[8]
    Generic reflow advice (around 245 °C for high-temperature paste) is not a measured profile.[23]
    Its double-sided paragraph says both smaller/fewer first and large first.[23]
    Resolve pass order, supporting fixture, actual peak, time above liquidus and rework exposure per part.[8][23][16]
    The dedicated Standard-only service lists 210 ±5 or 180 ±5 °C for lead-free HASL/ENIG, one paste type per order and a strength warning.[32]
    Do not assume a special local temperature for U104.
    Standard offers paste/optical inspection; X-ray is selective, not guaranteed for every bottom termination.[8][33]
    Specify the inspection list and criteria.[8][32][33]

17. **Placement spacing is a separate recommendation.** JLC's generic reflow note recommends 0.30 pad spacing; the actual rigid different-net floor is 0.15.[7][23]
    There are 205 different-net surface land pairs below 0.30, none below 0.15.[1]
    Do not classify 205 fabrication violations.[1][7][23]
    The adjacent-component matrix shows lateral separation to facing land/lead ends and vertical separation to bodies.[15]
    I screened 1,326 same-face pairs among 68 identified 0402/0603/0805 chips, two QFN-family outlines (U1/U3) and three SOT-23-family parts.[1][4]
    Compared each body envelope and each actual rounded land, not a single box enclosing every pad.[1]
    Chip–QFN recommendation 1.0 [40 mil = 1.016].[15]
    No body-only misses in the subset; **12 land-based misses** under either unit reading.[1][4][15]
    U1: C8/C16 0.590, C7/C13/C14/C15 0.690, C6 0.71708, R6 0.93493, C3 0.940.[1]
    U3: C25 0.690, R8 0.706, C26 0.825.[1]
    At C8/C16, body-only 1.20 vs nearest body/land 0.85 vs land/land 0.59: margins +0.20 / −0.15 / −0.41 against 1.0.[1][15]
    Confirm the datum before disturbing bypass placement.
    No substitute package category assigned to U105 or U104; their nearest screened body/land neighbours are C111/C112 at 0.875 and C110 at 1.1253 respectively.[1][15]

18. **Finished edge vs carrier.** Terms §2 require medium/low density and component **body ≥2.5** from board edge.[10]
    The rail illustration's 0.5 callout on the other sides does not waive those terms.[11]
    A fixture can help transport overhanging or dense two-sided assemblies, not change the finished gap.[10][11][16]
    I measured all 118 fitted nominal bodies from the fabrication drawing (Fab), none missing.[1][4]
    Signed clearances below 2.5 to the finished exterior: **21**.[1][10]
    Outer rectangle x 100–134.5, y 35–91.733333.[1]
    Negative means overhang.
    J4's nominal left metal housing reaches x 99.50, i.e. −0.50 clearance and **−3.00 rule margin**.[1][4][10]
    - Front (8): SW8/SW9 0.40, SW1 0.85, D101 0.92, C31 1.42, R13/R16 1.625, J5 1.75.[1]
      Closest pass U5 2.56.[1]
      Including actuator projections gives SW8/SW9 −0.30, SW1 −0.78; J5's extended card depiction reaches −2.25, not attributed to the fixed socket.[1]
    - Back (13): J4 −0.50, R17/R18 0.94, J102 1.11, L102 1.35, C115 1.5583, R112 1.58, R5 1.67, R21 1.925, Q101/SW10/SW11 2.05, J3 2.30.[1]
      Closest pass C20 2.52.[1]
      Nominal margins are not placement tolerance.[1]
    - If the same rule includes the internal cut, **12 cut comparisons below 2.5**, two shared with exterior (31 unique).[1][10]
      Front: RN102 1.05, C33 1.52, RN103 1.85, U7 1.92, SW1 1.95.[1]
      Back: C110 0.625, R111 1.2024, RN104/RN113 1.50, RN111 1.56, J4 1.6321, U104 2.265.[1]
      C27 at 2.50 is equality.[1]
      Confirm which edge controls and obtain a disposition for each affected placement.[1][10]

19. **Profile.** Lines 34313–34394: 34.50 × 56.733333; internal obround 21.45 × 1.80, end R0.90, not a plated drill slot.[1]
    Minimum non-plated routed slot 1.0, size ±0.2: width 1.60–2.00, overall length 21.25–21.65 if applied to length.[7]
    Separate from flex travel, bend and fit.[1][6][7]
    Copper-to-route and routed cut ≥0.20, V-score edge ≥0.40.[7]
    Native minima 0.5005 at both exterior and cut in saved fills vs project 0.50.[1][2]
    JLC's headline ±0.1 is not the regular routing promise: ±0.20 regular, ±0.10 precision requires ≥50 × 50 and at least three Ø1.5 or larger tooling holes at different corners.[7]
    Unit width fails; panel eligibility unconfirmed.[1][7]
    V-score ±0.40.[7]
    Keep separate plated/NPTH drill data and unambiguous cut geometry; JLC's KiCad 9 export note accepts separate files, not verification of a KiCad 10 production set.[1][7][30]

20. **Panel required, not a product enlargement.** Bare rigid minimum 3 × 3 at this thickness.[7]
    Standard assembly lists single 70 × 70 to 460 × 500, panel 70 × 70 to 250 × 250, rails and fiducials mandatory.[8]
    JLC says it adds 5 mm process rails on two sides by default and adds material to meet 70 × 70 on small jobs.[7][8][28]
    Even four 5 mm rails give only 44.50 × 66.733333.[1][11]
    A centred one-up 70 square would need 17.75 per side in x and 6.633334 per side in y before accounting for separation, overhang and supports.[1][8]
    Require the engineered panel drawing; this arithmetic is not a rail design.[1][11][28]
    - Standard guidance: rails ≥5, tooling Ø2, 3–4 undrilled Ø1 copper marks with Ø2 mask openings.[7][11]
      Process-edge guidance puts centres 3.85 from panel edge.[21]
      This gives 3.35 to copper but 2.85 to the opening.[11][21]
      Rail text says ≥3.35 **including keep-out**; its detail image measures to copper.[11]
      If Ø2 is the keep-out, centre ≥4.35, inward extent ≥5.35.[11]
      Clarify or provide extra rail width.
      Keep marks/tooling off product copper; require a usable registration pattern for each face.[7][11][21]
    - Factory panel with rails normally gets marks and tooling there.[22]
      V-cuts need a ≥70 × 70 panel, ≥2 between parallel cuts, 3 recommended.[7][22]
      Default zero-spacing scores may conflict with overhangs.[1]
      JLC's routed panel row lists 1.6 or 2 gaps; the general spaced-panel row says ≥2.[7]
      Prefer ≥2 plus actual overhang/tool clearance.[7][22]
    - For perforated tabs, the capability row says tab ≥5, holes Ø0.5–0.8 and spacing 0.2–0.3.[7]
      The specific guide recommends 5–8 holes Ø0.60 with 0.35–0.40 **edge gap**, 0.30 minimum.[19]
      Do not assume the 0.2 spacing survives review.
      Keep tabs, clamping and break force away from ports, edge parts and the ribbon cut.[19]
      Require removal and residual-edge approval.[7][19]

## Boundary and handoff

**Layout owner:** remeasure the same-net channels, mixed drill pair, mask proximity, edge placements and USB references on the actual sibling. Retain only unchanged local measurements. **Factory evidence still needed, not requested here:** named construction and test basis, actual finished drill/slot/land overlays, narrow-pad and edge dispositions, two face-specific placement and stencil records, heat sequence, joint inspection and final panel drawing. **First article:** verify critical dimensions, seating, retained slot solder, hidden joints and unobstructed pressure path before functional qualification.

Method: parsed the pinned native board; transformed pad centres and Fab geometry once, checked fitted references and native Fab extents with KiCad 10.0.6 on a private copy.[1][4]
Measured finite strokes, rounded pads, slot centre segments plus radii, custom primitives and saved filled polygons.[1]
Used nominal Fab body extents, not courtyard or 3D tolerance envelopes.[1]
Geometry screens are not exhaustive production-film DRC.
The saved film and return figures are existing evidence only.[1][4][5]

Public JLCPCB process documents only, retrieved 2026-12-21 PT. No catalog, quote, upload, contact, order, board edit, build, live test or power. No exact reel, manufacturer land/peg/thermal approval, factory artwork, final stencil, process capability distribution or physical fit verified. This is not a release.

## Sources

[1] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/Pocket.kicad_pcb — Pocket.kicad_pcb · 2c.07 · baseline
[2] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/Pocket.kicad_pro — Pocket.kicad_pro · 2c.07 · baseline
[3] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/Pocket.kicad_dru — Pocket.kicad_dru · 2c.07 · baseline
[4] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/parts.csv — parts.csv · 2c.07 · baseline
[5] ../../../../../projects/gameyboy-cart/layout/stage-2c/pocket-07/report.json — report.json · 2c.07 · baseline
[6] ../../../../../projects/gameyboy-cart/layout/stage-2c/route-review/README.md — README.md · 2c.07 · routing notes
[7] https://jlcpcb.com/capabilities — JLCPCB · Rigid PCB Capabilities · accessed 2026-12-21
[8] https://jlcpcb.com/capabilities/pcb-assembly-capabilities — JLCPCB · PCB Assembly Capabilities · accessed 2026-12-21
[9] https://jlcpcb.com/impedance — JLCPCB · Controlled Impedance PCB Layer Stackup · accessed 2026-12-21
[10] https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service — Terms and Conditions of JLCPCB Assembly Service · updated 2026-12-08
[11] https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order — How to Add Edge Rails and Fiducials for PCB Assembly Orders · updated 2026-09-09
[12] https://jlcpcb.com/help/article/smt-stencil-data-prepared-for-smt-orders — How Is SMT Stencil Data Prepared for JLCPCB SMT Orders? · updated 2026-09-09
[13] https://jlcpcb.com/help/article/pcb-assembly-faqs — PCB Assembly FAQs · updated 2026-09-09
[14] https://jlcpcb.com/help/article/instructions-for-ordering — Step-by-Step Ordering Guide | JLCPCB PCB Manufacturing · updated 2026-11-10
[15] https://jlcpcb.com/help/article/minimum-spacing-for-smd-components — Minimum Spacing Requirements for SMD Components · updated 2026-09-09
[16] https://jlcpcb.com/help/article/uses-for-fixtures-and-pallets-during-smt-soldering — Uses for Fixtures and Pallets During SMT Soldering · updated 2026-11-30
[17] https://jlcpcb.com/blog/basic-design-of-solder-mask — Basic Design of Solder Mask · updated 2026-11-18
[18] https://jlcpcb.com/help/article/pcb-via-covering — Via Covering in PCBs: Tented, Untented, Plugged, Epoxy-Filled & Copper-Epoxy Options | JLCPCB · updated 2026-11-10
[19] https://jlcpcb.com/blog/mouse-bite-panelization-guide — Technical Guidance: Mouse Bite Panelization Guide · updated 2026-11-10
[20] https://jlcpcb.com/help/article/difference-and-tolerance-explanation-between-via-and-pad-holes — Process Technology: Difference and Tolerance Explanation Between Via and Pad Holes in PCB · updated 2025-04-24
[21] https://jlcpcb.com/help/article/specifications-for-adding-process-edges-and-positioning-holes — Design Optimization: Specifications for Adding Process Edges and Positioning Holes · updated 2026-09-09
[22] https://jlcpcb.com/help/article/pcb-panelization — PCB Panelization · updated 2026-11-10
[23] https://jlcpcb.com/help/article/reflow-soldering-principles-and-precautions — Manufacturing Insights: Reflow Soldering Principles and Precautions · updated 2026-09-09
[24] https://jlcpcb.com/blog/differential-pair-in-pcb-design — PCB Basics: Differential Pair in PCB design · updated 2026-12-05
[25] https://jlcpcb.com/help/article/how-to-order-boards-with-solder-mask-defined-pads — How to Order Boards with Solder Mask Defined Pads · updated 2025-04-24
[26] https://jlcpcb.com/help/article/multi-layer-pcb-standard-laminated-structures — Multi-Layer PCB Standard Laminated Structures · updated 2026-11-16
[27] https://jlcpcb.com/help/article/jlcpcb-copper-weight — JLCPCB Copper Weight (Thickness) Guide · updated 2026-11-10
[28] https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq — Common PCBA After-Sales Issues & FAQs · updated 2026-09-09
[29] https://jlcpcb.com/help/article/inner-layer-copper-coverage-pcb — Inner Layer Copper Coverage & PCB Thickness Control · updated 2026-03-30
[30] https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-9 — How to Generate Gerber and Drill Files From KiCad 9 · updated 2026-11-10
[31] https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq — JLCPCB HDI PCB Capabilities & FAQ Guide · updated 2026-12-10
[32] https://jlcpcb.com/help/article/medium-low-temperature-solder-paste-service — Medium & Low Temperature Solder Paste Service | JLCPCB · updated 2026-09-09
[33] https://jlcpcb.com/help/article/x-ray-inspection-report-interpretation-guide — X-Ray Inspection Report Interpretation Guide · updated 2026-09-09
