"""Disconnect one via wall at a time on the actual drilled geometry. Do not repour."""

from collections import defaultdict, Counter
import sys

sys.path.insert(0, sys.argv[2])
import foil
from shapely import Point

pads = foil.load("saved-pads.json")["pads"]
g, ph, nh = foil.board()
assert g.circuits(pads) == ({}, [])
# Node = continuous island of one foil before any interlayer connections.
edges = []
plated = []
for hole, d, c in ph:
    nodes = [k for ly in g.metal for k in g.locate(ly, hole.buffer(0.012))]
    assert len(nodes) >= 2
    v = (round(c.x, 5), round(c.y, 5)) if c.geom_type == "Point" else None
    if v:
        plated.append(v)
    edges.append((v, nodes))
assert len(plated) == len(set(plated))
point = {}
for r, n, s, b, _, _, dr, xy in pads:
    if n and s != "*":
        hits = g.locate(s, Point(xy))
        assert len(hits) == 1, (r, hits)
        point[r] = hits[0]
checks = {
    "ground sink": ("Q103.2", "J102.2"),
    "inhibit": ("U118.5", "R123.2", "Q103.1"),
    "buck veto": ("U101.1", "Q103.3", "Q101.4", "RN103.5"),
    "probe": ("U118.1", "R124.1"),
    "CC1": ("R121.2", "U118.8"),
    "CC2": ("R122.2", "U118.9"),
    "CE intent": ("U103.21", "Q101.1", "U118.2"),
    "charger ground": ("U105.5", "U105.11", "J102.2"),
    "guard ground": ("U118.3", "U118.21", "C117.2", "J102.2"),
    "charger battery": ("U105.2", "J102.1"),
    "inlet pull": ("U119.3", "R115.1"),
    "game clamp": ("U119.3", "Q102.3"),
    "independent buck feed": ("U120.7", "U120.8", "U101.6", "C101.1"),
    "command": ("U118.12", "U120.3"),
    "inlet gate": ("U118.11", "R114.1"),
    "sensor copy": ("U121.4", "U117.12", "U118.6"),
}


def fault(blocked):
    p = {}

    def root(a):
        while a in p:
            a = p[a]
        return a

    for v, group in edges:
        if v in blocked:
            continue
        x = root(group[0])
        for b in group[1:]:
            y = root(b)
            if x != y:
                p[y] = x
    return {k for k, refs in checks.items() if len({root(point[r]) for r in refs}) != 1}


assert not fault(set())
miss = {k: [] for k in checks}
for v in sorted(plated):
    for k in fault({v}):
        miss[k].append(v)
shared = sorted(set(miss["inlet pull"]) & set(miss["game clamp"]))
print("lost paths", {k: len(v) for k, v in miss.items()}, "both clamps", shared)
report = dict(trials=len(plated), lost=miss, shared=shared)
assert not shared and not any(
    miss[k]
    for k in [
        "charger ground",
        "guard ground",
        "charger battery",
        "independent buck feed",
        "inlet pull",
        "ground sink",
    ]
)
assert (
    (12.45, 32.25) in plated
    and (11.9, 32.2) in plated
    and (7.9, 36.05) in miss["game clamp"]
)
ctrl = {
    "charger ground": [(12.45, 32.25), (11.9, 32.2)],
    "guard ground": [(19.12, 39.395), (19.585, 39.395)],
    "charger battery": [(12.65, 42.4), (13.0, 41.95)],
}
for k, cut in ctrl.items():
    assert k in fault(cut)
report["two_wall_negative_controls"] = ctrl
# Remove one physical cross-section or both. Do not remove barrels.
from shapely import box

pull = box(15.58, 36.22, 15.62, 36.36)
clamp = box(15.12, 35.55, 15.16, 35.75)
neck = box(7.80, 35.75, 8, 35.78)
drive = box(9.6, 35.82, 9.63, 35.98)


def groups(changes):
    layers = dict(g.metal)
    for l, q in changes:
        layers[l] = layers[l].difference(q)
    z = foil.Graph(layers)
    z.stitch(ph)
    opens, shorts = z.circuits(pads)
    assert not shorts and set(opens) == {"FEED"}, (opens, shorts)
    return sorted(sorted(a[0] for a in part) for part in z.netparts["FEED"].values())


cases = {}
for tag, changes in {
    "legacy slice": [("F", pull)],
    "other fork": [("In2", clamp)],
    "inlet neck": [("F", neck)],
    "drive neck": [("F", drive)],
    "paired": [("F", pull), ("In2", clamp)],
}.items():
    lost = groups(changes)
    cases[tag] = lost
    print(tag, lost)
    connected = next(set(part) for part in lost if "U119.3" in part)
    assert ("Q102.3" in connected) == (tag in ("legacy slice", "drive neck"))
    assert ("R115.1" in connected) == (tag in ("other fork", "inlet neck"))
    assert ("R114.2" in connected) == (tag != "drive neck")
report["cuts"] = cases
# Remove just the receiving pad rectangle; no residual bridge is permitted between the two arms.
cut = box(7.62, 35.29, 8.52, 35.69)
m = dict(g.metal)
m["F"] = m["F"].difference(cut)
q = foil.Graph(m)
q.stitch(ph)
roots = {}
for r in ["R114.2", "Q102.3", "R115.1"]:
    (k,) = q.locate("F", Point(next(v[7] for v in pads if v[0] == r)))
    roots[r] = q.root(k)
assert roots["R115.1"] == roots["R114.2"] != roots["Q102.3"]
report["pad_excised"] = "separate arms; pull still shares R114 leg"
# Graph endpoints for every terminal using the calibrated slot contacts as in foil.Graph.circuits.
term = defaultdict(set)
for r, n, l, b, c, e, dr, xy in pads:
    if not n:
        continue
    for side in "FB" if l == "*" else l:
        area = (
            Point(xy)
            if not dr
            else foil.LineString([(b[0] + c, xy[1]), (b[2] - c, xy[1])]).buffer(
                c - 0.025, quad_segs=48
            )
        )
        hits = g.locate(side, area)
        if not hits and r == "U104.4":
            hits = g.locate(side, Point(15.7, 53.4))
        assert len(hits) == 1, (r, side)
        term[n].add(hits[0])
assert len(term) == 151
full = []
for index, (v, _) in enumerate(edges):
    roots = {}

    def top(k):
        while k in roots:
            k = roots[k]
        return k

    for i, (_, nodes) in enumerate(edges):
        if i == index:
            continue
        a = top(nodes[0])
        for node in nodes[1:]:
            b = top(node)
            if a != b:
                roots[b] = a
    broken = sorted(n for n, q in term.items() if len({top(k) for k in q}) > 1)
    full.append({"at": v if v else list(ph[index][2].bounds), "opens": broken})
report["all_plated"] = full
report["all_plated_summary"] = dict(
    count=len(full),
    with_opens=sum(bool(a["opens"]) for a in full),
    by_net=dict(Counter(n for a in full for n in a["opens"])),
)
print(
    "all walls",
    len(full),
    "impacting any physical land",
    report["all_plated_summary"]["with_opens"],
)
foil.write("barrels36.json", report)
