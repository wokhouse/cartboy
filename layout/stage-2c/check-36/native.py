"""Read physical metal, fields and placement back from a scratch copy. KiCad 10."""

import csv, sys, json, collections, math, itertools
from pathlib import Path
import pcbnew as k

stage = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(stage / "check-24"))
from emit import read, pt

ctrl = stage / "pocket-35"
pcb = "Pocket.kicad_pcb"
b = k.LoadBoard(str(Path(pcb).resolve()))
c = k.LoadBoard(str(ctrl / pcb))
assert b.GetCopperLayerCount() == 6 and b.GetTitleBlock().GetRevision() == "2c.36"
assert all(z.IsFilled() for z in b.Zones() if not z.GetIsRuleArea())


def index(rows, key):
    rows = list(rows)
    m = {r[key]: r for r in rows}
    assert len(rows) == len(m)
    return m


def footprints(board):
    fs = board.GetFootprints()
    d = {x.GetReference(): x for x in fs}
    assert len(d) == len(fs)
    return d


def pose(f):
    return (pt(f.GetPosition()), f.GetOrientationDegrees(), f.IsFlipped(), f.IsLocked())


old, new = footprints(c), footprints(b)
parts = index(csv.DictReader(open("parts.csv")), "ref")
pos = index(csv.DictReader(open("included.csv")), "Ref")
expected = {x for x, v in parts.items() if v["fit"] == "fit"}
assert (
    set(new) - set(parts) == {"H1", "H2", "H3", "H4"}
    and set(pos) == expected
    and len(pos) == 142
)
assert (
    set(new) - set(old) == {"J103"}
    and set(old) <= set(new)
    and {x for x in old if pose(old[x]) != pose(new[x])} == {"J102"}
)
assert all(
    old[x].GetFPIDAsString() == new[x].GetFPIDAsString() for x in old if x != "J102"
)
for x in expected:
    f = new[x]
    p = parts[x]
    s = pos[x]
    assert (
        f.GetFieldText("MPN") == p["mpn"]
        and f.GetFieldText("CandidateCode") == p["code"]
    ), x
    assert (
        f.GetFPIDAsString() == p["footprint"] and f.GetValue() == s["Val"] == p["value"]
    ), x
    assert (
        abs(f.GetPosition().x / 1e6 - float(s["PosX"])) < 1e-5
        and abs(f.GetPosition().y / 1e6 + float(s["PosY"])) < 1e-5
    )
    assert (s["Side"] == "bottom") == f.IsFlipped() and abs(
        math.remainder(float(s["Rot"]) - f.GetOrientationDegrees(), 360)
    ) < 0.0001, x
for x in set(parts) - expected:
    assert not any(
        p.IsOnLayer(l) for p in new[x].Pads() for l in [k.F_Paste, k.B_Paste]
    )
# Every physical land agrees with its pin. Isolated contacts must have unique groups.
raw = read(b)
Path("saved-pads.json").write_text(json.dumps(raw))
pads = raw["pads"]
published = list(csv.DictReader(open("pins.csv")))
pin = {r["ref"] + "." + r["pin"]: r["net"] for r in published}
assert len(published) == len(pin) == 631
actual = {}
names = {}
layers = collections.Counter()
via = collections.Counter()
tr = collections.Counter()
for key, net, *z in pads:
    if not net:
        continue
    n = "NC" if net.startswith("unconnected-") else net
    if n == "NC":
        assert names.setdefault(net, key) == key
    assert actual.setdefault(key, n) == n
assert actual == pin and sum(bool(p[1]) for p in pads) == 644
for i in b.GetTracks():
    if i.Type() == k.PCB_VIA_T:
        assert (
            i.IsTented(k.F_Mask)
            and i.IsTented(k.B_Mask)
            and i.TopLayer() == k.F_Cu
            and i.BottomLayer() == k.B_Cu
        )
        d = i.GetDrillValue() / 1e6
        w = i.GetWidth(k.F_Cu) / 1e6
        assert (w, d) in ((0.45, 0.15), (0.6, 0.3))
        via[str(d)] += 1
        tr[(i.GetNetname().split("/")[-1], "V", w, tuple(pt(i.GetPosition())))] += 1
    else:
        assert i.Type() == k.PCB_TRACE_T
        side = {
            k.F_Cu: "F",
            k.In1_Cu: "X",
            k.In4_Cu: "Y",
            k.In2_Cu: "I",
            k.In3_Cu: "J",
            k.B_Cu: "B",
        }[i.GetLayer()]
        layers[side] += 1
        tr[
            (
                i.GetNetname().split("/")[-1],
                side,
                i.GetWidth() / 1e6,
                *sorted([tuple(pt(i.GetStart())), tuple(pt(i.GetEnd()))]),
            )
        ] += 1
recipe = []
for key, num in sorted(tr.items()):
    n, l, w, *ps = key
    assert num == 1, key
    recipe.append([n, l, w, ps])
Path("routes.json").write_text(json.dumps(recipe))
for fn in ["drc.json", "refill.json", "erc.json"]:
    results = json.load(open(fn))
    assert not any(
        results.get(k)
        for k in [
            "ignored_checks",
            "violations",
            "unconnected_items",
            "schematic_parity",
        ]
    )
    if fn == "erc.json":
        assert len(results["sheets"]) == 9 and not any(
            x["violations"] for x in results["sheets"]
        )
summary = dict(
    nets=len(set(z[1] for z in pads if z[1])),
    pins=len(pin),
    sites=len(parts),
    bare=len(parts) - len(pos),
    fitted=len(expected),
    faces=dict(collections.Counter(r["Side"] for r in pos.values())),
    vias=dict(via),
    traces=dict(layers),
    missing_models=sorted(r for r in expected if not len(new[r].Models())),
    moved=sorted(x for x in old if pose(old[x]) != pose(new[x])),
    status="review only",
)
print(summary)
Path("readback.json").write_text(
    json.dumps(summary, indent=2, sort_keys=True) + chr(10)
)
