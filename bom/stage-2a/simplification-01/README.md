# standalone validation, not a release

Start with a **separate 14-position logic board** for recovery and local policy. For later battery, charging and load work, reserve **100 known positions plus eight unknown quantities**. No proven like-for-like deletions. No approval to build, order or energize.

## disconnected logic only

Keep `CH32X035G8R6`, two capacitors, reset filter and boot bias (5), button and pull (2), RGB and limits (4), supervisor and support (3). The supervisor, filter and boot bias remain on hold. Use five bare service contacts and two local probes. Add separate supply and return contacts for **nine pads**. The fixture must provide isolated, current-limited regulated 3.3 V and fault protection. Check transient support before fixing the count.

Leave both `WCH-LinkE` supply outputs disconnected. Require high-impedance target sensing, drive isolation without power and separate open-drain reset. Check probe mapping, PC3 `RST_MODE=00` readback, reset timing and corrupt-image recovery. Blank `11` means GPIO. No USB data or loader credit.

Limit policy checks to software events, local requests and indication: reset lock, fresh release, idle-only selection and cancel. Unknown inputs deny permission. Physically exclude peer, USB, battery, charger, puff and load paths. No simulated permission can clear a hardware gate.

## where the positions go

| source partition | rows | candidate | held known | unknown rows | pads | external units |
|---|---:|---:|---:|---:|---:|---:|
| core | 17 | 11 | 3 | 0 | 7 | 1 |
| fixture supplies rail instead | 5 | 6 | 0 | 0 | 0 | 0 |
| later battery, charge, sensing and load | 75 | 42 | 38 | 8 | 5 | 12 |
| final peer | 4 | 6 | 1 | 0 | 4 | 0 |
| total | 101 | 65 | 42 | 8 | 16 | 13 |

The [ledger](decisions.csv) preserves [source](../screen-01/register.csv) status and quantity per `(lane, role)`. Dependencies name whole bundles. `later_required` preserves a function, not part approval. Standalone restores the converter and `SYS` probe instead of direct feed: 14 + 6 + 80 = 100, plus 12 source pads and 13 external units. Missing interfaces, extra probes and fixture equipment remain outside those counts.

- [Control](../screen-01/control/notes.md): 18 = 11 local + 7 peer. With no peer, omit translator, two bypasses, four idle pulls and four peer pads together. Reserve PB10/PB11. Restore isolation before any peer, even a test adapter. Check backfeed, ramps, stale requests and link-loss cancellation then.
- [USB](../screen-01/usb/notes.md): 14 = receptacle, two CC pulls, three clamps and eight occupancy positions. Fault isolation and surge control remain unknown. Only 2 mA remains at the stated 498 of 500 mA condition.
- Vacancy is mandatory. The dual mechanism is provisional. Each contact needs bias, conditioner, bypass and an external lever. One welded contact can report free with a dead plug. A shared package or jam can defeat both paths. Require both valid `FREE` signals in hardware. Either loss must stop draw and preheat and latch lock. Prove coverage from first intrusion through last withdrawal. Bus voltage cannot substitute.
- [Thermal](../screen-01/thermal/notes.md): 21 = 15 board + 6 pouch. Keep port and charger windows, four settings, output trip, three bypasses and five distinct pulls. No site bounds another on present evidence. The pouch comparator group lacks a second bonded sensor interface. The example 45 °C signal exceeds hot entry. Neither `TS/MR` alone nor fixture logging suffices.

Follow [architecture gates](../../architecture-02/README.md) and [product decisions](../../commercial-510-01/product-decisions.md). Resolve pin fit, puff assembly and airflow, pack limits and independent charge stops with CE shorted or input switch welded. Require actual socket supervision, maintained timeout for both modes and retained veto before first breaker retry. Later evidence requires an isolated, current-limited dummy load without cell or heater.

## conditional only

One isolated resistor pair could preserve separate green/blue limits (14 − 2 + 1 = 13) or CC pulls (100 − 2 + 1 = 99). Check values, rating, pinout, package faults and assembly. Never join CC lines or group independent vetoes.

Moving `STAT1`, `STAT2` and buck `PG` pulls leaves 97 known positions but adds three fixture pulls and three contacts (15 pads). Require safe open pins and sequencing. Detached diagnostics disappear. These alternatives start separately and do not resolve unknowns.

`python3 -B check.py` checks input digests, unique keys, quantities, bundles, support additions and broken-ledger controls, not electrical behavior.
