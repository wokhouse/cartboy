# CARTBOY 39R | pre-order review

24 December 2026 PT · **HOLD** on five unpowered, two-sided JLCPCB Standard prototypes. No PCB changes, supplier disclosure, upload or hardware test.

**Do one local routing pass before paying.** The shared display and card clock contains a 0.040 mm slot between branches of the same signal. This does not short two different nets. It does contradict the published spacing screen.[3]

Prioritize the clock and small copper gaps, then C113 and access for programming. Do not change the three-controller architecture for a smaller parts count. Keep the earlier [electrical and factory holds](../check-36/gates.csv), except that [39R lettering](../check-39/README.md) supersedes the old nominal-size findings. The display voltage exception remains a prototype-review exception only.

![Clock gap, status vias and charger joints](results/copper.png)

Coordinates are mm from the top left in front view, even on the rear. Images show designed copper, not physical joints. The charger annotation gives the paste opening separation. Orange and green in that panel are different nets.

## What I checked

I used Michael W.'s 14 questions, via the full FxTwitter article, as prompts rather than factory rules.[1][2]

I ran the 2c.36 electrical and 2c.39 artwork replays, plus new checks on a separate 39R copy. The six copper layers, mask, paste, profile and both drill sets matched 2c.36 after removing output date and project headers. KiCad 10.0.6 reported no violations, unconnected items, schematic differences or ignored checks. This includes the nine schematic sheets and a refill check. Neither release gate passed: both returned their explicit hold, exit 2.

The independent plot check matched 4,154 Gerber track records and 487 via flashes per layer to the saved layout. The project reader joined drilled copper from the matching SVG and Excellon exports. Its 644 numbered lands represent 631 terminals on 151 nets, with no split or merged groups. I tested the reader with a missing PG via connection and a simulated short between SYS and PACK. It found exactly the intended faults. No fault was present in the original copper.

## 1. Can any chips share a package?

[Device inventory, purpose, face, placement angle and dated stock](results/devices.csv). Sixteen U-designators, including the pressure sensor. No like-for-like combination established, so no substitution price or claimed saving. Counts are from the Dec 23 supplier snapshot, not a reservation.

- U1 runs the game. U103 handles normal control. U118 can cut power independently. Merging U103 with U118 would remove that independence.
- U119 disconnects the charger input. U120 isolates the load converter. These switch different supplies and need separate commands. U120 pin 6 may float per TI, and it does.[10][14]
- U5 already contains two comparators. U117 switches four measurements. U7 moves data between independently supplied logic domains. Its pin 6 follows the game rail and pins 3/7 use different supplies, consistent with TXU0202 table 6-1, p. 4.[13]

## 2. Can we probe the board?

[All 17 test pads, expected function, nearest dedicated ground and coordinates](results/probes.csv). All are on the front. Arrange access before the display and controls cover the fixture area. TP108 is 30.56 mm from TP101, its nearest dedicated ground. TP109 is 28.74 mm away. The nearby ground vias are tented. First try a fixture contact on exposed ground, not the solder mask. If the fixture cannot reach one reliably, add a local ground beside the pair.

- No dedicated test pad for the 1.1 V core, PACK, SYS, charger input or isolated converter input. Candidate points are C5.1, C112.1, C111.1, C110.1 and C101.1, respectively. None is a verified fixture seat.
- Include `PG`, `ISO`, `FEED` and actual output voltage in the bring-up plan. Do not infer a working rail from a command or the PG bit. No zero-ohm supply links are fitted.

## 3. Can all three controllers recover?

| Processor | Initial programming / recovery | Limit |
|---|---|---|
| U1 RP2354A | TP3/4 serial-wire debug, TP1/2 ground/reference. SW10 or TP6 selects USB boot at reset, SW11 or TP5 resets. | R3 connects the strap to U1.60, QSPI_SS / BOOTSEL, PDF p. 1334.[12] USB also needs the U4 data path. |
| U103 CH32X035G8R6 | TP103/104 to pins 28/1, TP105 reset to pin 8, TP101/102 ground/reference. | BOOT is at RN102.1, not SW10. No demonstrated recovery over the game USB path. |
| U118 ATtiny1616 | TP108 to pin 19 for UPDI, TP109 for VG sense. | Do not inject power at the probe. Preserve programming access and verify fuse settings before closing the case. |

