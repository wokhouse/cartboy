# ILEVA FCC01 · 1.0 ml

use this model instead of `R1-081` for [design checks](../../bom/stage-2a/prepcb-01/calculations.md), not procurement.

ILEVA lists the FCC01 with a 510 thread and a ceramic coil [1]. the 1.0 ml version measures 10.5 mm across and 61.9 mm long [1].

the coil specification is 1.4 Ω ± 0.1 Ω [1][2]. that gives a **1.3–1.5 Ω** range for the initial load check [1].

the maker recommends **2.0–4.0 V** [1][2]. the table does not specify a continuous duty rating or allowable contact force [1]. do not treat the published range as approved board settings.

ILEVA treats the cartridge, connector and air inlet as one pressure path [2]. the thread alone cannot establish draw compatibility [2]. check spring force against the cartridge limit before mating. check pressure transfer with heater power disconnected.

[table snapshot](reference.json) · [evidence](sources.json)

## Sources

[1] https://www.ilevavape.com/product/full-ceramic-510-cartridge — ILEVA FCC01 specifications
[2] https://www.ilevavape.com/510-cartridge-compatibility-guide — ILEVA 510 compatibility guide