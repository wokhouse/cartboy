"""Port and four corner seats in the native drawing datum. No stock or fit guarantees."""

import csv
import json
import math
import os
from itertools import pairwise, product
from pathlib import Path

from films import read_plot
from shapely import LineString as LS
from shapely import Point, box, union_all
from shapely.ops import polygonize

if not __debug__:
    raise SystemExit("normal Python required")
D = json.loads(Path("native.json").read_text())
assert D["revision"] == "2c.12"
S = D["sites"]
G = D["guides"]
W, H = 34.5, 56.733333
M = {r["model"]: r for r in csv.DictReader(Path("models.csv").open())}
R = {r: Point(t["xy"]) for r, t in S.items() if t["fit"] == "hole"}
assert {k: tuple(p.coords[0]) for k, p in R.items()} == {
    "H1": (2.75, 2.75),
    "H2": (31.75, 2.75),
    "H3": (2.75, 53.75),
    "H4": (31.75, 53.75),
}


def rect(face, *c):
    assert G.count([face + "-study", "Rect", list(c[:2]), list(c[2:])]) == 1, c
    return box(*c)


def circle(face, x, y, r):
    assert [face + "-study", "Circle", [x, y], [round(x + r, 6), y]] in G
    return Point(x, y).buffer(r, quad_segs=128)


def rounded(x):
    return round(x, 5)


outer = box(1.2, 1.2, W - 1.2, H - 1.2).buffer(1.2, quad_segs=192)
slot = LS([(6.85, 37.75), (27.65, 37.75)]).buffer(0.9, quad_segs=128)
face = rect("Face", -1.5, -1.5, 36.0, 58.266667)
glass = rect("Face", 1.49, 1.93, 33.01, 35.65)
active = rect("Face", 3.38, 3.38, 31.12, 31.12)
frame = rect("Face", 1.49, 1.49, 33.01, 33.01)
pipe = rect("Face", 6.25, -0.85, 9.35, 3.25)
vent = circle("Face", 17.25, 53.4, 1.8)
riser = rect("Rear", 15.84, 50.9, 18.66, 54.95)
tray = rect("Rear", 0.6, 1.2, 26.6, 34.2)
spk = rect("Rear", 22.5, 38, 33.5, 53)
card = rect("Face", 34.7, 17.7, 51.2, 31.7)
slide = rect("Face", 35.35, 32.35, 39.0, 41.35)
usb = rect("Rear", -18, 22.95, -0.55, 39.95)
latch = rect("Rear", 7.3, 23.635, 27.2, 26.635)
flex = rect("Rear", 8.65, 21.635, 25.85, 37.75)
menu = [rect("Face", -2, y - 2, 0.35, y + 2) for y in (9.25, 17.5)]
keys = [circle("Rear", 30.95, y, 0.60) for y in (11.05, 18.15)]
A, B = [
    circle("Face", x, y, 3.30).buffer(0.2) for x, y in [(29.45, 45.4), (21.65, 49.65)]
]
(cross,) = polygonize(
    [LS([a, b]) for l, k, a, b in G if l == "Face-study" and k == "Line" and a[1] > 39]
)
assert cross.equals(
    union_all([box(1.50, 44.85, 15.90, 50.05), box(6.45, 40.25, 10.95, 54.65)])
)
slope = 0.35 / 4.65
bound = (
    math.ceil(
        100
        * (
            math.hypot(7.2, 2.6) * (1 - math.sqrt(1 - 2 * slope**2))
            + 4.3 * slope
            + 0.12
        )
    )
    / 100
)
assert bound == 0.49
sweep = cross.buffer(bound, join_style="mitre")
controls = union_all([sweep, A, B, *menu])
slot_lane = rect("Face", 5.95, 35.65, 28.55, 38.65)
for j in range(2, 6):
    assert cross.contains(Point(S[f"SW{j}"]["xy"]).buffer(0.75))