These are the electrical paths, not a successful flash. Test initial load and failed-update recovery on each device separately before relying on closed-case service.

## 4. Which footprints should stay empty?

The placement export contains 142 fitted parts (81 front, 61 rear). The 20 unplaced sites are service and lead contacts: 17 probes, J103 and P101/P102. They carry no paste. None is an optional tuning footprint. Do not add speculative capacitance or snubbers until a measured ringing or stability problem identifies the node and required value.

## 5. Can the factory make it?

| Feature | Measured | Published screen | Result |
|---|---:|---:|---|
| Track width / different-net track and via gap | 0.110 / 0.11045 | 0.09 / 0.09 multilayer, 1 oz [3] | Pass for these objects, not a pad or pour waiver |
| Same-net tracks, `BUS_SCK` | 0.040 | 0.25 [3] | Revise or get a written exception |
| Smallest via drill / land | 0.15 / 0.45 | 0.15 / 0.25 [3] | Drill at limit |
| Via bore to via bore | 0.311 | 0.20 [3] | Nominal pass |
| J4 plated slots | 2 × 0.60 × 1.40 and 2 × 0.60 × 1.70 | 0.35 multilayer or 0.50 general, length at least twice width [3][5] | All four meet both readings |
| Display slot width | 1.80 | 1.00 nonplated [3] | Does not prove ribbon fit |
| Copper to routed exterior / slot | 0.5005 / 0.5005 | 0.20 [3] | Nominal pass, little reserve on project 0.50 rule |
| Narrow pad ends | 107 numbered lands under 0.25 | 0.25 × 0.25 general [3] | Require package-specific acceptance, not blanket widening |

[Pair-level measurements](results/gaps.csv) use T for track and V for via. The screen checks the middle of the shortest gap, or the middle of the common span for parallel traces. It rejects gaps occupied by other copper or a drill. It found **11 track pairs** below 0.25 mm. They are not 11 independent defects. Bends can contribute more than once. The table also retains 9 track/via and 39 via/via candidates for inspection. The same-net **track** rule does not automatically apply to via rings.[3]

- In3.Cu at (9.000, 9.200): copper ends at x = 8.980 and resumes at 9.020. The two vertical centerlines overlap in projection for 1.60 mm. The actual open length is shorter at the bends. Reroute the fork as a single trunk with distinct branches. Preserve R6.2, J2.6 and J5.5.
- In3.Cu at (13.225, 25.150): `TS_BUF` also has a 0.090 mm gap. Check this route between U121, U117 and U118. Review the other track pairs in the CSV alongside it.
- `STAT2`: only 0.01098 mm between two 0.45 mm via lands at (23.50, 32.55) and (23.85, 32.25). This pair appears on six layers. The holes themselves clear. Do not treat a same-net merge as a cross-net short. Inspect `ARM` and `GATE` track-to-via gaps too.
- U104 still has a wave-soldering designation on the JLCPCB page despite the surface lands.[6] Require an approved process, port seal and lot orientation. The pin-1 question to YTL is separate. Keep the current 0.50 mm nonplated bore and segmented paste provisional.
- J4 slot proportions pass, but the peg pair and recessed joints remain open. [Existing tolerance check](../study-35/reports/03-fit.md): 5.88 mm pitch versus 5.78 mm, with Ø0.55 posts and Ø0.60 holes, misses by 0.05 mm. This is a tolerance case, not a measured lot. Also verify the loose, untrimmed display tail before committing copper.

## 6. Can the assembler see the orientation?

[Placement checks](results/devices.csv) and [silk key](../check-39/results/key.csv). All 142 native angles, origins and sides matched the local placement export. The artwork check located 28 unique pin-one dots. J102 uses polarity signs. U104 has no verified pin-one dot. Use a keyed assembly detail for that asymmetric ring and contact row without marking the air seal. Verify the actual battery lead before connection.

Prioritize D102 common cathode, U105 charging, U118 supervisor, U104 pressure port and the battery over indicators. JLCPCB's library rotations, actual reels and production preview remain unchecked. The print check passed 1.00 mm nominal text and 0.15 mm pen. The smallest gap between characters was 0.0329 mm, so print spread still matters.

## 7. Which parts sit near an edge?

