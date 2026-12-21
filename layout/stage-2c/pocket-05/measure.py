"""Measure the saved board. Padding, projected access and unrouted nets are separate."""

import csv
import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from shapely import LineString, Point, Polygon, box, union_all
from shapely.affinity import rotate, scale, translate

from flex import check, checkslot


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
    W, H = 34.5, 56.733333
    slot = checkslot(data)
    outer = box(0, 0, W, H)
    profile = outer.difference(slot)
    layers = {}
    side = {r: s["face"] for r, s in sites.items()}
    height = {i["model"]: float(i["top"]) for i in table("models.csv")}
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
            layers[uid] = set(t["faces"])
            if p:
                nets[name].append(uid)
            centers[r + "." + p].append(t["pos"])
        for a, b, d in s["holes"]:
            path = Point(a) if a == b else LineString([a, b])
            drills.append((r, path.buffer(d / 2, quad_segs=64)))
        if s["model"]:
            body = translate(
                rotate(
                    scale(
                        mods[s["model"]],
                        yfact=-1 if side[r] == "B" else 1,
                        origin=(0, 0),
                    ),
                    -s["deg"],
                    origin=(0, 0),
                ),
                *s["xy"],
            )
            bodies[r] = body
            allpads.append(body)
        foot[r] = union_all(allpads)
        parts[r] = foot[r].bounds
        assert courts[r].buffer(0.01).covers(foot[r]), (r, parts[r], courts[r].bounds)
    assert len(ids) == 563 and len(nets) == 128 and len(bodies) == 118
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
    assert (
        len(drills) == 9
        and len(lands) == 563
        and sum(bool(p) for r, p, n in ids.values()) == 557
    )
    assert Counter(r for r, p, n in ids.values() if not p) == {"SW1": 4, "J102": 2}
    assert Counter(r for uid, (r, p, n) in ids.items() if len(layers[uid]) == 2) == {
        "J4": 4
    }

    # Count connected metal separately on each side. One plated land joins its two projections.
    def components(uids):
        rest = set(uids)
        count = 0
        while rest:
            frontier = [rest.pop()]
            count += 1
            while frontier:
                u = frontier.pop()
                block = {
                    v
                    for v in rest
                    if (layers[v] & layers[u]) and lands[v].intersects(lands[u])
                }
                rest -= block
                frontier.extend(block)
        return count

    expected = {n: components(v) - 1 for n, v in nets.items()}
    assert expected == {n: bynet[n] for n in nets} and sum(expected.values()) == 421
    normal = []
    exceptions = []
    for a, b in combinations(lands, 2):
        r, p, n = ids[a]
        s, q, v = ids[b]
        if not layers[a] & layers[b] or (n and n == v):
            continue
        d = lands[a].distance(lands[b])
        if d < 0.15999:
            assert r == s == "U105" and abs(d - 0.15) < 1e-5, (r, p, s, q, d)
            exceptions.append(sorted((int(p), int(q))))
        else:
            normal.append((rnd(d), r + "." + p, s + "." + q))
    assert sorted(exceptions) == [[i, i + 1] for i in [1, 2, 3, 4, 6, 7, 8, 9]]
    edge = min(
        (rnd(v.distance(profile.boundary)), *ids[u][:2]) for u, v in lands.items()
    )
    assert edge[0] >= 0.5 and all(profile.covers(p) for p in lands.values())

    def nearest(g):
        return min(
            (rnd(g[i].distance(g[j])), i, j)
            for i, j in combinations(g, 2)
            if side[i] == side[j]
        )

    square = nearest(courts)
    actual = nearest(foot)
    assert square[0] > 0 and actual[0] > 0, (square, actual)
    plated = min(
        (rnd(lands[u].distance(foot[q])), r + "." + p, q)
        for u, (r, p, n) in ids.items()
        if len(layers[u]) == 2
        for q in foot
        if side[q] != side[r]
    )
    drillgap = min(
        (rnd(dr.distance(foot[s])), r, s) for r, dr in drills for s in foot if s != r
    )
    assert plated[0] > 0.16 and drillgap[0] > 0.25, (plated, drillgap)
    chips = {
        i: min(
            (rnd(v.distance(bodies[i])), j)
            for j, v in bodies.items()
            if j != i and side[j] == side[i]
        )
        for i in ["U101", "U105", "U106"]
    }
    assert min(v[0] for v in chips.values()) >= 1.016, chips
    setbacks = []
    for r, v in bodies.items():
        x, y, x2, y2 = v.bounds
        external = min(x, y, W - x2, H - y2)
        gap = min(external, v.distance(slot))
        setbacks.append(
            {
                "ref": r,
                "face": side[r],
                "left": rnd(x),
                "top": rnd(y),
                "right": rnd(W - x2),
                "bottom": rnd(H - y2),
                "nearest_mm": rnd(gap),
                "outer_mm": rnd(external),
                "slot_mm": rnd(v.distance(slot)),
                "height": height[sites[r]["model"]],
                "inside_2_5": gap < 2.5,
            }
        )
    emit("setbacks.csv", setbacks)

    def face_union(geom, face):
        return union_all(
            [obj for r, obj in geom.items() if side[r] == face]
        ).intersection(profile)

    def projected_area(z):
        # A through land occupies both faces, but its component owns just one courtyard.
        copper = [v for uid, v in lands.items() if z in layers[uid]]
        part_bodies = [v for r, v in bodies.items() if side[r] == z]
        area = union_all(copper + part_bodies).intersection(profile).area
        # The four remote shell lands lie wholly on board and clear the other footprints.
        other = sum(
            v.area
            for uid, v in lands.items()
            if z in layers[uid] and side[ids[uid][0]] != z
        )
        assert abs(area - face_union(foot, z).area - other) < 1e-5
        return rnd(area)

    assert all(s["deg"] % 90 == 0 for s in sites.values())
    areas = {
        z: {
            "clearance_boxes": rnd(face_union(courts, z).area),
            "bodies_and_lands": projected_area(z),
            "fits": sum(s["fit"] == "fit" and s["face"] == z for s in sites.values()),
        }
        for z in "FB"
    }

    def summary(g, refs):
        fitted = sum(sites[r]["fit"] == "fit" for r in refs)
        b = union_all([courts[r] for r in refs])
        a = union_all([foot[r] for r in refs])
        x, y, u, v = a.bounds
        m = [
            ",".join(r for r in refs if abs(parts[r][i] - z) < 1e-5)
            for i, z in enumerate(a.bounds)
        ]
        return {
            "name": g,
            "front": sum(side[r] == "F" for r in refs),
            "rear": sum(side[r] == "B" for r in refs),
            "fit": fitted,
            "bare": len(refs) - fitted,
            "width_mm": rnd(u - x),
            "height_mm": rnd(v - y),
            "left": rnd(x),
            "top": rnd(y),
            "right": rnd(u),
            "bottom": rnd(v),
            "left_ref": m[0],
            "top_ref": m[1],
            "right_ref": m[2],
            "bottom_ref": m[3],
            "court_width_mm": rnd(b.bounds[2] - b.bounds[0]),
            "court_height_mm": rnd(b.bounds[3] - b.bounds[1]),
            "projected_union_mm2": rnd(a.area),
            "projected_boxes_mm2": rnd(b.area),
            "refs": " ".join(refs),
        }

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
    pairs = []

    def center(tag):
        (a,) = centers[tag]
        return a

    for c in table("../pocket-04/pairs.csv"):
        a, b = c["from_pin"], c["to_pin"]
        n = c["net"]
        for p in [a, b]:
            assert (*p.split("."), n) in ids.values()
        previous = float(c["new_mm"])
        next_gap = rnd(math.dist(center(a), center(b)))
        assert side[a.split(".")[0]] == side[b.split(".")[0]]
        pairs.append(
            {
                "from_pin": a,
                "to_pin": b,
                "net": n,
                "prior_mm": previous,
                "new_mm": next_gap,
                "change_mm": rnd(next_gap - previous),
            }
        )
    assert len(pairs) == 60
    emit("pairs.csv", pairs)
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
            {
                "net": n,
                "contacts": len(uids),
                "chord_mm": rnd(length),
                "pin_a": a,
                "pin_b": b,
                "groups": " ".join(sorted({sites[o]["group"][:2] for o in owners})),
                "projected_on_chord": " ".join(collisions),
                "faces": "".join(sorted({side[r] for r in owners})),
                "opens": bynet[n],
            }
        )
    emit("spans.csv", spans)
    # All projected access checks start from the reopened native user-layer guides.
    guides = data["guides"]

    def rect(z, x1, y1, x2, y2):
        layer = "Face-study" if z == "F" else "Rear-study"
        assert guides.count([layer, "Rect", [x1, y1], [x2, y2]]) == 1, (
            layer,
            x1,
            y1,
            x2,
            y2,
        )
        return box(x1, y1, x2, y2)

    def pos(r):
        return sites[r]["xy"]

    def disk(r, rad, z):
        x, y = pos(r)
        assert guides.count([z, "Circle", [x, y], [round(x + rad, 6), y]]) == 1
        return Point(x, y).buffer(rad, quad_segs=128)

    panel = rect("F", 1.49, 1.93, 33.01, 35.65)
    active = rect("F", 3.38, 3.38, 31.12, 31.12)
    assert panel.contains(active) and profile.contains(panel)
    vent = rect("F", 12.5, 39.64, 16.50, 43.78)
    light = rect("F", 0.85, -0.85, 3.95, 3.05)
    shoulder = rect("F", 5.4, 35.65, 29.30, 38.65)
    tray = rect("B", 0.6, 1.2, 26.6, 34.2)
    speaker = rect("B", 22.5, 38, 33.5, 53)
    flex = rect("B", 8.90, 25.60, 26.10, 37.75)
    latch = rect("B", 7.3, 22.60, 27.2, 25.60)
    air = rect("B", 12.75, 39.74, 16.6, 44.69)
    leads = rect("B", 3.22, 11.02, 6.51, 18.15)
    usb = rect("B", -18, 22.95, -0.55, 39.95)
    card = rect("F", 34.70, 17.7, 51.2, 31.7)
    slide = rect("F", 35.35, 32.35, 39.0, 41.35)
    keys = [rect("F", -2, pos(r)[1] - 2, 0.35, pos(r)[1] + 2) for r in ["SW8", "SW9"]]
    tools = [disk(s, 0.6, "Rear-study") for s in ["SW10", "SW11"]]
    assert profile.contains(tray) and outer.contains(speaker)
    assert all(leads.contains(courts[r]) for r in ("P101", "P102"))
    assert air.contains(courts["U104"]) and light.contains(courts["D101"])
    (bore,) = [v for r, v in drills if r == "U104"]
    assert vent.contains(bore) and air.contains(bore)
    assert all(
        pos(r)[1] == y
        for r, y in [("SW10", 11.05), ("SW11", 18.15), ("SW8", 9.25), ("SW9", 17.5)]
    )
    x, y = pos("SW2")[0], pos("SW4")[1]
    # The native cross uses independent segments, not the whole bounding rectangle.
    from shapely.ops import polygonize

    lines = [
        LineString([u, v])
        for n, k, u, v in guides
        if n == "Face-study" and k == "Line" and u[1] > 39
    ]
    (cross,) = polygonize(lines)
    assert len(lines) == 12
    ideal = union_all(
        [
            box(x - 7.2, y - 2.6, x + 7.2, y + 2.6),
            box(x - 2.6, y - 7.2, x + 2.6, y + 7.2),
        ]
    )
    assert cross.symmetric_difference(ideal).area < 1e-9
    for r in ["SW2", "SW3", "SW4", "SW5"]:
        assert cross.contains(Point(pos(r)).buffer(0.75))
    # Two perpendicular presses. Worst height and lateral play are trial allowances, not specs.
    slope = 0.35 / 4.65
    raw = math.hypot(7.2, 2.6) * (1 - math.sqrt(1 - 2 * slope**2)) + 4.3 * slope + 0.12
    bound = math.ceil(raw * 100) / 100
    # Expand both arms per axis, not a radial fillet that misses diagonal motion.
    swept = union_all(
        [
            box(x - 7.2 - bound, y - 2.6 - bound, x + 7.2 + bound, y + 2.6 + bound),
            box(x - 2.6 - bound, y - 7.2 - bound, x + 2.6 + bound, y + 7.2 + bound),
        ]
    )
    for r in ("SW6", "SW7"):
        disk(r, 3.3, "Face-study")
    a, b = [Point(pos(s)).buffer(3.5, quad_segs=128) for s in ("SW6", "SW7")]
    access = {}

    def near(tag, g, z="", skip=(), **more):
        others = {r: v for r, v in courts.items() if side[r] == z and r not in skip}
        if z:
            others.update(
                {
                    r + " drill " + str(j): v
                    for j, (r, v) in enumerate(drills)
                    if r not in skip
                }
            )
            others.update(
                {
                    ids[k][0] + "." + ids[k][1] + ":" + k: v
                    for k, v in lands.items()
                    if z in layers[k] and side[ids[k][0]] != z and ids[k][0] not in skip
                }
            )
        others.update(more)
        d, ref = min((g.distance(v), r) for r, v in others.items())
        assert d > 0, (tag, ref, d)
        access[tag] = [rnd(d), ref]

    for t in [a, b, swept]:
        assert profile.contains(t)
    near("cross vs keys", swept, A=a, B=b)
    near("cross vs panel", swept, panel=panel)
    near("cross vs parts", swept, "F", ["SW2", "SW3", "SW4", "SW5"])
    near("cross vs edge", swept, edge=profile.boundary)
    near("action vs parts", union_all([a, b]), "F", ["SW6", "SW7"], panel=panel)
    near("action vs edge", union_all([a, b]), edge=profile.boundary)
    near("action pair", a, B=b)
    near("pinholes vs tray", union_all(tools), tray=tray, speaker=speaker)
    near(
        "pinholes vs parts",
        union_all(tools),
        "B",
        ["SW10", "SW11"],
        leads=leads,
        latch=latch,
        air=air,
        flex=flex,
    )
    near("pinholes", tools[0], reset=tools[1])
    # Reach from the edge through the maximum pretravel, with 0.30 mm inward stress.
    y0, y1 = [pos(r)[1] for r in ("SW8", "SW9")]
    key_paths = union_all([box(-2, u - 2, 0.4, u + 2) for u in [y0, y1]])
    near("menu vs parts", key_paths, "F", ["SW8", "SW9"])
    near("menu vs plug", key_paths, plug=box(-18, 22.95, 0, 39.95))
    near("menu pair", keys[0], start=keys[1])
    near("sd vs game", card, slide=slide)
    near("usb approach", usb, "B", ["J4"])
    near("card approach", card, "F", ["J5"])
    near("game approach", slide, "F", ["SW1"])
    near("flex entry", latch, "B", leads=leads)
    near("ribbon vs leads", flex, leads=leads, air=air)
    near("cross vs vent", swept, vent=vent)
    near("slot vs moving controls", slot, keys=swept, A=a, B=b)
    near("cross vs shoulder", swept, root=shoulder)
    # Low components below the departing tail require a separate check in section.
    near("front root", shoulder, light=light, vent=vent)
    under = [
        (height[s["model"]], r)
        for r, s in sites.items()
        if side[r] == "F" and s["model"] and shoulder.intersects(courts[r])
    ]
    assert min(3.05 - t for t, r in under) > 0.35
    access["front shoulder seat"] = [rnd(3.05 - max(under)[0]), max(under)[1]]
    near("air", air, "B", ["U104"], leads=leads, tray=tray)
    near("vent", vent, "F", ["U104"], panel=panel, root=shoulder)
    near("light", light, "F", ["D101"], root=shoulder)
    # The pipe turns under the panel. Only its exit needs to clear the mask in projection.
    assert height[sites["D101"]["model"]] < 1 and panel.intersects(light)
    near(
        "optical exit",
        Point(2.4, -0.005).buffer(0.64),
        mask=box(1.49, 1.49, 33.01, 33.01),
    )
    near("pack vs speaker", tray, speaker=speaker)
    near("pack vs audio", tray, J3=courts["J3"])
    near(
        "load leads",
        leads,
        "B",
        ["P101", "P102"],
        air=air,
        flex=flex,
        latch=latch,
    )
    # Wires and pack share x/y in both trials. Stack checks follow the individual site checks.
    assert tray.intersects(leads)
    near("pad field vs speaker", leads, speaker=speaker)

    # Positive gap only to model tops. List everything directly under the assembly.
    def reserve(z, region, seat):
        under = [
            (height[sites[r]["model"]], r)
            for r, t in bodies.items()
            if side[r] == z and t.intersects(region)
        ]
        high = max(h for h, r in under)
        return [rnd(seat - high), [r for h, r in under if h == high], len(under)]

    fold = check(data)
    access_rows = []
    roles = [
        "game",
        "up",
        "down",
        "left",
        "right",
        "A",
        "B",
        "select / menu",
        "start / menu",
        "boot",
        "reset",
    ]
    for i, tag in enumerate(roles, 1):
        r = "SW" + str(i)
        xx, yy = pos(r)
        direction = (
            "slide, right side"
            if i == 1
            else "front"
            if i <= 7
            else "left, push inward"
            if i <= 9
            else "rear tool, diameter 1.2"
        )
        anchor = (
            "housing origin"
            if i == 1
            else "stem axis"
            if i <= 7 or i >= 10
            else "part origin, tip at x=-0.30"
        )
        access_rows.append(
            {
                "ref": r,
                "signal": tag,
                "access": direction,
                "front_x": xx,
                "top_y": yy,
                "rear_x": rnd(W - xx),
                "datum": anchor,
            }
        )
    emit("access.csv", access_rows)
    assert all(v[0] > 0 for v in access.values())
    before = {(i["ref"], i["pin"]): i["net"] for i in table("pins.csv")}
    assert len(before) == 544
    decision = {
        "width": W,
        "height": H,
        "area": rnd(profile.area),
        "areas": areas,
        "land_count": len(lands),
        "numbered": sum(len(v) for v in nets.values()),
        "opens": sum(expected.values()),
        "drills": len(drills),
        "nets": len(nets),
        "shared_nets": len(spans),
        "gap_edge": edge,
        "gap_normal": min(normal),
        "gap_box": square,
        "gap_body_land": actual,
        "gap_across_shell": plated,
        "gap_across_drill": drillgap,
        "leadless_body": chips,
        "access": access,
        "inside_setback": sum(p["inside_2_5"] for p in setbacks),
        "diagonal_bound": bound,
        "model_x_span": [
            rnd(min(t.bounds[0] for t in bodies.values())),
            rnd(max(t.bounds[2] for t in bodies.values())),
        ],
        "panel_side": rnd((W - 31.52) / 2),
        "panel_reserve": reserve("F", panel, 3.25),
        "rear_pack_reserve": reserve("B", tray, 6.25),
        "rear_speaker_reserve": reserve("B", speaker, 6.25),
        "speaker_lead_chord": rnd(Point(pos("J3")).distance(speaker)),
        "contact_margin": rnd(0.30 - (0.35 - 0.03)),
        "tail_range": fold["fold_mm"],
        "pad_1": center("J2.1"),
        "pad_30": center("J2.30"),
        "service_pitch": rnd(math.dist(*map(pos, ["SW10", "SW11"]))),
        "control_pitch": rnd(y1 - y0),
        "tool_radius_room": rnd((1.2 - 0.8) / 2),
        "action_pitch": rnd(math.dist(pos("SW6"), pos("SW7"))),
        "cross_span": 14.4,
        "cap_diameter": 6.6,
        "pcb_thickness": 1.6,
    }
    print(
        f"{len(sites)} sites, {len(expected)} nets, {len(pairs)} local pairs, {len(access)} access comparisons"
    )
    Path("measures.json").write_text(
        json.dumps(decision, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    measure()
