# 07 · charge stop after a real start

**Disconnected only.** No release, layout, ordering or power. Keep [06](../rearm-06/README.md) as the fixed load and charge control. From this folder `python3 -B charge_control.py 06` must report negative cell current at exactly `weld_veto, weld_held, ce_retry, warm`. The ordinary `charge_control.py` run must pass without removing the valid starts. Positive cell current means net discharge.

1. With the feed switch failed on, establish active charging. Demand a hot stop without changing the request, enable or grant. Observe both sides of the feed, `CE_N` and cell current. Remove the temperature fault with all commands still held. Require the stop to persist.
2. Independently ground `CE_N`. After an admitted charge, impose cold, restore the sensor, then cycle only the grant clock while the request stays high. Require the feed to remain off. Distinguish a full request reset, a logic reset and service. No credit for a persistent lock from a volatile latch.
3. Open the adapter bias clamp, retain prime, apply 36.5 µA. Test entry at 36 °C, then demand at 45 °C. A denial before charge is a refused entry, not an interruption. Test loss of the added sink separately.
4. Test a clock before eligibility, enable before grant and both edges together. Reconcile every new package and added load. Do not assume a shared clock or open drain is independent of itself. Keep all load and pressure tests, including the failures, and no physical charge authorization in the validation host.

Cost boundary: the trial adds one dual latch with bypass, two switches and an off bias. On 06 archived tiers, 109 total placements and $14.01994 pooled per board at five. No more load gates in this change. Reject the circuit for release if first pulses, loss of control power or stale retry remain unresolved.