[All 18 bodies and their functions](results/edge.csv) sit inside JLCPCB's published 2.5 mm setback.[4] Four overhang: SW1, SW8, SW9 and J4. The other externally constrained sites include J5, SW10, SW11 and D101. Ask for rail and tab positions, not a global waiver. J102 has only 0.04 mm nominal body clearance. Review its support and the plug sweep before accepting assembly.

C113 is the only ceramic capacitor in that band. Its long axis runs parallel to the top edge, which is the better orientation for board separation.[2] Keep depanel tabs away from it. Evaluate an inward shift together with its power loop. RN1, RN2, Q103, U117, R121, R122, R20 and R124 have no external mating requirement. Move them only if the panel plan demands it and the new routing passes.

## 8. Will solder heat unevenly?

All six pours use solid connections. [Ground contact screen](results/ground-land.csv): 157 of 158 numbered surface ground lands overlapped a ground pour directly. U1.47 uses a local path rather than a direct pour. Do not merge its switching return with the U1.61 check. Keep the power paths and exposed thermal pads solid unless a specific assembly problem requires a change.

[89 two-terminal resistor and capacitor comparisons](results/heating.csv) rank the difference in same-net copper fraction in a 0.30 mm band outside each land box. C107, C2, C111 and C8 have the largest differences. C107 is about 10% versus 100%. This is a screening metric, not a prediction of a lifted end. Inspect paste balance and the first samples. The separate J4 shell joints need solder-fill review.

## 9. How local is the bypass network?

[47 supply and reservoir capacitors](results/bypass.csv), sorted by sum of straight pad-center distances, with a return target and nearest ground via. C1/C2 are crystal loads, C104 is feedback, C108 is reset and C116 is delay. A shared bank has nominated targets, not proof of exclusive ownership. Columns marked window show the smallest tested expansion around the two pad centers that contains a connected copper path. The distances are not routed loop lengths or inductance.

C113.1 to U106.5 is 5.645 mm and C113.2 to U106.3 is 5.799 mm. Both connect on the rear. TI calls for close VIN/PGND placement, without specifying a numeric limit (SLVS696D, pp. 3, 12, 17).[7] Prioritize this before moving the farther members of a shared bank. U2 has C21–C23, each 22 µF nominal, as in SLVS916I p. 15.[8] The C22 supply chord is 2.285 mm versus C23's 5.584 mm. These checks do not establish effective capacitance under bias.

## 10. What do the screws touch?

[All eight face checks](results/mounts.csv) use the [trial hardware](../check-12/README.md), not a generic washer. Four Ø3.40 holes on 29 × 51 centers. Ø5.50 low heads in front, Ø5.30 insulating spacers behind, no washer. With a 0.20 mm radial offset, minimum copper clearance is +0.088 mm front and +0.188 mm rear. This consumes nominal shank play, not all manufacturing tolerances. A washer, larger head or flush boss needs a new check. No case-fit approval.

## 11. What routing remains from earlier attempts?

[12 collinear overlaps](results/overlap.csv), including two coincident `SYS_3V3` centerlines with different widths. No exact equal-width duplicate. [Six short strokes](results/in-drill.csv) fall wholly inside drill voids. No via lacked apparent attachment on at least two layers in the local screen. These observations do not prove every branch is necessary. Keep intentionally redundant power paths. Compare actual metal before deleting anything.

## 12. What could cause interference?

[Return coverage](results/returns.csv) and [nearest ground vias](results/transfers.csv). All eight outer USB sections retained full-width backing with 0.05 mm ground erosion, excluding their own transitions. The USB_N and USB_P transitions sit 3.204 and 2.232 mm from the nearest ground via. D1 and R9/R10 are present, but neither impedance nor emissions have been measured.

- Check the switched rails and cable currents first. The summed switch-node metal areas are 2.465 mm² on CORE_LX, 4.821 each on SW_A/B, 11.449 on LX1, 9.818 on LX2 and 1.745 on SW. These are not measured current-loop areas.
- Check the display/card bus and speaker cable in the assembled product. `PCM_DATA` lacks direct projected ground for 1.506 mm on In3 and 0.205 mm on the rear outside 0.65 mm via neighborhoods. `BUS_ADC`, `INHIBIT` and `TS` also cross reference gaps. The inner routing layers are 0.1088 mm apart, versus 0.55 mm to the respective reference planes. Projection alone cannot establish coupling or compliance.
- Only 11 ground vias lie within 2.5 mm of the perimeter. The longest interval along the outline is 71.67 mm with this screen, versus 31.77 mm at a 5 mm cutoff. This is not a 72 mm break in a plane. Do not copy the article's via count. Verify cable noise, switching transients and emissions on hardware under a separate controlled plan.

