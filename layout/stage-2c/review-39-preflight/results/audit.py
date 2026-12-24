import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect39 import edge, gap, slot, loss, room
import csv, re, itertools
from shapely import Point, LineString, box, union_all, STRtree, get_parts
from math import dist
from collections import Counter, defaultdict


stage = Path(sys.argv[1])
dest = Path("../results")
dest.mkdir(exist_ok=True)
sys.path.insert(0, str(Path("../tools").resolve()))
import foil, shapely
from foil import load, read_plot


def read(p):
    return list(csv.DictReader(open(p)))


def save(fn, cols, rows):
    with open(dest / (fn + ".csv"), "w") as f:
        out = csv.writer(f)
        out.writerow(cols.split())
        out.writerows(
            [round(i, 6) if isinstance(i, float) else i for i in r] for r in rows
        )


pads = load("saved-pads.json")["pads"]
routes = load("routes.json")
g, ph, nh = foil.board()
assert g.circuits(pads) == ({}, [])
parts = {r["ref"]: r for r in read("parts.csv")}
P = {a: j for j in pads for a in [j[0]]}
by = defaultdict(list)
for p in pads:
    by[p[0].split(".")[0]].append(p)
metal = defaultdict(dict)
owner = defaultdict(list)
for ly, shapes in g.objs.items():
    for i, f in enumerate(shapes):
        labels = g.owners[g.root((ly, i))]
        assert len(labels) <= 1
        n = next(iter(labels), "?")
        owner[ly].append(n)
        metal[ly].setdefault(n, []).append(f)
for ly in metal:
    for n in metal[ly]:
        metal[ly][n] = union_all(metal[ly][n])
AL = dict(zip(foil.names, foil.layers))
tracks = [(n, AL[l], w, LineString(p)) for n, l, w, p in routes if l != "V"]
via = [(n, w, tuple(a[0])) for n, l, w, a in routes if l == "V"]
vias = defaultdict(list)
for n, w, pt in via:
    vias[n].append(pt)
for ly in foil.layers:
    shapely.prepare(g.metal[ly])


# Compare exact Gerber conductor strokes, via flashes and net identity against KiCad before measuring channels.
def key(n, w, p):
    return n, round(w, 6), tuple(sorted(tuple(round(v, 6) for v in xy) for xy in p))


for ly in foil.layers:
    (fn,) = Path("films").glob(f"Pocket-{ly}_Cu.*")
    raw = fn.read_text()
    assert "%FSLAX46Y46*%" in raw and "%MOMM*%" in raw and "%LPC*%" not in raw
    aps = {}
    kind = ""
    lines = Counter()
    holes = Counter()
    net = ""
    pos = None
    reg = False
    for line in raw.splitlines():
        if line.startswith("%TA.AperFunction,"):
            kind = line[len("%TA.AperFunction,") :].split("*")[0]
        mat = re.fullmatch(r"%ADD(\d+)C,([\d.]+)\*%", line)
        if mat:
            aps[int(mat[1])] = (kind, float(mat[2]))
        if line == "G36*":
            reg = True
        if line == "G37*":
            reg = False
        if reg:
            continue
        if line.startswith("%TO.N,"):
            net = line[6:-2].split("/")[-1]
        if line == "%TD*%":
            net = ""
        if re.fullmatch(r"D\d+\*", line):
            ap = int(line[1:-1])
            continue
        mat = re.fullmatch(r"X(-?\d+)Y(-?\d+)D0([123])\*", line)
        if not mat:
            continue
        p = (int(mat[1]) / 1e6 - 100, -int(mat[2]) / 1e6 - 35)
        if mat[3] == "1":
            lines[key(net, aps[ap][1], [pos, p])] += 1
        if mat[3] == "3" and ap in aps and aps[ap][0] == "ViaPad":
            holes[key(net, aps[ap][1], [p])] += 1
        pos = p
    t = Counter(key(n, w, a.coords) for n, l, w, a in tracks if l == ly)
    v = Counter(key(n, w, [a]) for n, w, a in via)
    assert t == lines, (
        ly,
        len(t),
        len(lines),
        list((t - lines).items())[:2],
        list((lines - t).items())[:2],
    )
    assert v == holes, (
        ly,
        len(v),
        len(holes),
        list((v - holes).items())[:2],
        list((holes - v).items())[:2],
        aps.get(ap),
    )
