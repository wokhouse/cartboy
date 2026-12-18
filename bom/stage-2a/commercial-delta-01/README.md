# 2a step 3 · commercial comparison

[Reference evidence](../kutou04-reference/README.md) · [all substitutions](commercial-delta.csv) · [requirements crosswalk](coverage.csv) · [core](../core-01/README.md) · [interfaces](../interfaces-01/README.md) · [acceptance](../acceptance-01/README.md)

Keep the nine proposed parts for operating-envelope review. No extra silicon selected. Five direct role substitutions, one output topology change, one LED combined and two presumed protection roles allocated to an external pack, plus three new roles. Equal package counts do not establish equivalent functionality. No evidence of the actual commercial chip identities, safety parity or savings. No credit for unobserved protection. Assume SMD reflow for the sensor only at design stage.

Decisions: one MCU owns ordinary sequencing, deliberate preheat/cancel, settings, lock and game telemetry. Do not fit peer electronics. Keep one indicator subject to power-state visibility, not a separate status LED by default. No duplicate pack ICs without a demonstrated gap. A protected pouch is not a substitute for output or charge safety. The independent stop is still unallocated. Cartridge presence/load validity is an additional behavior to test, not proven by the ADC or by a missing output. No gain from counting it as a separate chip now.

USD 0.6906 reconstructed vs 6.2183 proposed non-passives at five units, delta 5.5277. Equal exclusions: external hardware, passives, losses, assembly, testing and fees. Difference excludes off-board pack protection cost. Combined 28 reference placements include 19 support parts, not complete. Twelve functional rows remain open; that is not twelve additional parts. No qualification, ordering or test permission.

Step 4 inputs: define representative loaded range over supply and losses, available power states, temperature boundaries, allowable deviations and refusal, independent stop and recovery criteria. First address the confirmed direct pack-temperature mismatch and unknown loaded output range. Reopen a selection only on a specific failed requirement. Run `python3 -B check.py` here to reconstruct both tables from archived sources.