body = {}
z = {}
court = {}
heights = {}
edges = []
for r, s in S.items():
    if r in R:
        continue
    court[r] = box(*s["court"])
    m = M.get(s["model"])
    z[r] = s["face"]
    heights[r] = 0.0 if m is None else float(m["top"])
    if not m:
        # Probe pads have no component. Their rectangular planning box is not material.
        assert r.startswith(("TP", "P10")) and s["pads"]
        body[r] = union_all([box(*v["native_bounds"]) for v in s["pads"]])
        continue
    x, y = s["xy"]
    a = math.radians(s["deg"])
    sgn = 1 if z[r] == "F" else -1
    p = [
        (
            x + dx * math.cos(a) + sgn * dy * math.sin(a),
            y - dx * math.sin(a) + sgn * dy * math.cos(a),
        )
        for dx, dy in product(
            [float(m["xmin"]), float(m["xmax"])], [float(m["ymin"]), float(m["ymax"])]
        )
    ]
    xx, yy = zip(*p)
    bb = box(min(xx), min(yy), max(xx), max(yy))
    body[r] = union_all([bb, *[box(*v["native_bounds"]) for v in s["pads"]]])
    edges.append(
        [
            r,
            z[r],
            *[round(c, 6) for c in bb.bounds],
            heights[r],
            rounded(bb.distance(outer.boundary)) if outer.contains(bb) else 0.0,
            rounded(bb.distance(slot)),
        ]
    )
assert len(edges) == 118
with open("envelopes.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "ref face x_min y_min x_max y_max model_height outer_gap_zero_if_overhang slot_gap".split()
    )
    w.writerows(sorted(edges))
F = {r: ob for r, ob in body.items() if z[r] == "F"}
rear = {r: ob for r, ob in body.items() if z[r] == "B"}
assert riser.contains(court["U104"]) and pipe.contains(court["D101"])
assert S["U104"]["holes"] == [[[17.25, 53.4], [17.25, 53.4], 0.5]]
assert S["U104"]["xy"] == [17.25, 52.81] and S["U104"]["deg"] == 0 and z["U104"] == "B"
# Actual plot polygons, including all fills. A mask opening centered on a mechanical hole is its own clearance.
layers = ["F_Cu", "B_Cu", "In1_Cu", "In2_Cu", "F_Mask", "B_Mask", "F_Paste", "B_Paste"]
plots = {}
for name in layers:
    pos, neg, fl, tracks = read_plot(Path(f"svg/Pocket-{name}.svg"))
    if name.endswith("Mask"):
        own = [v for v in fl if any(v.covers(p) for p in R.values())]
        assert len(own) == 4 and all(abs(v.area - math.pi * 1.7**2) < 0.01 for v in own)
        plots[name] = union_all([v for v in fl if v not in own])
        continue
    plots[name] = union_all(pos)
clearance = {}
mounts = {}
stress = 0.20


# head/foot outside copper, no reliance on mask insulation. Operator sets actual insert and process.
def measure(name, obs):
    value, who = min(obs)
    clearance[name] = [rounded(value), who]
    return value


def near(name, ob, face_set, skip=(), **extras):
    return measure(
        name,
        [
            (ob.distance(v), r)
            for r, v in {**face_set, **extras}.items()
            if r not in skip
        ],
    )


def limit(name, dist, ref):
    measure(name, [(dist, ref)])