print(
    "X2 Gerber tracks",
    len(tracks),
    "via flashes per layer",
    len(via),
    "layers",
    len(foil.layers),
    "min track",
    min(t[2] for t in tracks),
)
assert Counter((pt, round(w - 0.3, 6)) for n, w, pt in via) == Counter(
    (tuple(a.coords[0]), d) for h, d, a in ph if d < 0.4
)
print("slots", [(d, slot(d, a.length)) for h, d, a in ph if d > 0.4])
print(
    "min via drill spacing",
    min(
        dist(x, y) - (a + b - 0.6) / 2
        for (_, a, x), (_, b, y) in itertools.combinations(via, 2)
    ),
)
# Report separations only if the open middle survives the other metal on this layer.
voids = union_all([h for h, d, p in ph + nh])
shapely.prepare(voids)
close = []
overlaps = []
minother = []
drilled = []
single = []
for ly in foil.layers:
    obj = [(n, w, a, "T") for n, l, w, a in tracks if l == ly] + [
        (n, w, Point(pt), "V") for n, w, pt in via
    ]
    tree = STRtree([x[2] for x in obj])
    m = g.metal[ly]
    for i, (a, w, l, t) in enumerate(obj):
        for j in tree.query(l, predicate="dwithin", distance=1.6):
            if i >= j:
                continue
            b, v, r, u = obj[j]
            d = l.distance(r) - (w + v) / 2
            if a != b:
                minother.append((d, ly, a, b, t + u))
                continue
            if t == u == "T" and l.intersection(r).length > 1e-6:
                overlaps.append(
                    [ly, a, l.intersection(r).length, l.equals(r), str(l), str(r)]
                )
            if d >= 0.25 - 1e-8 or d < 1e-6:
                continue
            q = gap(l, r, w, v, m)
            if q and Point(q[1], q[2]).distance(voids) > q[0] / 2 - 1e-6:
                close.append([*q, ly, a, t + u, str(l), w, str(r), v])
for n, w, pos in via:
    sides = []
    for l in foil.layers:
        # Copper beyond annulus, locally on the same island. A floating ring alone has none.
        ball = Point(pos).buffer(w / 2 + 0.006, quad_segs=128)
        out = Point(pos).buffer(w / 2 + 0.032, quad_segs=128)
        if any(
            owner[l][i] == n
            and g.objs[l][i].intersects(out.boundary)
            and g.objs[l][i].intersects(Point(pos).buffer(w / 2 - 0.01))
            for i in g.ind[l].query(ball)
        ):
            sides.append(l)
    if len(sides) < 2:
        single.append([n, *pos, " ".join(sides)])
for n, l, w, line in tracks:
    for d, z, xy in via:
        if (
            n == d
            and max(dist(t, xy) for t in line.coords) + w / 2 <= (z - 0.30) / 2 + 1e-7
        ):
            drilled.append([n, l, str(line), w, xy])
