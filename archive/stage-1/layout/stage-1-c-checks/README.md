# 1c independent review follow-up · powered design on hold

[results](shared-stops.csv) · [replay](shared_stops.py) · [reviewed board](../stage-1-c/electrical.md)

`python3 -B shared_stops.py ../stage-1-c` returns 1 because four required stops fail. it verifies both input hashes. the four healthy cases show that the simulated load request is reachable and each demand clears it. a single output stuck high defeats both channels in each matching fault case. `U20.3` supplies `ACCESS` for the cable and external reset cases. `U19.3` supplies `TEMP_OK` for the hot and cold cases. the replay holds each affected logic input high, not the entire package. it grants functioning sensors and an initial cable-free signal. `11` is a pair of asserted commands, not measured current. the bench assembly omits both power devices.

for a replacement revision retain positive controls. require the surviving path to interrupt power independently during the fault, discard stale permission and remain off through recovery. check the two individual outputs as well as current. check a retained output short separately. these results do not authorize a powered assembly.
