# 1s component search · 2026-12-18 pt

research only. no purchase or build authorization. keep heater and cell disconnected. catalog snapshots are not reservations. archived reports and selected tables only; scratch scripts, supplier documents and local evidence links in individual reports are not bundled. `sha256sum -c SHA256SUMS` verifies copied reports and tables.

**169 allocated, 120 target, 49 net cuts needed. zero unconditional removals.** 42 gross logic/timing candidates leave 127 before adding back command drivers and protection. no lean or hardware equivalence assumed. do not sum conditional savings across reports. [positions](audit/positions.csv) · [scenarios](audit/scenarios.csv) · [audit](audit/findings.md)

- [controller](mcu/findings.md): keep CH32X035G8R6 for comparison. verify reset configuration and clock dependencies.
- [power](power/findings.md): read [correction](power/verification.md) first. at most one conditional saving including pull-up.
- [regulator](regulator/findings.md): TPSM82864AA0SRDJR is a study candidate only. independent selected-level checks and loss of regulation still open.
- [thermal](thermal/findings.md): three board sites do not establish pouch temperature.
- [puff switch](sensor/findings.md): JLC process unresolved. retain the signal-output approach as the reference.
- [timeout](safety/findings.md): no equivalent replacement proved; retained restart authorization unresolved.
- [breaker](switch/findings.md): fast-trip retry is not retained shutdown.

next comparison: a new controller architecture rather than more one-for-one substitutions. require a reference-by-reference replacement list including supports, independent physical shutdown and startup/fault tests before counting savings. no design files changed.
