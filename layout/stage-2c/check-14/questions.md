# Pocket 2c.14 · assembly questions · draft only

**Not sent.** Resolve internal layout decisions first. If any lands change, regenerate the overlay, paste, positions and review before sharing a minimal job. Do not infer permission to upload, place an order or approve an engineering change.

## For JLCPCB, with the matching placement preview and switch detail

1. **SW1 / C221841, PCM12SMTR.** Please mark the actual terminal and four retaining-foot outlines relative to both pegs on our land pattern. The inside gap between transverse rows is 1.41 mm on the PCB and 1.13 mm on C&K page 2. Are all four feet adequately supported? Please confirm two Ø0.90 finished holes on 3.00 centers, three terminals on the inboard side and the actuator pointing out to the right. Pin 1 is the isolated lower contact. Up closes 2–3. Do not rotate by eye or edit the lands without approval.
2. **SW2–11.** Please confirm the two-terminal, no-boss B3U versions. SW8 and SW9 (`C963349`) point out to the left; pressing inward closes each pair. All others (`C231329`) press normal to the board. Can you keep the actuators free of wash, glue, panel tabs and tooling? Confirm both reflow exposures for first-side parts.
3. **Placement proof, face by face.** Please mark pin 1 for U1, Y1, U2–U5, U7, U101, U103–106, U117, D1, D101, Q1 and Q101. Front L1 winding dot down on pad 1. Rear L102 ends left/right. D101 pin 1 upper right, U104 pin 1 upper left in the rear view. J2 cable enters from below, contacts toward PCB. No unapproved alternates or automated land substitutions.
4. **Stencil and solder mask.** Please return a paste/mask overlay for U1/U2, U3 (MAX98357AETE+T, T1633+4, drawing 90-0031 C), U101, U105, U106, the pressure ring, four 1210 capacitors and RN111. Confirm if the exact narrow openings, stencil web, registration and heat-pad coverage are supported; identify any proposed changes before preparing a stencil. Include criteria for inspection of hidden joints.
5. **J4 / C165948.** The Type-C mouth projects about 0.50 mm past the edge. Four shield stakes stop nominally 0.59 mm inside the PCB; the slots have no paste openings. How will these be soldered and inspected? Confirm the post and finished-hole tolerance combination and retention method.
6. **U104 / C49230424.** Please resolve the wave-solder classification versus surface lands, reel identity, pickup away from both ports, pin 1, double-sided process and ring wetting around the Ø0.50 unplated bore. No solder, adhesive or wash in the pressure path. Confirm the segmented stencil and clearance to the bore.
7. **Panel and preview.** Please mark the panel rails, tabs, fiducials, edge/overhang exceptions and any order code on both faces of the 34.50 × 56.50 mm board. Keep all slots, mount seats, controls, light path, contacts and openings clear. Please confirm the selected R9/R10 line is C25100, 27 Ω, not C25099.

## Separate maker or sample checks

- C&K: foot-to-peg datum, tolerances and low-current operation. Omron: contact reliability below rated resistive current and side plunger travel.
- YTL: page 3 grounds TM and page 4 requires open. Confirm actual order/reel suffix, pin-1 connection, pressure reference, sealing and clean/reflow limits. TDK: confirm L101 application suitability.
- EastRising / Hong Cheng: [existing measurement questions](../check-10/questions.md). Measure the loose, untrimmed shoulder, tip, stiffener, entry and full latch stroke. Do not size the opening from the contact span alone.
- Verify the keyed battery harness by cavities and actual continuity, not wire color. Leave the cell and heater disconnected. Do not treat a vendor response as a powered-test release.