print("different-net TT TV VV min", min(minother))
print(
    "same-net air <0.25",
    Counter(x[6] for x in close),
    "under .09",
    Counter(x[6] for x in close if x[0] < 0.09 - 1e-6),
    "parallel",
    sum(x[3] > 0 for x in close),
)
print(
    "via one-face",
    len(single),
    single[:3],
    "overlap",
    len(overlaps),
    [],
    "drilled",
    len(drilled),
    [],
)
save(
    "gaps", "gap_mm x y parallel_mm layer net type object1 w1 object2 w2", sorted(close)
)
save("overlap", "layer net overlap_mm equal line1 line2", overlaps)
save("in-drill", "net layer line width via", drilled)
save("via-review", "net x y attached", single)
outline = box(2.75, 2.75, 31.75, 53.75).buffer(2.75, quad_segs=120)
slotmetal = LineString([(6.85, 37.75), (27.65, 37.75)]).buffer(0.90, quad_segs=120)
print(
    "exterior/slot gap",
    min((m.distance(outline.boundary), l) for l, m in g.metal.items()),
    min((m.distance(slotmetal), l) for l, m in g.metal.items()),
)
mount = []
for a, n, s, bb, r, e, dr, c in pads:
    if not a.startswith("H"):
        continue
    for l, radius in [("F", 2.75), ("B", 2.65)]:
        cent = Point(c)
        masks = union_all(read_plot(Path("svg/Pocket-" + l + "_Mask.svg"))[0])
        exposed = g.metal[l].intersection(masks.intersection(cent.buffer(9)))
        d, net = min(
            (f.distance(cent), name) for name, f in metal[l].items() if name != "GND"
        )
        mount.append(
            (
                a[:-1],
                l,
                *c,
                radius,
                g.metal[l].distance(cent),
                net,
                d,
                room(cent, g.metal[l], radius, 0.20),
                d - radius - 0.20,
                exposed.distance(cent) - radius - 0.20,
            )
        )
save(
    "mounts",
    "hole side x y radius nearest_metal non_GND centre_to_non_GND margin_all_shifted margin_non_GND_shifted margin_exposed_shifted",
    mount,
)
print("mounts", [(m[0], m[1], m[6], *[round(v, 4) for v in m[8:]]) for m in mount])
ref = []
gnd = vias["GND"]
for l, adj in {"F": "In1", "B": "In4", "In2": "In1", "In3": "In4"}.items():
    for n in sorted({n for n, u, w, a in tracks if u == l and n != "GND"}):
        z = [(w, a) for net, u, w, a in tracks if net == n and u == l]
        line = union_all([a for w, a in z])
        cut = union_all([Point(p).buffer(0.65, quad_segs=40) for p in vias[n]])
        wide = union_all([a.buffer(w / 2, quad_segs=24) for w, a in z])
        ground = metal[adj]["GND"]
        ref.append(
            (
                n,
                l,
                adj,
                line.length,
                line.difference(ground).length,
                loss(line, ground, vias[n]),
                wide.difference(cut).difference(ground).area,
            )
        )
save(
    "returns",
    "net layer reference track_mm unsupported_mm away_from_exits_mm width_loss_away_mm2",
    sorted(ref, key=lambda z: -z[5]),
)
print(
    "top return holes",
    [
        (a, b, round(z, 3))
        for a, b, c, d, e, z, t in sorted(ref, key=lambda z: -z[5])[:9]
    ],
)
trans = sorted(
    [(min(dist(v, p) for p in gnd), n, *v) for n, w, v in via if n != "GND"],
    reverse=True,
)
save("transfers", "nearest_GND_via_mm net x y", trans)
print("USB", [(a, round(z, 3)) for z, a, *_ in trans if a in ("USB_P", "USB_N")])
print(
    "fast return",
    [
        (a, b, round(z, 3), round(t, 4))
        for a, b, c, d, e, z, t in ref
        if (z > 0.001 or t > 0.001)
        and re.match("USB|LINK|SPI|BUS_SCK|BUS_MOSI|CARD_MISO|PCM|XIN|XOUT", a)
    ],
)
for mm in [2.5, 5]:
    proj = sorted(
        outline.exterior.project(Point(pt))
        for pt in gnd
        if outline.boundary.distance(Point(pt)) <= mm
    )
    print(
        "GND via belt",
        mm,
        len(proj),
        max(b - a for a, b in zip(proj, proj[1:] + [proj[0] + outline.length])),
    )
