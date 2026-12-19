# rearm-05 · the request pin must supply the edge

**disconnected circuit study.** keep the cell and heater disconnected. the [04 control](../rearm-04/review.md) and the earlier board stay intact. no layout, order or physical test.

## test before changing the circuit

use the same 1.4 Ω inert load at the low setting. read the two commands at `U1.1/U7.3` in that order. start with a clear port and both inputs low. raise pressure, then raise the controller request. require `11`, one timer start and more than 2 V across the simulated load. use 1 mV as a numerical off check, not a safe voltage or energy limit.

| probe | [04 result](../rearm-04/load.csv) | require on 05 |
|---|---|---|
| `U11.1` high, request before pressure, release the fault with request high | first start | no start |
| same fault after an accepted start, release and restore pressure, then repair | second start | no second start |
| freeze `U8.5/.6/.8/.9` at `1001` during a draw. release pressure for 3 ms and return. repeat at 7 ms | second start at 3 ms only | stop in both cases and stay off through repair |
| briefly force `U16.11` low. release before lead loss qualifies. compare recorded and missed first starts | second pulse if history missed the window | cancellation erases permission. a missed permission must not start later |
| withdraw request with pressure high; fail one request-loss path at a time | compare both commands | no renewed load on request return |

in each case distinguish stop from recovery, a second request under held pressure and a fresh draw after real rest. repeat port and release stops with the inverted output failed, the timer held high, and a bypass across the series switch, separately. include expiry before proof feedback. never score a blocked start as successful interruption.

## design boundary

clock the regulator and timer grants from `U3.17` itself. do not reconstruct a clock from the inverted idle signal. the timer clear must erase its grant *before* the request can return. its release must precede the first valid request. do not use an edge on the timer output as evidence that a start happened. test the regulator and timer paths independently. a common signal is one observation.

retire the delayed history reset (`R31/C28`) only if the replacement tolerates both pressure gaps. do not add a controller or a cover switch. price all remaining placements including the new uses of old parts. fault reporting, current sensing, contact proof, positive port vacancy, charge permission and safe timing remain open. replay the charger and host separately. a short loss of power or contact after acceptance is a different test from cancelling a timer. retain both negative controls and check whether faster filtering still permits startup.
