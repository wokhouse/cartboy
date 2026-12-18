**12 · hold.** prefer pin 2 GATE directly into one ordinary CH32X035G8R6 input, internal pulls disabled; 100 nF across pins 3–4 on V33.[4]

at 3.3 V, require low ≤0.7 V and high ≥1.8 V (table 3-13).[5]
nominal 10 kΩ receiver pulldown: open source with +2 µA input leakage alone gives 20 mV; high needs 182 µA at threshold, before tolerances/probe loading. conditional on active-high. require guaranteed polarity, drive topology, loaded levels, leakage, edges, startup and brownout behavior.[1]

stuck high mimics intent; loss/restoration can fake release. deny unknowns; boot locked, unlock at idle, require fresh draw. draw cancels preheat without handoff. FAULT owns independent maintained cutoff; 12 s is typical, not release evidence.[1][2][4]

future isolated, heater-disconnected FCC01 test: correlate signed pressure, high-impedance TP_GATE, supply, commands and dummy current through hold/retry, release, blockage, leaks, reset and opens. exclude probe backfeed.[1][2]

separate assembly hold: archived wave/manual conflicts with reflow. require factory machine placement, reel confirmation, port-safe pickup, stencil/profile and pin 1 TM resolution (p.3 grounded, p.4 open).[1][3][4]

## Sources

[1] ../../../../../projects/gameyboy-cart/bom/component-screen-01/sensor/findings.md
[2] ../../../../../projects/gameyboy-cart/bom/architecture-02/README.md
[3] ../../../../../projects/gameyboy-cart/bom/stage-2a/screen-01/catalog/notes.md
[4] https://file.icallin.com/static/lcsc/documents/2026-01-22/fa2eb09bb983524a9b942efd66802ecb.pdf
[5] https://file.wch.cn/download/file?id=443