## 13. Which rules changed?

[All nets](results/rules.csv). No change in `.kicad_pro` or `.kicad_dru` between .32, .33, .35 and .36–.39. Compared with .25, the default clearance and minimum trace width went from 0.16 to 0.11 mm, minimum via diameter from 0.60 to 0.45 mm and minimum drill from 0.30 to 0.15 mm. The routing uses 1,960 narrower segments on 45 nets and 206 smaller vias on 48 nets. One default class covers the board. A new pad-to-pad override preserves 0.16 mm. The existing 0.23 mm J4 locator exception remains inside a 0.25 mm general hole rule.

Old rules produced 1,096 reported violations on unchanged 39R. The report counts are not exhaustive, so use the physical inventory for quantities. The project text floors are still 0.80/0.12 mm. Keep the stricter independent artwork test. No rules changed in this review.

## 14. What did the fresh reviewer find?

A [separate review session](independent.md) checked selected paths without the previous check reports. It used the same model, not a second model. Its citation numbers are local to that report. I repeated both fault controls on the actual plotted geometry.

**Charger inspection before accepting assembly.** U105.1 SYS and U105.2 BAT have 0.200 mm between mask openings and between paste openings. No short exists in the design. Adding one bridge in memory joined exactly SYS and PACK. With valid input, a bridge could bypass the charger’s battery switch even when charging is disabled. U119 remains upstream and is not bypassed.[9][14] At 5 V input, TI lists typical SYS at 4.5 V for this setting. R111 selects 4.1 V for BAT (SLUSF65B pp. 4, 7, 10, 16).[9] Those are normal setpoints, not a prediction of battery fault voltage. Require an inspection method that can distinguish these two joints before committing to the assembled job. Validate input removal separately before battery use.

**Power-good indication before powered use.** U120 can remove the supply to U101 and discharge its input rail (SLVSBJ0F pp. 4, 17).[10] TI specifies a high-impedance PG output in regulation and below 0.7 V input (SLVSEF9I p. 10, table 7-1).[11] The U103.16 pull-up can therefore produce a high reading in either state. Removing the single PG barrel at (25.55, 41.80) also split PG in two, with no other net affected. Never use static PG high as sole proof of output voltage or shutdown. Require an independent observation and a valid transition. No running firmware failure was established.

## Replay and limits

Run `bash layout/stage-2c/review-39-preflight/results/replay.sh` from the checkout. It uses the pinned projects and project Python environments. It works in disposable scratch and compares the measured CSVs. Its first DRC uses the old rules as a negative control. See [log](results/replay.log), [source hashes](evidence.txt) and [published gate list](../check-36/gates.csv). This is a screening review, not full supplier-library, waveform, assembly, firmware or mechanical qualification. Do not use these tables as order files.

## Sources

[1] https://x.com/michaelskywal/status/2136121216729510228?s=46 — Michael W. · 14 things to ask your AI agent before you order the PCB
[2] https://api.fxtwitter.com/michaelskywal/status/2136121216729510228 — FxTwitter · full article text
[3] https://jlcpcb.com/capabilities — PCB Manufacturing & Assembly Capabilities - JLCPCB
[4] https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service — Terms and Conditions of JLCPCB Assembly Service
[5] https://jlcpcb.com/help/article/instructions-for-ordering — Step-by-Step Ordering Guide | JLCPCB PCB Manufacturing
[6] https://jlcpcb.com/partdetail/YTL-YLLCGQ_01_2718DA1/C49230424 — YLLCGQ-01-2718-DA1
[7] https://www.ti.com/lit/ds/symlink/tps63031.pdf
[8] https://www.ti.com/lit/ds/symlink/tps63020.pdf
[9] https://www.ti.com/lit/ds/symlink/bq25185.pdf
[10] https://www.ti.com/lit/ds/symlink/tps22965.pdf
[11] https://www.ti.com/lit/ds/symlink/tps62826.pdf
[12] https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf
[13] https://www.ti.com/lit/ds/symlink/txu0202.pdf
[14] https://www.ti.com/lit/ds/symlink/tps22919.pdf