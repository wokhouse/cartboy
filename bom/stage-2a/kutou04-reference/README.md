# KUTOU04 Mini → 2a | non-passive reference, 2026-12-18 PT

[Seller listing](https://www.tindie.com/products/kutoubee/diy-510-battery-controller-board-28-176mm/) · [photo sources](../commercial-evidence/README.md) · [annotated map](map.png) · [reference.csv](reference.csv). Not production files. The kit need not be the same revision. No original part numbers verified. Blank firmware is not a working controller.

One proxy per visible non-passive position. Include connector, LEDs and switch; exclude resistor-like U6 (R033 marking), R/C sites, pads, external harness, cell and socket. Do not infer that a shunt establishes an independent current trip. U4 has four visible contacts per edge and SWD/SWC, NRST, VTREF and serial pads nearby on the reverse; a small MCU is plausible. U1 near USB, Q1 near output, U10 and Q4 near battery support the proposed roles, not pinout, power rating, or threshold matches. No separate inductor obvious; DC versus pulsed output unresolved. Photos cannot establish internal sensors or lockouts.

Run `python3 -B check.py` to recheck the 27 archived search/detail/page files and regenerate CSV. $0.6906 per set at five boards, not landed cost. Excludes losses, minimums, setup, stencil, both-side assembly, passives, PCB, testing and programming. Both faces populated: check actual service for two-sided placement; individual listing eligibility is not board acceptance. No supplier contact or hardware validation.

## 2a differences, not additions to be blindly stacked

- Keep CH32X035G8R6 instead of the proxy MCU; use serial pads for eventual game interface. Button and feedback already have equivalents. No game hardware. Independent debug recovery still to validate.
- No visible draw input confirmed. Need qualified sensor, dry pressure coupling, release/fault behavior and assembly confirmation. C49230424 remains held. No evidence of preheat cancellation, exclusive draw or lock persistence.
- Replace the assumed basic charger and protection architecture with qualified management for the selected protected pouch and temperature lead. Establish logic supply, physical plug detection including dead cable, independent charge stop and coverage of all thermal areas. Do not duplicate a pack protector without assessing it.
- Seller describes two voltage levels plus full output. Do not assume three calibrated levels, verified output or low-cell refusal. Keep the 2a regulated reference until measured equivalence. A single presumed output switch is not proof of independent timeout, interruption, no retry or severe-fault retention. Do not infer any of those from protection advertising.
- Compare against [outcome matrix](../requirements-01/README.md), not full placement counts. No 2a BOM edits, ordering, schematic or release.