# Only use nominal routing geometry for distances and return-path screens, never as an inductance estimate.
scene = load("scene.json")["parts"]
placements = {i["Ref"]: i for i in read("included.csv")}
loc = {i["ref"]: i for i in read(stage / "check-39/results/key.csv")}
snapshot = {i["code"]: i for i in read(stage / "check-36/results/catalog36.csv")}
order = []
near = []
for k, o in scene.items():
    if o["fit"] != "fit":
        continue
    x, y = o["xy"]
    a = placements[k]
    assert (
        abs(float(a["PosX"]) - x - 100) < 1e-5
        and abs(-float(a["PosY"]) - y - 35) < 1e-5
    )
    assert (
        o["side"] == {"top": "F", "bottom": "B"}[a["Side"]]
        and (float(a["Rot"]) - o["angle"]) % 360 == 0
    )
    if k[0] in "UDQJLY":
        p = P.get(k + ".1")
        c = snapshot[o["code"]]
        order.append(
            [
                k,
                o["mpn"],
                o["code"],
                c["detail"],
                c["observed_pt"],
                o["side"],
                a["Rot"],
                loc[k]["dot_1"] or ("signs" if k == "J102" else "none"),
                p[1] if p else "",
                p[-1] if p else "",
                o["purpose"],
            ]
        )
    xmin, ymin, xmax, ymax = o["body"]
    e, side = min(
        zip([xmin, ymin, 34.5 - xmax, 56.5 - ymax], ["left", "top", "right", "bottom"])
    )
    if e < 2.5:
        near.append(
            [
                e,
                k,
                o["mpn"],
                o["side"],
                side,
                edge(P[k + ".1"][-1], P[k + ".2"][-1])
                if re.fullmatch("[CR]\\d+", k)
                else "-",
                o["purpose"],
            ]
        )
save(
    "devices",
    "ref mpn code stock_snapshot_only asof_PT face native_angle dot1 pin1_net pin1_xy purpose",
    order,
)
save("edge", "gap ref mpn face edge axis function", sorted(near))
print(
    "near",
    len(near),
    "IC",
    sum(i[0][0] == "U" for i in order),
    "no dot",
    [x[0] for x in order if x[7] != "yes"],
)
assert len(near) == 18 and len(placements) == 142
signals = {
    "GND": "0 V reference",
    "SYS_3V3": "game on: nominal 3.3 V",
    "CTRL_3V3": "logic on: nominal 3.3 V",
    "VG": "diode-OR supply; source minus diode drop; sense only",
    "GUARD_IO": "U118 UPDI, referenced to VG",
    "RESET": "active low, verify release after startup",
    "RUN_N": "active low, high to run",
    "BOOT_N": "low during reset requests ROM, not a DC supply",
    "DIO": "WCH debug data",
    "CLK": "WCH debug clock",
    "SWDIO": "game debug data",
    "SWCLK": "game debug clock",
}
tps = [p for p in pads if p[0].startswith("TP")]
print("tp", len(tps))
probe = []
for a, n, l, bb, rad, e, dr, c in tps:
    di, gr = min((dist(c, b[-1]), b[0]) for b in tps if b[1] == "GND" and b[2] == l)
    probe.append(
        (
            a.split(".")[0],
            n,
            l,
            *c,
            gr,
            di,
            signals.get(n, "UART traffic when active; otherwise firmware-dependent"),
        )
    )
save(
    "probes",
    "ref net side x y nearest_ground_TP distance_mm expected_not_measured",
    probe,
)
# GND land shape for the ring and exposed pads is read from the contact map, not approximated as metal between the terminals.
assign = {
    3: "U1.49",
    4: "U1.46",
    5: "U1.50",
    18: "U2.10",
    19: "U2.11",
    20: "U2.1",
    21: "U2.4",
    22: "U2.4",
    23: "U2.5",
    24: "J2.2",
    25: "U3.7",
    26: "U3.8",
    27: "D1.5",
    28: "U4.1",
    29: "U5.5",
    30: "J2.7",
    31: "J5.4",
    32: "J5.4",
    33: "U7.3",
    34: "U7.7",
    101: "U101.6",
    102: "L101.2",
    106: "U103.6",
    107: "U117.14",
    109: "U104.3",
    110: "U105.10",
    111: "U105.1",
    112: "U105.2",
    113: "U106.5",
    114: "U106.8",
    115: "U106.1",
    117: "U118.4",
    118: "U121.5",
    119: "U120.1",
    120: "U119.1",
}
for idx in range(6, 18):
    assign[idx] = parts["C" + str(idx)]["purpose"].split()[0]