for r, p in sorted(R.items()):
    h = 2.75 + stress
    foot = 2.65 + stress
    shoulder = 3.70 + stress
    head = min((p.distance(v) - h, k) for k, v in F.items())
    spacer = min((p.distance(v) - foot, k) for k, v in rear.items())
    # z-separation or horizontal distance sufficient for each independent obstacle. 0.20 additional vertical allowance.
    boss = min(
        (max(p.distance(ob) - shoulder, 1.80 - heights[k] - 0.20), k)
        for k, ob in rear.items()
    )
    v = {
        "head": head[0],
        "spacer": spacer[0],
        "boss": boss[0],
        "sweep": p.distance(controls) - h,
        "rim": p.distance(outer.boundary) - 1.7,
        "driver": min(p.distance(q) for q in F.values()) - 1.50 - stress,
        "case": p.distance(face.boundary) - shoulder,
    }
    for l in layers:
        d = p.distance(plots[l])
        v[l] = d - (h if l.startswith("F") else foot if l.startswith("B") else 1.7)
    v["boss_to_tray_or_speaker"] = min(
        max(p.distance(ob) - shoulder, 7.25 - 6.85) for ob in (tray, spk)
    )
    assert min(v.values()) > 0 and v["rim"] >= 1.0, (r, v)
    mounts[r] = {k: rounded(val) for k, val in v.items()}
    mounts[r]["limiting_refs"] = [head[1], spacer[1], boss[1]]
assert R["H1"].distance(rear["C19"]) < 3.7
limit("screw_under_panel", 3.05 - 2.0, "top two heads")
limit("screw_engagement_min_nominal_length", 6 - 1.65 - 1.80, "M3x6")
limit("screw_to_pocket_floor_min", 4.25 - (6 - 1.55 - 1.80), "no washer")
limit("minimum_insert_wall", (7.4 - 4.0) / 2, "radial as modeled")
limit(
    "board_to_panel",
    3.05 - max(heights[r] for r, v in F.items() if v.intersects(glass)),
    "nominal model",
)
limit("panel_to_light_channel", 3.05 - 1.5, "height up to 1.5")
near("pipe", pipe, F, ["D101"], heads=union_all([p.buffer(2.95) for p in R.values()]))
near(
    "cross",
    sweep,
    F,
    ["SW2", "SW3", "SW4", "SW5"],
    panel=glass,
    port=vent,
    A=A,
    B=B,
    slot=slot_lane,
    profile=outer.boundary,
)
near(
    "actions",
    union_all([A, B]),
    F,
    ["SW6", "SW7"],
    panel=glass,
    port=vent,
    edge=outer.boundary,
)
limit("AB", A.distance(B), "two swept disks")
near("cable", usb, rear, ["J4"], menu=union_all(menu))
near("card", card, F, ["J5"], slider=slide)
near("slider", slide, F, ["SW1"], card=card)
near("menu_pair", union_all(menu), F, ["SW8", "SW9"], usb=usb)
limit("menu_both", menu[0].distance(menu[1]), "side actuators")
near(
    "boot_reset",
    union_all(keys),
    rear,
    ["SW10", "SW11"],
    tray=tray,
    speaker=spk,
    rails=flex,
)
near(
    "latch_tool",
    latch,
    rear,
    ["J2"],
    boss=union_all([p.buffer(3.9) for p in R.values()]),
)
near("rear_port", riser, rear, ["U104"], speaker=spk, edge=outer.boundary)
near("rear_port_to_courtyard", riser, {r: court[r] for r in rear}, ["U104"])
near("front_port", vent, F, keys=controls, edge=outer.boundary)
limit(
    "front_seat_to_via",
    min(
        Point(a).distance(Point(17.25, 53.4)) - 0.15 - 1.10
        for n, l, w, a, b in D["tracks"]
        if l == 4
    ),
    "2.20 OD trial seal",
)
for side, ss in [("F", F), ("B", rear)]:
    for k, v in ss.items():
        if k.startswith("TP"):
            near(
                "probe_" + k,
                Point(S[k]["xy"]).buffer(0.45),
                ss,
                [k],
                boss=union_all([p.buffer(2.95) for p in R.values()]),
            )
