"""Measure the saved board. Padding, projected access and unrouted nets are separate."""

import csv
import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from shapely import LineString, Point, Polygon, box, union_all
from shapely.affinity import rotate, translate


def table(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def emit(path, rows):
    with open(path, "w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def rnd(v):
    return round(float(v), 5)


def measure():
    data = json.loads(Path("readback.json").read_text())
    sites = data["sites"]
    profile = box(0, 0, 94, 132)
    mods = {
        r["model"]: box(*[float(r[t]) for t in ("xmin", "ymin", "xmax", "ymax")])
        for r in table("models.csv")
    }
    assert set(mods) == {r["model"] for r in sites.values() if r["model"]}
    courts = {}
    bodies = {}
    foot = {}
    parts = {}
    nets = defaultdict(list)
    lands = {}
    ids = {}
    drills = []
    centers = defaultdict(list)
    for r, s in sites.items():
        courts[r] = box(*s["court"])
        allpads = []
        for t in s["pads"]:
            name = t["net"]
            p = t["pin"]
            uid = t["id"]
            assert uid not in ids
            polys = [Polygon(outer, holes) for outer, *holes in t["poly"]]
            poly = union_all([g if g.is_valid else g.buffer(0) for g in polys])
            assert not poly.is_empty and poly.area > 0
            allpads.append(poly)
            lands[uid] = poly
            ids[uid] = (r, p, name)
            nets[name].append(uid)
            centers[r + "." + p].append(t["pos"])
        for x, y, d in s["holes"]:
            drills.append((r, Point(x, y).buffer(d / 2)))
        if s["model"]:
            body = translate(
                rotate(mods[s["model"]], -s["deg"], origin=(0, 0)), *s["xy"]
            )
            bodies[r] = body
            allpads.append(body)
        foot[r] = union_all(allpads)
        parts[r] = foot[r].bounds
        assert courts[r].buffer(0.01).covers(foot[r]), (r, parts[r], courts[r].bounds)
    assert len(ids) == 577 and len(nets) == 128 and len(bodies) == 118
    native = json.loads(Path("drc.json").read_text())
    assert not (
        native["violations"] or native["schematic_parity"] or native["ignored_checks"]
    )
    assert set(native["included_severities"]) == {"error", "warning", "exclusion"}
    # A repeated pad number need not mean an extra gap. Count connected pieces of metal.
    bynet = Counter()
    for gap in native["unconnected_items"]:
        assert gap["type"] == "unconnected_items" and len(gap["items"]) == 2
        a, b = [ids[i["uuid"]][2] for i in gap["items"]]
        assert a == b
        bynet[a] += 1
    expected = {}
    for n, idlist in nets.items():
        joined = union_all([lands[t] for t in idlist])
        expected[n] = len(getattr(joined, "geoms", [joined])) - 1
    assert expected == {n: bynet[n] for n in nets}, [
        (k, v, bynet[k]) for k, v in expected.items() if v != bynet[k]
    ]
    exceptions = []
    normal = []
    for a, b in combinations(lands, 2):
        r, p, n = ids[a]
        s, q, m = ids[b]
        if n == m:
            continue
        gap = lands[a].distance(lands[b])
        if gap < 0.15999:
            assert r == s == "U105" and abs(gap - 0.15) < 1e-5
            exceptions.append(sorted((int(p), int(q))))
        else:
            normal.append(gap)
    assert sorted(exceptions) == [[i, i + 1] for i in [1, 2, 3, 4, 6, 7, 8, 9]]
    edges = min(land.distance(profile.boundary) for land in lands.values())
    assert edges >= 0.49999
    assert all(profile.covers(p) for p in lands.values())

    def gaps(geometry):
        return sorted(
            (rnd(geometry[a].distance(geometry[b])), a, b)
            for a, b in combinations(geometry, 2)
        )

    square = gaps(courts)
    actual = gaps(foot)
    hits = [g for g in square + actual if g[0] <= 0]
    assert not hits, hits
    chip = {
        a: min((rnd(bodies[a].distance(bodies[b])), b) for b in bodies if b != a)
        for a in ["U101", "U105", "U106"]
    }
    assert min(d[0] for d in chip.values()) >= 1.016, chip

    # The outer box includes space between groups. A union cannot double-count it.
    def summary(g, refs):
        fitted = sum(sites[r]["fit"] == "fit" for r in refs)
        b = union_all([courts[r] for r in refs])
        a = union_all([foot[r] for r in refs])
        x, y, u, v = a.bounds
        m = [
            ",".join(r for r in refs if abs(parts[r][i] - z) < 1e-5)
            for i, z in enumerate(a.bounds)
        ]
        return dict(
            name=g,
            fit=fitted,
            bare=len(refs) - fitted,
            width_mm=rnd(u - x),
            height_mm=rnd(v - y),
            left=rnd(x),
            top=rnd(y),
            right=rnd(u),
            bottom=rnd(v),
            left_ref=m[0],
            top_ref=m[1],
            right_ref=m[2],
            bottom_ref=m[3],
            court_width_mm=rnd(b.bounds[2] - b.bounds[0]),
            court_height_mm=rnd(b.bounds[3] - b.bounds[1]),
            body_and_pad_union_mm2=rnd(a.area),
            court_boxes_union_mm2=rnd(b.area),
            refs=" ".join(refs),
        )

    top = defaultdict(list)
    cells = defaultdict(list)
    for r, s in sites.items():
        top[s["group"]].append(r)
        cells[
            s["subgroup"]
            or {
                "SW1": "03b game switch",
                "J102": "07b pack socket",
                "D101": "11b indicator",
            }.get(r, s["group"])
        ].append(r)
    for name, groups in [("dimensions", top), ("cells", cells)]:
        emit(name + ".csv", [summary(g, groups[g]) for g in sorted(groups)])
    # Local pin-to-pin screens compare the two placements without routing either one.
    old = {s["ref"]: s for s in table("seed.csv")}
    assert set(old) == set(sites)

    def original(pin):
        r = pin.split(".")[0]
        now = sites[r]
        first = old[r]
        (p,) = centers[pin]
        x, y = now["xy"]
        a = math.radians(now["deg"] - float(first["deg"]))
        c = math.cos(a)
        s = math.sin(a)
        dx, dy = p[0] - x, p[1] - y
        return float(first["x_mm"]) + dx * c - dy * s, float(
            first["y_mm"]
        ) + dx * s + dy * c

    before = []
    after = []
    local = table("pairs.csv")
    assert len(local) == 60
    for row in local:
        a, b = row["from_pin"], row["to_pin"]
        for pin in (a, b):
            r, p = pin.split(".")
            assert (r, p, row["net"]) in ids.values()
        i = rnd(math.dist(original(a), original(b)))
        v = rnd(math.dist(centers[a][0], centers[b][0]))
        assert i == float(row["initial_mm"]) and v == float(row["study_mm"]), (
            a,
            b,
            i,
            v,
        )
        assert v <= i or (a, b) in {("U1.53", "C13.1"), ("U1.54", "C14.1")}
        before.append(i)
        after.append(v)

    def distance_check(pin1, pin2):
        assert len(centers[pin1]) == len(centers[pin2]) == 1
        return [
            rnd(math.dist(original(pin1), original(pin2))),
            rnd(math.dist(centers[pin1][0], centers[pin2][0])),
        ]

    comparison = {
        key: distance_check(*key.split())
        for key in (
            "SW1.2 U2.12",
            "J102.1 U101.6",
            "J102.1 U2.10",
            "J2.6 R6.2",
            "U103.25 U7.1",
            "U1.12 U7.5",
            "U104.2 U103.20",
        )
    }
    # Front and rear reservations are drawings, not copper keepouts or a height check.
    guides = data["guides"]
    lanes = []
    mechanical = {}
    for layer, kind, a, b in guides:
        if layer == "Edge.Cuts" or kind == "Line":
            continue
        geom = (
            box(*a, *b)
            if kind == "Rect"
            else Point(a).buffer(math.dist(a, b), quad_segs=64)
        )
        mechanical[(layer, a[0], a[1], b[0])] = geom

    def zone(x, y, u, z="Face-study"):
        return mechanical[z, x, y, u]

    def lane(label, geom, skip=(), geom2=None):
        options = geom2 if geom2 is not None else courts.items()
        gap, n = min((rnd(geom.distance(q)), r) for r, q in options if r not in skip)
        assert gap > 0, (label, n, gap)
        lanes.append(dict(lane=label, nearest=n, gap_mm=gap))

    panel = zone(39.24, 4.14, 70.76)
    flex = zone(47.25, 37.86, 62.75)
    speaker = zone(62, 78, 92)
    tray = zone(37, 9, 70, "Rear-study")
    lane("panel", panel)
    lane("flex approach", flex, ["J2"])
    lane("speaker", speaker)
    lane("pack access", zone(9, 15, 21), ["J102"])
    lane("light pipe", zone(8.5, 0, 11.5), ["D101"])
    air = zone(15.5, 2.91, 20.5)
    vent = zone(15.5, 2.91, 20.5, "Rear-study")
    lane("pressure", air, ["U104"])
    lane("rear vent", vent, ["U104"], drills + [("tray", tray)])
    lane("rear tray", tray, [], drills + [("vent", vent)])
    probes = [r for r in sites if r.startswith("TP")]
    test = union_all([Point(sites[r]["xy"]).buffer(1) for r in probes])
    lane("probe heads", test, probes)
    caps = {}
    for i in range(2, 10):
        r = "SW" + str(i)
        x, y = sites[r]["xy"]
        caps[r] = zone(x, y, x + (5 if i in [6, 7] else 4))
    lane(
        "key caps",
        union_all(list(caps.values())),
        list(caps),
        list(courts.items()) + [("speaker", speaker), ("panel", panel)],
    )
    assert (
        min(
            q.distance(t)
            for t in caps.values()
            for q in [profile.boundary, speaker, test]
        )
        > 0
    )
    assert gaps(caps)[0][0] > 0 and speaker.disjoint(panel) and speaker.disjoint(test)
    assert all(
        profile.covers(t)
        for t in [panel, flex, speaker, tray, vent, air, *caps.values()]
    )
    tool = zone(27, -18, 43)
    assert tool.disjoint(profile)
    for r, space in [
        ("J4", zone(-30, 56.5, -0.7)),
        ("SW1", zone(-7, 15, -1)),
        ("J5", zone(94.2, 42, 113)),
    ]:
        assert space.disjoint(profile) and all(
            space.disjoint(g) for t, g in courts.items() if t != r
        )
    # A chord crossing is a planning warning, not a track or a routing failure.
    spans = []
    for n, uids in sorted(nets.items()):
        owners = sorted({ids[uid][0] for uid in uids})
        pos = [
            (r + "." + p, xy)
            for uid in uids
            for r, p, _ in [ids[uid]]
            for xy in centers[r + "." + p]
        ]
        if len(owners) < 2:
            continue
        (length, a, b, x, y) = max(
            (math.dist(x, y), a, b, x, y)
            for (a, x), (b, y) in combinations(pos, 2)
            if a.split(".")[0] != b.split(".")[0]
        )
        chord = LineString([x, y])
        collisions = sorted(
            r for r, p in foot.items() if r not in owners and p.intersects(chord)
        )
        spans.append(
            dict(
                net=n,
                contacts=len(uids),
                chord_mm=rnd(length),
                pin_a=a,
                pin_b=b,
                groups=" ".join(sorted({sites[o]["group"][:2] for o in owners})),
                other_sites_on_chord=" ".join(collisions),
                opens=bynet[n],
            )
        )
    emit("spans.csv", spans)
    occupied = union_all(list(foot.values()))
    pads = union_all(list(courts.values())).intersection(profile)
    measures = dict(
        initial_and_final_centers_mm=comparison,
        placement_clashes=hits,
        uncut_opens=sum(expected.values()),
        nondefault_gaps=len(exceptions),
        min_other_copper_mm=rnd(min(normal)),
        min_edge_copper_mm=rnd(edges),
        min_box_gap_mm=square[0][0],
        closest_courts=square[0][1:],
        min_body_land_gap_mm=actual[0][0],
        closest_body_land=actual[0][1:],
        leadless_body_gap=chip,
        air_bore_xy_mm=sites["U104"]["holes"][0][:2],
        trial_area_mm2=profile.area,
        footprints_mm2=rnd(occupied.intersection(profile).area),
        court_boxes_on_board_mm2=rnd(pads.area),
        outside_court_boxes_mm2=rnd(profile.area - pads.area),
        trial_lanes=lanes,
        nearest_caps=gaps(caps)[0],
        socket_tool_to_edge_mm=rnd(tool.distance(profile)),
        shorter=sum(i > j for i, j in zip(before, after)),
        longer=sum(i < j for i, j in zip(before, after)),
        unchanged=sum(i == j for i, j in zip(before, after)),
        worst_initial_mm=max(before),
        worst_study_mm=max(after),
        local_initial_total_mm=rnd(sum(before)),
        local_study_total_mm=rnd(sum(after)),
    )
    Path("measures.json").write_text(
        json.dumps(measures, indent=2, sort_keys=True) + "\n"
    )
    Path("view-data.json").write_text(
        json.dumps(
            {
                r: dict(bounds=parts[r], body=bodies[r].bounds if r in bodies else None)
                for r in sites
            },
            sort_keys=True,
        )
    )
    print(
        "checked",
        len(sites),
        "sites,",
        len(ids),
        "numbered pads,",
        len(spans),
        "multi-part nets,",
        len(lanes),
        "access screens",
    )


if __name__ == "__main__":
    measure()