assert set(assign) == {int(x[1:]) for x in parts if x.startswith("C")} - {
    1,
    2,
    104,
    108,
    116,
}


# Find a real path through actual copper in successively larger windows. Not an estimate of routed distance.
def local(p, q):
    l = p[2]
    n = p[1]
    assert n == q[1]
    a = Point(p[-1])
    b = Point(q[-1])
    for delta in (0.35, 1.0, 2.0, 4.0, 8.0, 16.0, 40.0):
        cap = box(*union_all([a, b]).bounds).buffer(delta, quad_segs=8)
        block = {ly: mm[n].intersection(cap) for ly, mm in metal.items() if n in mm}
        sub = foil.Graph(block)
        u = sub.locate(l, a)
        v = sub.locate(q[2], b)
        if not u or not v:
            continue
        if u[0] == v[0]:
            return delta, "same face"
        sub.stitch([(h, d, c) for h, d, c in ph if cap.contains(h)])
        if sub.root(u[0]) == sub.root(v[0]):
            return delta, "layer transfer"
    return None, "unresolved"


bp = []
for idx, target in sorted(assign.items()):
    k = "C" + str(idx)
    a = P[k + ".1"]
    b = P[k + ".2"]
    p = P[target]
    t = target.split(".")[0]
    ground = {
        "U1": "U1.47" if idx in [3, 5] else "U1.61",
        "U2": "U2.2" if idx == 20 else "U2.15",
        "U106": "U106.9" if idx == 114 else "U106.3",
        "L101": "U101.4",
        "U3": "U3.17",
        "U4": "U4.5",
    }.get(t)
    gg = [
        item
        for item in by["U101" if t == "L101" else t]
        if item[1] == "GND" and (not ground or item[0] == ground) and item[2] != "*"
    ]
    q = min(gg, key=lambda o: dist(b[-1], o[-1]))
    nearest, gv = min((dist(b[-1], v), v) for v in gnd)
    d1 = dist(a[-1], p[-1])
    d2 = dist(b[-1], q[-1])
    bp.append(
        [
            d1 + d2,
            k,
            parts[k]["value"],
            a[1],
            target,
            d1,
            q[0],
            d2,
            nearest,
            gv,
            *local(a, p),
            *local(b, q),
            parts[k]["purpose"],
        ]
    )
bp.sort(reverse=True)
save(
    "bypass",
    "sum_chords_mm ref value rail target supply_chord_mm return return_chord_mm nearest_GND_via_mm via_xy supply_window supply_route return_window return_route purpose",
    bp,
)
print(
    "caps",
    len(bp),
    [(a[1], round(a[0], 2), a[4], *a[10:14]) for a in bp[:6]],
    "missing",
    [a[1] for a in bp if None in a],
)
# For modest passives compare own-net copper just outside each land in the same 0.30 mm halo.
thermal = []
for k in parts:
    if not re.fullmatch("[CR][0-9]+", k):
        continue
    zones = []
    ns = []
    side = P[k + ".1"][2]
    for pad in (P[k + ".1"], P[k + ".2"]):
        nm = pad[1]
        ns.append(nm)
        land = box(*pad[3])
        halo = land.buffer(0.30).difference(land)
        zones.append(halo.intersection(metal[side][nm]).area / halo.area)
    thermal.append(
        [abs(zones[0] - zones[1]), k, side, ns[0], zones[0], ns[1], zones[1]]
    )