# Ribbon root, socket and slot remain unchanged; account for the material outside the centerline.
fit = json.loads(Path("fit.json").read_text())
peak = max(fit[k]["mid_y"][1] for k in ("loose", "extended")) + 0.175
R0, T, a, b, drop, L = 35.75, 18.985, 36.85, 38.65, 3.05 + 1.55, 28.25
front = (math.sqrt((L - a + T) ** 2 - drop**2) + R0 + a) / 2 + 0.175
back = (L - math.hypot(b - R0, drop) + b + T) / 2 + 0.175
ribbon = dict(
    samples=sum(fit[k]["samples"] for k in ("loose", "extended")),
    south=rounded(peak),
    to_bore=rounded(53.4 - 0.25 - peak),
    to_rear_reserve=rounded(riser.bounds[1] - peak),
    seated_peak_bound=rounded(max(front, back)),
    slack_reserve=rounded(riser.bounds[1] - max(front, back)),
)
assert ribbon["slack_reserve"] > 0 and min(p.distance(flex) for p in R.values()) > 3.9

# Nominal wire and air corridor gauges, not production paths. Rear z in mm from rear face.
tray_z = 7.25
pack_thick = 7.70
axis_z = 21.95
end = 61.90 - 16 - 1.50
base = end + 8.0
cart = box(10.25, -17.50, 20.75, end)
socket = box(9.50, end, 21.5, base)
limit("cart_pack_depth", axis_z - 5.25 - tray_z - pack_thick, "gauge only")
limit("speaker_socket", spk.distance(socket), "projection")
limit("speaker_pack", spk.distance(tray), "projection")
limit(
    "tray_under",
    tray_z - max(heights[r] for r, v in rear.items() if v.intersects(tray)),
    "body only",
)
limit(
    "speaker_under",
    tray_z - max(heights[r] for r, v in rear.items() if v.intersects(spk)),
    "body only",
)
limit(
    "tools_to_carrier",
    union_all(keys).distance(union_all([cart, socket, spk, tray])),
    "projected",
)
limit("socket_to_tray", socket.distance(tray), "projection")
limit("socket_to_riser", axis_z - 6 - 14.95, "last coupling not modeled")
limit("speaker_to_riser", spk.distance(riser), "projection")
limit(
    "boss_to_flex",
    min(p.distance(flex) - 3.90 for p in R.values()),
    "ribbon lane in plan",
)
# A side passage above the rear sensor lid, with a separate front seat. Clear widened guide through z=14.95.
passage = box(15.84, 50.90, 18.66, 58.266667)
regions = {r: (v, 0, heights[r]) for r, v in rear.items()}
regions.update(
    {
        "tray": (tray, tray_z, 50),
        "speaker": (spk, tray_z, 50),
        "air": (passage, 1, 14.95),
        "ribbon": (flex, 0, 2.88),
        "connector": (latch, 0, 2.88),
        "pack mate": (box(0.15, 18.20, 6.85, 26.35), 0, 50),
        "carrier": (cart, axis_z - 5.25, axis_z + 5.25),
    }
)
regions.update({r: (p.buffer(3.90), 0, 6.85) for r, p in R.items()})
line1 = [
    [*S["P101"]["xy"], 0],
    [4.86, 16.4, 4.45],
    [8.0, 16.4, 4.45],
    [8.0, 35.40, 4.45],
    [8.75, 45.80, 10.5],
    [13.55, 53.4, 13.85],
    [13.55, 54.75, axis_z],
    [13.55, base, axis_z],
]
line2 = [
    [*S["P102"]["xy"], 0],
    [4.86, 12.8, 4.45],
    [10.3, 12.8, 4.45],
    [10.3, 35.40, 4.45],
    [19.95, 46.65, 10.50],
    [20.30, 53.4, 13.85],
    [20.30, 54.75, axis_z],
    [17.45, 54.75, axis_z],
    [17.45, base, axis_z],
]


# Intersect each line with the expanded z range before comparing planar distance.
# Planar gap >0 over that interval is a sufficient, not necessary, non-intersection test.
def xysegment(a, b):
    return LS([a[:2], b[:2]]) if tuple(a[:2]) != tuple(b[:2]) else Point(a[:2])


