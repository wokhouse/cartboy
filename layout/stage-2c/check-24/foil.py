"""Read all six actual positive and negative plots, then join only at plated walls."""

import collections
import json
import re
import sys
from pathlib import Path

import shapely as sh
from shapely import LineString, Point, box, union_all

sys.path.insert(0, str(Path(sys.argv[1]).resolve().parent / "stage-2a/vape-14"))
from collections import defaultdict

from films import read_plot

layers = ["F", "In2", "In3", "B", "In1", "In4"]
names = "FIJBXY"
refs = {"F": "In1", "B": "In4"}


def load(f):
    return json.loads(Path(f).read_text())


def write(name, o):
    Path(name).write_text(json.dumps(o, sort_keys=True, indent=2) + "\n")


def plot(ly, what="Cu"):
    a, b, _, _ = read_plot(Path(f"svg/Pocket-{ly}_{what}.svg"))
    positive = union_all(a)
    negative = union_all(b)
    return positive.difference(negative), negative


def holes(plated):
    data = []
    tools = {}
    for s in (
        Path("drills/Pocket-" + ("PTH" if plated else "NPTH") + ".drl")
        .read_text()
        .splitlines()
    ):
        if s.startswith("T"):
            if "C" in s:
                tool, d = s.split("C")
                tools[tool] = float(d)
            else:
                d = tools[s]
        if not s.startswith("X"):
            continue
        pts = [
            (round(float(x) - 100, 5), round(-float(y) - 35, 5))
            for x, y in re.findall("X([.0-9]+)Y(-[.0-9]+)", s)
        ]
        assert len(pts) == 1 or len(pts) == 2 and "G85" in s
        core = Point(pts[0]) if len(pts) == 1 else LineString(pts)
        data.append((core.buffer(d / 2, quad_segs=32), d, core))
    return data


class Graph:
    def __init__(self, metal):
        self.metal = metal
        self.ind = {}
        self.objs = {}
        self.roots = {}
        self.joints = []
        for l, m in metal.items():
            self.objs[l] = [x for x in sh.get_parts(m) if x.area > 1e-6]
            self.ind[l] = sh.STRtree(self.objs[l])

    def root(self, a):
        while a in self.roots:
            b = self.roots[a]
            self.roots[a] = self.roots.get(b, b)
            a = b
        return a

    def locate(self, l, p):
        z = self.ind[l].query(p, predicate="intersects")
        return [(l, int(i)) for i in z]

    def stitch(self, pths):
        for i, (h, d, core) in enumerate(pths):
            at = h.buffer(0.012)
            nodes = [v for l in self.metal for v in self.locate(l, at)]
            if len(nodes) < 2:
                continue
            for v in nodes[1:]:
                a, b = self.root(v), self.root(nodes[0])
                if a != b:
                    self.roots[a] = b
            self.joints.append((h, nodes))

    def circuits(self, pads, check=True):
        self.netparts = defaultdict(lambda: defaultdict(list))
        self.owners = defaultdict(set)
        self.attach = {}
        for i, (p, n, l, b, c, e, dr, pt) in enumerate(pads):
            if not n:
                continue
            for s in "FB" if l == "*" else l:
                a = Point(pt) if not dr else box(*b).buffer(-0.025)
                hit = self.locate(s, a)
                if not hit and p == "U104.4":
                    hit = self.locate(s, Point(15.7, 53.4))
                assert len(hit) == 1, (p, s, pt, hit)
                g = self.root(hit[0])
                self.attach[i, s] = g
                self.netparts[n][g].append([p, s, *pt])
                self.owners[g].add(n)
        return {n: len(v) for n, v in self.netparts.items() if len(v) > 1}, [
            sorted(z) for z in self.owners.values() if len(z) > 1
        ]


def board():
    copper = {}
    dr = {}
    for l in layers:
        copper[l], dr[l] = plot(l)
    ph = holes(True)
    nh = holes(False)
    holefilm = union_all([d[0] for d in ph + nh])
    assert len(nh) == 9 and sum(int(t[1] != 0.3) for t in ph) == 4
    for k, v in dr.items():
        assert holefilm.symmetric_difference(v).area < 0.025, (
            k,
            holefilm.symmetric_difference(v).area,
        )
    g = Graph(copper)
    g.stitch(ph)
    return g, ph, nh


def snapshot(g, ph, nh, pads):
    opens, shorts = g.circuits(pads)
    nets = g.netparts
    print(
        "contacts",
        sum(bool(n) for _, n, *_ in pads),
        len(nets),
        "nets",
        len(g.owners),
        "groups",
        len(opens),
        len(shorts),
        "faults",
        list(opens.items())[:8],
        shorts[:4],
    )
    ground = sorted(nets["GND"].values(), key=len, reverse=True)
    write("gaps.json", ground)
    if len(ground) > 1:
        print(
            "unjoined grounds", [[z[0] for z in line[:3]] for line in ground[1:]][:23]
        )
    return opens, shorts


if __name__ == "__main__":
    g, ph, nh = board()
    pads = load(sys.argv[2])["pads"]
    issues = snapshot(g, ph, nh, pads)

