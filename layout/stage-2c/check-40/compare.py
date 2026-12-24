"""Compare actual routed witnesses, single-barrel cuts, return and USB continuity."""

import csv
import json
import sys
from pathlib import Path

h = Path(sys.argv[1])
old = h / "check-36/results"
control = h / "review-39-preflight/results"
current = Path("../results")


def load(f):
    return json.loads(Path(f).read_bytes())


def rows(d, k):
    with (d / (k + ".csv")).open() as f:
        return list(csv.DictReader(f))


def count(d):
    r = rows(d, "gaps")
    res = {}
    for label in ["TT", "TV", "VV"]:
        selected = [p for p in r if p["type"] == label]
        res[label + "_rows"] = len(selected)
        res[label + "_pairs"] = len({(p["object1"], p["object2"]) for p in selected})
    res.update(
        min_mm=min(float(p["gap_mm"]) for p in r),
        overlap=len(rows(d, "overlap")),
        in_drill=len(rows(d, "in-drill")),
    )
    return res


oldg, newg = count(control), count(current)
assert (oldg["TT_rows"], oldg["overlap"], oldg["in_drill"]) == (11, 12, 6)
assert (
    newg["TT_rows"] == newg["overlap"] == newg["in_drill"] == 0
    and newg["min_mm"] >= 0.12
)
assert newg["TV_pairs"] < oldg["TV_pairs"] and newg["VV_pairs"] < oldg["VV_pairs"]
a, b = load(old / "barrels36.json"), load("barrels36.json")
for k in ("cuts", "lost", "pad_excised", "shared", "two_wall_negative_controls"):
    assert a[k] == b[k], k


def opens(doc):
    return {(tuple(r["at"]), tuple(r["opens"])) for r in doc["all_plated"]}


assert opens(b) - opens(a) == {
    ((5.68, 4.42), ("BLUE_A",)),
    ((6.14, 3.82), ("GREEN_A",)),
}
assert opens(a) - opens(b) == {
    ((5.35, 5.3), ("BLUE_A",)),
    ((5.75, 4.3), ("GREEN_A",)),
    ((23.85, 32.25), ("STAT2",)),
}
s, t = load(old / "screen.json"), load("screen.json")
assert t["usb"] == s["usb"] and len(t["usb"]) == 8
for face in "FB":
    assert (
        t["references"][face]["beyond_own_exits_mm"]
        <= s["references"][face]["beyond_own_exits_mm"]
    )
    p = load("paths36.json")[face]
    assert p["printed_mm2"] == p["printed_on_contact_mm2"]
for net, layer in [("A", "In3"), ("FB", "B")]:

    def measure(d, net=net, layer=layer):
        (x,) = [r for r in rows(d, "returns") if (r["net"], r["layer"]) == (net, layer)]
        return float(x["away_from_exits_mm"]), float(x["width_loss_away_mm2"])

    assert all(i <= j for i, j in zip(measure(current), measure(control)))
assert load("readback.json")["moved"] == ["C113"]
assert all(r["released"] == "no" for r in rows(h / "check-36", "gates"))
for d in [current, control]:
    assert len(rows(d, "probes")) == 17
report = {
    "39R": oldg,
    "40R": newg,
    "position_changes": ["C113"],
    "usb_sections": len(t["usb"]),
    "replayed_barrels": b["trials"],
    "unbacked_mm": t["references"],
    "status": "HOLD",
}
print(report)
(current / "comparison.json").write_text(
    json.dumps(report, indent=2, sort_keys=True) + "\n"
)
