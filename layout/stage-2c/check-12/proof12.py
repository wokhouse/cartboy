"""Trace the saved copper as geometry. Recover plated joins before assigning names."""

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import shapely as sh
from films import read_plot
from shapely import LineString, Point

layers = ("F", "B", "In2", "In1")


def measure(data):
    d = defaultdict(Counter)
    for n, l, w, p, q in data["tracks"]:
        t = d[n]
        if l == 4:
            t["vias"] += 1
            continue
        length = math.dist(p, q)
        t[layers[l]] += length
        t["length"] += length
        t["segments"] += 1
        t["under_0.15"] += length < 0.15
        t["non45"] += (
            min(
                abs(p[0] - q[0]),
                abs(p[1] - q[1]),
                abs(abs(p[0] - q[0]) - abs(p[1] - q[1])),
            )
            > 2e-6
        )
    keys = ["length", *layers, "segments", "vias", "under_0.15", "non45"]
    with open("lengths.csv", "w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["net", *keys])
        for name, v in sorted(d.items()):
            wr.writerow([name, *[round(v[k], 6) for k in keys]])
    return {k: round(sum(v[k] for v in d.values()), 6) for k in keys}


def check(data):
    sites = data["sites"]
    obs = data["tracks"]
    vs = [(tuple(p), n) for n, l, w, p, q in obs if l == 4]
    cuts = [(tuple(p), Point(p).buffer(0.15, quad_segs=32), n) for p, n in vs]
    for ref, t in sites.items():
        for a, b, d in t["holes"]:
            p = tuple(round((x + y) / 2, 6) for x, y in zip(a, b))
            g = LineString([a, b]).buffer(d / 2, quad_segs=32)
            cuts.append((p, g, "GND" if ref == "J4" and d == 0.6 and a != b else ""))
    assert len(cuts) == len(vs) + 13 and len(cuts) == len({p for p, _, _ in cuts})
    assert sum(1 for _, _, n in cuts if not n) == 9
    neg = sh.union_all([b for p, b, n in cuts])
    vholes = sh.union_all([g for p, g, _ in cuts[: len(vs)]])

    def film(name):
        return read_plot(Path("svg") / ("Pocket-" + name + ".svg"))

    faces = []
    tree = []
    report = {}
    parents = {}
    for l, layer in enumerate(layers):
        pos, dr, _flashes, tr = film(layer + "_Cu")
        assert len(dr) == len(cuts)
        assert neg.symmetric_difference(sh.union_all(dr)).area < 1e-5
        assert len(tr) == 4 + sum(1 for _, z, *_ in obs if z == l)
        g = sh.union_all(pos).difference(neg)
        parts = list(sh.get_parts(g))
        faces.append(parts)
        tree.append(sh.STRtree(parts))
        for p in parts:
            parents[id(p)] = id(p)
        if l in [0, 1]:
            paste = film(layer + "_Paste")[2]
            mask = film(layer + "_Mask")[2]
            ink = sh.union_all(paste)
            report[layer] = {
                "paste_flashes": len(paste),
                "min_via_bore_to_paste": round(ink.distance(vholes), 5),
                "min_via_bore_to_mask_opening": round(
                    vholes.distance(sh.union_all(mask)), 5
                ),
            }
            # Keep the working paste/bore guard, not just a no-overlap test.
            assert ink.distance(vholes) >= 0.25
            assert sh.union_all(mask).distance(vholes) >= 0.25

    def find(x):
        while parents[x] != x:
            x = parents[x]
        return x

    def loc(l, p):
        hit = tree[l].query(Point(*p), predicate="intersects")
        assert len(hit) == 1, (l, p, len(hit))
        return id(faces[l][hit[0]])

    barrels = {}
    inner = {}
    for p, g, n in cuts:
        if not n:
            continue
        probe = (g.bounds[2] + 0.05, p[1])
        a = [loc(l, probe) for l in range(4)]
        for i in a[1:]:
            parents[find(i)] = find(a[0])
        barrels[p] = a[0]
        inner[p] = a[3]
    comps = defaultdict(set)
    owners = defaultdict(set)
    total = 0
    unique = set()
    for ref, t in sites.items():
        for pad in t["pads"]:
            if not pad["pin"]:
                continue
            p = tuple(pad["pos"])
            name = pad["net"]
            total += 1
            unique.add((ref, pad["pin"]))
            if p in barrels:
                g = barrels[p]
            else:
                g = loc(int(pad["faces"] == "B"), p)
            a = find(g)
            comps[name].add(a)
            owners[a].add(name)
    assert len(unique) == 544 and total == 557 and len(comps) == 128
    assert all(len(v) == 1 for v in comps.values()), {
        k: len(v) for k, v in comps.items() if len(v) > 1
    }
    assert all(len(v) == 1 for v in owners.values()), [
        v for v in owners.values() if len(v) > 1
    ]
    for p, g, n in cuts:
        if n:
            assert {s.split("/")[-1] for s in owners[find(barrels[p])]} == {n}, (p, n)
    testpoints = [
        (3.89, 19.84),
        (4.51, 19.84),
        (10.70, 19.44),
        (12, 24.4),
        (12.8, 24.4),
        (3, 13.4),
        (3, 14.2),
    ]
    main = inner[testpoints[0]]
    ref = next(q for q in faces[3] if id(q) == main)
    report["common_In1_return"] = all(inner[p] == main for p in testpoints)
    if data["revision"] == "2c.12":
        assert report["common_In1_return"]

    # Connectivity alone accepts a return wandering around the display.
    # Require a single drilled polygon even when the board is clipped to
    # the power cell, then expand the window to include the game rail.
    def local(points, top):
        return any(
            all(piece.covers(Point(x + 0.22, y)) for x, y in points)
            for piece in sh.get_parts(
                ref.intersection(sh.box(1, top, 14.25, 26)).buffer(-0.05)
            )
        )

    report["local_cart_return"] = local(testpoints, 11)
    report["local_plus_game_return"] = local(
        testpoints + [(8.53, 3.5), (9.32, 3.5), (3.2, 9.2), (2.4, 9.2)], 2
    )
    if data["revision"] == "2c.12":
        assert report["local_cart_return"] and report["local_plus_game_return"]
    report["link_projection_on_adjacent_In2_mm"] = {}
    for name in ("LINK_P", "LINK_N"):
        line = sh.union_all(
            [LineString([p, q]) for s, z, _, p, q in obs if s == name and z == 1]
        )
        spans = Counter()
        for piece in faces[2]:
            if not line.intersects(piece):
                continue
            contact = owners.get(find(id(piece)), set())
            assert len(contact) == 1
            spans[next(iter(contact)).split("/")[-1]] += line.intersection(piece).length
        spans["clearance"] = line.length - sum(spans.values())
        report["link_projection_on_adjacent_In2_mm"][name] = {
            k: round(v, 4) for k, v in spans.items()
        }
    report["In1_pack_ground_mm2"] = round(ref.area, 4)
    report["projected_outside_pack_ground_mm"] = {
        n: round(
            sum(
                LineString([p, q]).difference(ref).length
                for s, z, _, p, q in obs
                if s == n and z in (0, 1)
            ),
            4,
        )
        for n in ["LINK_P", "LINK_N", "USB_DP", "USB_DM"]
    }
    report.update(
        {
            "pads": total,
            "terminals": len(unique),
            "nets": len(comps),
            "via_barrels": len(vs),
            "physical_connections": len(owners),
        }
    )
    return report


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("requires normal Python")
    data = json.loads(Path("native.json").read_text())
    out = {"revision": data["revision"], "copper": measure(data), "films": check(data)}
    Path("report.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(out)