save(
    "heating",
    "delta_fraction part side net1 local_fraction1 net2 local_fraction2",
    sorted(thermal, reverse=True),
)
print(
    "asymmetry",
    len(thermal),
    [(i[1], round(i[0], 3)) for i in sorted(thermal, reverse=True)[:6]],
)
# Presence of a complete parallel strip in filled copper. Exclude any output drill from the witness.
for line in [
    LineString([(8.8, 9.2), (9.2, 9.2)]),
    LineString([(13.225, 24.92), (13.225, 25.38)]),
]:
    print(
        "gap witness",
        line.intersection(g.metal["In3"]),
        line.difference(g.metal["In3"]),
        line.intersects(voids),
    )
print(
    "duplicates identical",
    len(tracks) - len(set((n, l, key(n, w, o.coords)) for n, l, w, o in tracks)),
)
# Independent controls on the extracted copper, never on the CAD.
assert {n for n in metal["F"] if n in ("PG", "PACK", "SYS")} == {"PG", "PACK", "SYS"}


def mapfault(remove=None, bridge=False):
    graphs = dict(g.metal)
    if bridge:
        graphs["F"] = graphs["F"] | box(13.46, 31.49, 13.52, 31.89)
    gg = foil.Graph(graphs)
    gg.stitch(
        [(h, d, c) for h, d, c in ph if remove is None or tuple(c.coords[0]) != remove]
    )
    return gg.circuits(pads)


print("controls", mapfault((25.55, 41.8)), mapfault(bridge=True))
assert mapfault((25.55, 41.8)) == ({"PG": 2}, []) and mapfault(bridge=True) == (
    {},
    [["PACK", "SYS"]],
)
for l in ["Mask", "Paste"]:
    shapes = union_all(read_plot(Path("svg/Pocket-F_" + l + ".svg"))[0])
    s1, s2 = [
        next(q for q in get_parts(shapes) if q.contains(Point(13.49, z)))
        for z in (31.49, 31.89)
    ]
    print(l, "U105 1-2", s1.distance(s2))
    assert abs(s1.distance(s2) - 0.20) < 0.0001
# compare past rule profile with exhaustive nominal width inventory
old = load("../oldrules/historical.json")
typ = Counter(v["type"] for v in old["violations"])
errs = defaultdict(Counter)
for v in old["violations"]:
    for n in set(
        re.findall(r"\[([^\]]+)\]", " ".join(u["description"] for u in v["items"]))
    ):
        errs[n.split("/")[-1]][v["type"]] += 1
use = Counter(n for n, l, w, t in tracks if w < 0.16)
small = Counter(n for n, w, p in via if w < 0.6)
allnets = sorted(g.netparts)
save(
    "rules",
    "net tracks_under_016 vias_under_060",
    [(n, use[n], small[n]) for n in allnets],
)
assert set(typ) == {"clearance", "track_width", "via_diameter", "drill_out_of_range"}
print(
    "old",
    typ,
    "thin",
    sum(use.values()),
    len(use),
    "fine",
    sum(small.values()),
    len(small),
    "miss names",
    set(errs) - set(allnets),
)
# Actual contact with front/back ground zones, and assembly thermal asymmetry
from shapely import Polygon

pours = {}
pout = []
for ly in foil.layers:
    (path,) = Path("films").glob("Pocket-" + ly + "_Cu.*")
    geo = []
    for region in re.findall(r"G36\*(.*?)G37\*", path.read_text(), re.S):
        coords = [
            (float(a) * 1e-6 - 100, -float(b) * 1e-6 - 35)
            for a, b in re.findall(r"X(-?\d+)Y(-?\d+)D0[12]", region)
        ]
        assert region.count("D02") == 1 and not ("G02" in region or "G03" in region)
        geo.append(Polygon(coords).buffer(0))
    pours[ly] = union_all(geo).difference(voids)
