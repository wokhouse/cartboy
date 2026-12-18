# controller selection · 2026-12-18

recommend B, CH32X035G8R6 / C49118551. not a build release. keep independent physical shutdown. no native USB data needed for this comparison. verify reset option and recovery before layout. two spare pins in provisional mapping; no hardware test.

[Comparison pricing](sourcing/notes.md) · [tool access](tools/notes.md) · [chipsea](A/notes.md) · [wch](B/notes.md) · [common](common/notes.md) · [output](output/notes.md)

Count U19/C33 only once: 62 common + 103 output − 2 overlaps = 163. Controller-local rows: A 2 provisional ($0.3293), B 4 ($0.5623). Neither list is complete. B's 167 positions omit the earlier R1 and F1 allocations, not two demonstrated savings. Unknown rows are not zero. The inherited 1s output reference is a comparison control only, not the redesigned architecture. Use the product decisions in ../commercial-510-01/product-decisions.md. Compare surrounding circuits from requirements, not the inherited placement count. Supplier snapshots are dated and unreserved; body dimensions are not PCB footprint area.
