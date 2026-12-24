# 2c.35 | Catalog-only assembly and charge screen

Owner: parent, local work only. No upload or supplier contact. Retain the original header, selected sensor, load conditions, red/white artwork, geometry and protection functions. Use only stocked items and catalog terminations. Do not place orders or make unverified part substitutions. Controls: .33 electrical reference, separate .34 routing experiment. Both replays must work and the release commands must reject. No promotion of the .34 route.

## Basis before CAD

On the .33 reference, R17 is 1.05 MΩ and R18 is 187 kΩ. Both the populated schematic and board carry the stale 3.211 V U2 nominal description even though the actual ratio implies 3.307 V at a 500 mV reference. That would mislead a shop doing inspection. Correct only the description and purpose in the native project and corresponding parts register. Verify equality outside those exact fields, the placement table, electrical and DRC checks, refill and all numbered net groups. Do not try to correct an overvoltage by changing text. A separate rail or new panel interface requires a new design review. This is the first local .35 CAD change, after the reference replays. No design envelope adjustment, custom cables or alternate battery credited.

## Controller study

The original 680–925 mV preflight fails the nominal matrix and the pin-fault tests. Test an actual ratio reading by the existing guard plus a client plausibility test. A driven-pin read must detect lost drive. During charging, compare the floated probe against the buffered sensor. Do not weaken active temperature, source, arm, request, stop, dirty-state or lease checks. Evaluate both orientations, display and connector blockers, a detached or faulty sensor and the limits of shared sensing. No flashable image. A simulation result does not qualify temperature protection or support a new battery.
