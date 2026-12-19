# rearm-04 · two different ways to stop a draw

**disconnected schematic study only. no transfer to a board, order, assembly or power.** the [03 control](../rearm-03/review.md) stays intact. the newer drawing must earn its own evidence.

## acceptance trace

start from a valid clear, both requests low. raise pressure first, then request. require a real start across the 1.4 Ω inert model. force only `U8.8` low during that start, leaving both internal bits and `U8.9` responsive. leave the request high. demand a stop separately with CC1, CC2, bus voltage, or pressure release. count timer triggers even when the output never falls. remove the veto, keep the request high, then try another request without a fresh pressure edge. restore the fault and show a valid new draw from rest.

| case | measured in the 03 simulation before expiry | require from 04 at settled rails |
|---|---|---|
| healthy stop on a live port | `10`, 23 µV | `00`, no second trigger |
| each live input with `U8.8` low | `11`, 2.0734195 V | timer cancelled even if the regulator stays on |
| release only with `U8.8` low | `11`, 2.0734195 V, two triggers | timer cancelled before and after history resets, one trigger |
| CC2 with a separate bridge across the series pole | `10`, 2.0732711 V | regulator disabled despite the bypass |

`U1.1/U7.3` are **physical command pins** in that order, not the controller request. use <1 mV at the inert model as a numerical rejection test only. a low command or a low final sample does not bound interruption time, real leakage or energy. the acceptance probes fail on all four stuck-output demands and the bridge on [03](../rearm-03/load.csv). do not count an inhibited start as a stop.

## change boundary

- split the controller request from regulator enable. move `U1.1` under the existing stop memory at `U11.13`. split the two parallel `RN1` sections into one pull-down per signal. keep request loss sensing on the controller side.
- make `U9.3` see live pressure, port clear, request, regulator command and acceptance. drive `U9.2` from positive accepted state `U8.9`. an input mask alone cannot cancel an active timer. keep the timer output driving `U7.3` directly.
- using just the complementary latch pin would still trust the same package for a live stop. placing one more gate in the only cutoff would transfer the failed-high case to its last output. challenge both new command paths separately and freeze complete packages as well as single pins.
- trial cost: one `SN74HCS08DYYR` plus its local bypass, no second controller. the [archived catalog](../../../bom/stage-2a/r02/evidence/catalog.jsonl) gives seven at $0.1586 for five boards including modeled loss. [existing bypass pool](../rearm-03/pricing.csv): five more at $0.0021. expected increment $0.22414 per board. 89 proposed placements, 22 non-passives and 18 semiconductor packages would all exceed the [review thresholds](../../../bom/stage-2a/acceptance-01/README.md). do not trade away interruption for a count target.

this change does not decide pressure authenticity, a silent plug, maximum time, output energy, cell safety, temperature, charge retry or persistent service lock. the review must still test the old failures, record what remains open and refuse release.