for pin, n, l, bb, r, e, d, c in pads:
    if not n or l == "*" or n != "GND":
        continue
    land = box(*bb)
    x, y, X, Y = bb
    if pin == "U104.4":
        land = Point(15.7, 52.81).buffer(0.725) - Point(15.7, 52.81).buffer(0.535)
    elif r > 0:
        if min(X - x, Y - y) - 2 * r < 0.00001:
            land = Point(c).buffer(r, quad_segs=32)
        else:
            land = box(x + r, y + r, X - r, Y - r).buffer(r, quad_segs=32)
    a = pours[l].intersection(land).area
    pout.append([pin, l, *c, a, "direct" if a > 0.00005 else "no measured overlap"])
save("ground-land", "pin side x y pour_overlap_mm2 contact_screen", pout)
print("ground land", len(pout), Counter(i[-1] for i in pout))
for n in ["CORE_LX", "SW_A", "SW_B", "LX1", "LX2", "SW"]:
    print("switch", n, round(sum(v[n].area for v in metal.values() if n in v), 4))
# A repeatable, labelled inspection view of the actual routed copper.
from PIL import Image, ImageDraw, ImageFont

im = Image.new("RGB", (1860, 906), "#f5f2e9")
drw = ImageDraw.Draw(im)


def text(x, y, txt, pt=26, color="#142c32", bold=False):
    face = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans"
        + ("-Bold" if bold else "")
        + ".ttf",
        pt,
    )
    drw.text((x, y), txt, font=face, fill=color)


text(50, 34, "CARTBOY   /   39R      •      copper review", 43, bold=True)
text(
    52,
    107,
    "Board-local x, y in mm from top left, viewed from the front. Different zoom levels. Dark areas are gaps or drills.",
    25,
)
for i, (ly, names, cx, cy, span, title, line1, line2) in enumerate(
    [
        (
            "In3",
            ["BUS_SCK"],
            9,
            9.15,
            3.30,
            "01   Shared clock",
            "0.040 mm between two 0.16 mm traces",
            "In3.Cu    /    (9.000, 9.200)",
        ),
        (
            "F",
            ["STAT2"],
            23.675,
            32.4,
            1.33,
            "02   Status vias",
            "0.011 mm between the two copper rings",
            "F.Cu    /    (23.675, 32.400)",
        ),
        (
            "F",
            ["SYS", "PACK"],
            13.49,
            31.69,
            1.19,
            "03   Charger U105",
            "0.200 mm between paste openings",
            "F.Cu    /    (13.490, 31.690)",
        ),
    ]
):
    xx = 52 + 596 * i
    yy = 230
    sz = 554
    scale = sz / span
    f = box(cx - span / 2, cy - span / 2, cx + span / 2, cy + span / 2)
    bg = "#10232c"
    drw.rectangle((xx, yy, xx + sz, yy + sz), fill=bg)

    def coord(x, y):
        return (
            round(xx + sz / 2 + (x - cx) * scale),
            round(yy + sz / 2 + (y - cy) * scale),
        )

    for n, p in metal[ly].items():
        if not p.intersects(f):
            continue
        for z in get_parts(p.intersection(f)):
            if z.geom_type != "Polygon":
                continue
            col = ["#63d8bd", "#ffd483"][names.index(n)] if n in names else "#385465"
            drw.polygon([coord(*p) for p in z.exterior.coords], fill=col)
            for h in z.interiors:
                drw.polygon([coord(*p) for p in h.coords], fill=bg)
    text(xx, 171, title, 30, bold=True)
    text(xx, 802, line1, 23, bold=True)
    text(xx, 844, line2, 22)
    x, y = coord(cx, cy if i else 9.2)
    drw.ellipse((x - 22, y - 22, x + 22, y + 22), outline="#ff7159", width=4)
    if i == 2:
        for net, y0 in [("1   SYS", 31.89), ("2   BAT", 31.49)]:
            text(xx + sz / 2 - 46, coord(cx, y0)[1] - 16, net, 24, bold=True)
im.resize((1550, 755), Image.Resampling.LANCZOS).save(dest / "copper.png")
