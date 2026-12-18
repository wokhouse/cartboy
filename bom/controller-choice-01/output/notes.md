# output · identical for both controllers

carry stage 1s unchanged as a counting reference: 103 positions including held U6, L2 and U8. $10.5787 per board at archived five-board unit prices (stage-1-r1/core-bom.csv, dec 17 2026 pt, exact code and part match; no tier refresh, fees or live stock check). not a complete cost or a qualified circuit.

component-screen-01/audit/positions.csv supplies quantities. count mixed gates U19/U20/U23/U24 and their bypasses here only. common owns charge-only U25/C39, cable detection including R44, and thermal sensing. controller lane owns reset supervision U17/C29/R40. retain both draw timers, release and renewal logic. R19/R45 reserve positions only; bench pull-downs do not establish valid operating status.

## unresolved protections · unknown additions, no savings

component-screen-01/{regulator,switch,safety}/findings.md: U15 checks absolute limits, not requested intensity. dropout and incorrect selection can escape detection. U8 can retry a severe short and miss downstream faults. converter enable cannot interrupt a shorted switch. retained fault shutdown and residual energy remain unproved. eight prohibited restart cases still reassert both commands in the model.

commercial-510-01/product-decisions.md requires deliberate cancellable timed preheat; the draw-only reference does not provide it. neither mode may bypass physical cable, lock or temperature vetoes. require fresh authorization after stops, not automatic restart. gap rows are functions, not necessarily distinct packages. no controller advantage here.