USB = ["USB_N", "USB_P", "USB_DM", "USB_DP", "LINK_N", "LINK_P"]


def check(g, ph, nh, pads, routes):
    pths = [(h, d, core) for h, d, core in ph if d == 0.30]
    barrels = union_all([h for h, d, core in pths])
    via_pts = [t[2] for t in pths]
    via_count = len(via_pts)
    via_map = {tuple(p[0]): n for n, l, w, p in routes if l == "V"}
    assert sorted(via_map) == sorted((round(p.x, 6), round(p.y, 6)) for p in via_pts)
    assert len([n for r, n, *z in pads if n]) == 557 and len(g.netparts) == 128
    assert all(len(k) == 1 for k in g.owners.values()) and len(g.owners) == 128
    named = {(p, n) for p, n, *_ in pads if n}
    assert len(named) == 544
    info = {
        "vias": via_count,
        "plated_slots": len(ph) - via_count,
        "nonplated": len(nh),
        "terminals": len(named),
        "land_count": 557,
        "groups": len(g.owners),
        "windows": {},
        "references": {},
        "centerline_mm": {},
        "usb": {},
        "lengths": {},
    }
    conductors = {}
    for l in layers:
        for i, shape in enumerate(g.objs[l]):
            for n in g.owners.get(g.root((l, i)), ()):
                conductors.setdefault((l, n), []).append(shape)
    ground = {l: union_all(conductors[l, "GND"]) for l in layers}
    targets = [
        "SYS",
        "SYS_3V3",
        "PACK",
        "GND",
        "CTRL_3V3",
        "CORE_1V1",
        "VBUS",
        "SW",
        "OUT",
    ]
    for n in targets:
        size = collections.Counter()
        for name, l, w, p in routes:
            if name == n and l != "V":
                size[float(w)] += LineString(p).length
        info["lengths"][n] = {
            str(w): round(length, 4) for w, length in sorted(size.items())
        }
    print("GND areas", {k: round(v.area, 1) for k, v in ground.items()})
    for side in "FB":
        for what in ("Mask", "Paste"):
            a, _neg, _fl, _st = read_plot(Path(f"svg/Pocket-{side}_{what}.svg"))
            shapes = union_all(a)
            gap = barrels.distance(shapes)
            info["windows"][side + "_" + what] = round(gap, 6)
            print(side, what, len(a), "via bore gap", round(gap, 6))
        reference = ground[refs[side]]
        exposure = 0
        outside = 0
        by_net = defaultdict(float)
        for n, l, w, p in routes:
            if l != side or n == "GND":
                continue
            line = LineString(p)
            r = line.difference(reference)
            exposure += r.length
            if not r.is_empty:
                by_net[n] += r.length
        for n, loss in by_net.items():
            keep = union_all(
                [
                    Point(v).buffer(0.65, quad_segs=40)
                    for v, z in via_map.items()
                    if z == n
                ]
            )
            m = union_all(
                [LineString(p) for a, l, w, p in routes if a == n and l == side]
            )
            outside += m.difference(keep).difference(reference).length
        info["references"][side] = {
            "raw_unbacked_mm": round(exposure, 5),
            "beyond_own_exits_mm": round(outside, 5),
        }
        for n in USB:
            z = [LineString(p) for a, l, w, p in routes if a == n and l == side]
            if not z:
                continue
            assert all(
                w == 0.18 and l in "FB" for a, l, w, p in routes if a == n and l != "V"
            )
            keep = union_all(
                [
                    Point(v).buffer(0.65, quad_segs=40)
                    for v, u in via_map.items()
                    if u == n
                ]
            )
            s = union_all(z)
            strip = s.buffer(0.09, quad_segs=48).difference(keep)
            slack = strip.distance(reference.boundary)
            loss = strip.difference(reference).area
            info["usb"][n + "-" + side] = {
                "track_mm": round(s.length, 6),
                "outside_mm2": round(loss, 7),
                "min_clearance_mm": round(slack, 6),
                "stress_mm2": round(strip.difference(reference.buffer(-0.05)).area, 7),
            }
            if loss > 0 or slack < 0.05:
                print(
                    "USB check",
                    n,
                    side,
                    slack,
                    loss,
                    "missing at",
                    strip.difference(reference.buffer(-0.05)).bounds,
                )
    for l, ref in [("I", "J"), ("J", "I")]:
        t = union_all(
            [LineString(p) for n, k, w, p in routes if n == "TS_ADC" and k == l]
        )
        a = union_all([LineString(p) for n, k, w, p in routes if n == "A" and k == ref])
        info["centerline_mm"][l] = {
            "common": round(t.intersection(a).length, 5),
            "within_0.32": round(t.intersection(a.buffer(0.32)).length, 5),
            "overlap_mm2": round(t.buffer(0.08).intersection(a.buffer(0.08)).area, 5),
        }
    print("selector", info["centerline_mm"], "reference", info["references"])
    write("screen.json", info)


if __name__ == "__main__" and len(sys.argv) > 3:
    check(g, ph, nh, pads, load(sys.argv[3]))