def clip(a, b, lo, hi):
    if b[2] < a[2]:
        a, b = b, a
    if hi < a[2] or lo > b[2]:
        return None
    if b[2] == a[2]:
        return xysegment(a, b)

    def at(z):
        return tuple(x + (y - x) * (z - a[2]) / (b[2] - a[2]) for x, y in zip(a, b))

    return xysegment(at(max(lo, a[2])), at(min(hi, b[2])))


logs = []
leads = []
r = 0.70
for ref, line in [("P101", line1), ("P102", line2)]:
    for i, (a, b) in enumerate(pairwise(line)):
        for who, (ob, z0, z1) in regions.items():
            if ref == who:
                continue
            use = clip(a, b, z0 - r, z1 + r)
            if use is not None:
                logs.append((ob.distance(use) - r, ref, i, who))
        logs.append((xysegment(a, b).distance(outer.boundary) - r, ref, i, "outline"))
        assert outer.contains(xysegment(a, b))
        # Last section terminates at the socket. Outside that approach keep clear of rear corner.
        if i < len(line) - 2:
            use = clip(a, b, axis_z - 6 - r, axis_z + 6 + r)
            if use is not None:
                logs.append((use.distance(socket) - r, ref, i, "seat"))
        if ref == "P101":
            leads.append((xysegment(a, b), min(a[2], b[2]), max(a[2], b[2])))
        else:
            for l, low, high in leads:
                use = clip(a, b, low - 2 * r, high + 2 * r)
                if use is not None:
                    logs.append((l.distance(use) - 2 * r, ref, i, "P101"))
min_clear, who, i, what = min(logs)
print("lead checks", sorted(logs)[:3])
assert min_clear > 0
old = json.loads((Path(os.environ["PREV"]).parent / "pocket-05/stack.json").read_text())
control = old["shorter"]["points"][1][-3]
assert passage.contains(Point(control[:2])) and control[2] < 14.95
wire = {
    "P101": line1,
    "P102": line2,
    "clearance": rounded(min_clear),
    "limited_by": [who, i, what],
    "lead_lengths": [
        rounded(sum(math.dist(a, b) for a, b in pairwise(line)))
        for line in (line1, line2)
    ],
    "old_riser_control": rounded(Point(control[:2]).distance(passage) - r),
    "air_min": rounded(min(a[0] for a in logs if a[-1] == "air")),
    "peer_gap": rounded(min(a[0] for a in logs if a[-1] == "P101" and a[1] == "P102")),
}
# The stress pose can be clear of copper yet have no shank travel left.
assert abs(1.7 - 1.5 - stress) < 1e-8
limit("nominal_shank_radial", 1.70 - 1.50, "no misalignment or tolerance")
limit(
    "probe_under_boss",
    min(
        p.distance(Point(S[k]["xy"])) - 3.90 - 0.45
        for p in R.values()
        for k in rear
        if k.startswith("TP")
    ),
    "0.90 fixture pins only, before carrier",
)
assert min(t[0] for t in clearance.values()) > 0, clearance
out = {
    "revision": D["revision"],
    "mounts": mounts,
    "flush_boss_control": rounded(R["H1"].distance(rear["C19"]) - 3.7),
    "clearance": clearance,
    "wire": wire,
    "ribbon": ribbon,
    "stack": {
        "pack_z": tray_z,
        "pack_height": pack_thick,
        "rear_cart_axis": axis_z,
        "case_without_walls_rear": axis_z + 6,
        "socket_xy": [round(i, 6) for i in socket.bounds],
        "cart_xy": [round(i, 6) for i in cart.bounds],
    },
    "sample_verified": False,
    "order": "HOLD",
}
Path("integration.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
print(
    "4 low heads, recessed bosses, actuators, guided air, ribbon and tray nominal checks; real fit not proven"
)
