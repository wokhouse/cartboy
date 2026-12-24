"""Check numerical stop decisions against the exact catalog and design."""

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

s = Path(sys.argv[1])
h = s.parent


def table(p):
    with p.open() as stream:
        return list(csv.DictReader(stream))


qty = table(s / "reports/02-catalog.csv")
gate = table(h / "check-33/results/gates.csv")
assert len(qty) == 62 and sum(int(row["loss_screen"]) for row in qty) == 1093
assert all(
    int(r["search_qty"]) == int(r["detail_qty"]) >= int(r["loss_screen"]) for r in qty
)
(u,) = [r for r in qty if r["decision"] != "catalog only"]
assert (u["code"], u["mpn"], u["refs"], u["page_process"], u["search_qty"]) == (
    "C49230424",
    "YLLCGQ-01-2718-DA1",
    "U104",
    "Wave Soldering",
    "20",
)
assert len(gate) == len({g["id"] for g in gate}) == 35 and all(
    g["release33"] == "no" for g in gate
)
pins = {(x["ref"], x["pin"]): x["net"] for x in table(h / "pocket-35/pins.csv")}
assert [pins["J102", i] for i in "123"] == ["PACK", "TS", "GND"]
for ref, p, net in [
    ("U118", "1", "PROBE"),
    ("U118", "4", "VG"),
    ("U118", "6", "TS_BUF"),
    ("U118", "7", "BUS_ADC"),
    ("U103", "13", "BUS_ADC"),
    ("U103", "15", "TS_ADC"),
    ("R124", "1", "PROBE"),
    ("R124", "2", "TS"),
    ("U105", "6", "TS"),
    ("J2", "2", "SYS_3V3"),
]:
    assert pins[ref, p] == net
v = json.loads((h / "check-33/results/voltage32.json").read_text())
lo = 3135 - min(v[q]["stress_low_mV"] for q in ("U1.46", "U1.53"))
hi = 3300 - v["J2.2"]["stress_high_mV"]
assert lo > hi
simul = (3.0145197 * 2.283727 + 3.3 * (0.590 + 0.030)) / (0.75 * 3.2) + 0.002
idle = 3.3 * (0.590 + 0.030) / (0.75 * 3.2) + 0.002
assert math.ceil(1000 * simul) == 3723 and idle > 0.470
peg = 2 * (math.hypot(0.53, 0.01) - 0.23)
assert peg < 0.65
w = table(s / "reports/nominal.csv")
room = [x for x in w if float(x["C"]) in (19, 19.5, 20)]
assert (
    len(room) == 9
    and all(x["target_start"] == "1" for x in room)
    and sum(int(x["old_start"]) for x in room) == 3
)
print(
    json.dumps(
        {
            "old_ambient_starts_both_sides": 2 * sum(int(x["old_start"]) for x in room),
            "target_ambient_starts_both_sides": 2 * len(room),
            "screen_A": round(simul, 6),
            "same_screen_without_heater_A": round(idle, 6),
            "max_J4_hole_mm": round(peg, 6),
            "min_common_shift_mV": round(lo, 6),
            "max_common_shift_mV": round(hi, 6),
            "inherited_first_stops": Counter(r["first_stop"] for r in gate),
            "approved": False,
        },
        sort_keys=True,
        indent=2,
    )
)
