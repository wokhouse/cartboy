# 2a · function-first draft 01

One standalone validation board. [Product decisions](../../commercial-510-01/product-decisions.md) and [requirements](../requirements-01/matrix.csv) govern. [BOM](bom.csv) is a partial allocation, not an order list, schematic, proof of safety or total cost. `basis` identifies lane / role in [prior evidence](../screen-01/register.csv) for reused parts. No fresh stock check. Only the controller is chosen; exact support, values and quantities need circuit review.

72 proposed board positions: 1 selected, 51 candidates, 20 held. 12 open functional rows are unpriced and uncounted, not single components. Pads and external parts are outside the board total. Compare to 100 known standalone positions: 8 cable detector, 6 pouch monitor, 6 charge/fuse, 8 shutdown positions now unallocated. None is a verified saving. Peer hardware deferred, not a like-for-like reduction. No separate logic board.

- Keep firmware policy on WCH, local test controls, bare service pads, regulated presets and logic-output puff switch. Resolve sensor reflow mismatch before placement. No game electronics; reserve future serial pins. No programmer power output to target.
- USB: require vacancy with dead cable and through withdrawal. No predetermined switch count. Thermal: retain three local board references and separate pouch coverage. Do not assume TS alone covers pouch or that a second sensor exists.
- Charge: verify independent interruption at cell with failed enable. Do not freeze a two-switch implementation. Level: retain independent check until alternate safety bound covers all wrong levels and preheat; performance still requires agreement or refusal.
- Fault: require maintained timeout and actual physical disconnect without automatic retry; severe fault survives power loss until local service. No predetermined memory device. No shared claim of safety from the controller watchdog.

Resolve open blocks and their support before quoting a total. Validate dependencies, pin allocation and factory process before layout. No battery, heater, order or energization approval.
