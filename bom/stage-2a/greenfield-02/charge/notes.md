4 — hold F1. require finished-pack fault current range, protector timing/reclose, pulse duty, aged sag, temperature, wire/crimp/header/trace limits versus DC breaking capacity, clearing I²t and endurance. only pack-side protection covers upstream shorts. check charger-fed faults separately.

5 — retain 130k (4.1 V, not 4.2; +0.5% gives 4.1205 V), 680 Ω (441 mA nominal; 490.2 mA screen at 5 V with −1% resistor, +10% accuracy). require pack acceptance including precharge, termination, temperature and restart.

thermal owns TS/MR and vetoes; USB owns surge/source grant (B ≤5.5 V; reconcile input capacitance/inrush and parallel draw); fault 11 owns retained veto. no replacements. codes archived; stock unknown. verify switch assembly.

both grants require independent valid source, thermal and charge checks plus retained clearance. deny unknowns. prove pre-B startup without SYS, bias/leakage through ramps and shared return failures. welded B: A releases CE_N high. grounded CE_N: B opens. 4.7 µF at 5 V stores 58.75 µJ nominal. require signed cell-current traces including detection pulses, discharge, backfeed and dead-pack start. capture before retry: CE/input cycling clears charger timer. severe lockout survives power loss until local service. no release.
