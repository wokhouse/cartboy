# rearm-06 · stop the load on the original deadline

Disconnected design comparison only. No battery, heater, powered test, layout transfer, procurement or release. The control is [05b](../rearm-05/README.md) at `3c5a7f1`. The [last routed board](../../../layout/stage-2a/route-03/README.md) is not an implementation of either circuit.

## Observable tests first

Run `python3 -B challenge.py 05b` here. Require six specific failures, not just a nonzero exit. Repeat `python3 -B challenge.py` without the argument on the candidate. Compare regulator enable / series command, cumulative **main** timer starts and voltage across the same 1.4 Ω inert load. A valid low draw and a fresh draw must each exceed 2 V. Less than 1 mV is a numerical check, not a safety limit.

- Inject false rest while running. One live command can hide an extension. Repeat just after expiry, before the old lead filter reacts. No restart under held pressure and request, including on repair.
- Suppress the first grant until the 1 ms sample and restore. Deny a late start even before the voltage detector responds. Test a shorter delay separately; identify the physical observation defining the boundary.
- Interrupt a settled run at the contact, regulator supply and enable separately. Hold through the 1 ms sample for the latter two. Require loss of current and no return before fresh idle. Repeat inside the startup allowance and before capture as *different* cases.
- Keep the 3 and 7 ms frozen-package pressure gaps, each electrical port veto, local versus shared reset, a failed-on series path, forced clock and enable, held demand, retry and fresh draw. Test another deadline with the primary timing package stuck active. Test both causal orders at a reset edge. Do not infer a time bound from an event count.
- During charging distinguish demand, eligibility, feed, actual enable and signed cell current. Compare priming, adapter, missing and overlapping bias at both temperature boundaries. Preserve the separate no-charge host and caller tests. No preheat on this hardware.

Reconcile every change to numbered pins and one inventory, with supported cost, the observation plan and a separate release decision. Keep manual evidence and simulated results distinct. Record unmet requirements even when a regression correctly reproduces one.
