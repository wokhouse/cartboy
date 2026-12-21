"""Front-view coordinates, mm; test mechanical *assumptions*, not sample dimensions."""

import csv
import json
import math
from itertools import combinations, product
from pathlib import Path

import flex
import shapely as sh
from passage import check_strip, chord
from shapely.affinity import rotate, translate


def path_test(sites, stroke):
    # Section A-A, HC Rev A, not an EastRising bend specification. The stop
    # is relative to the *pad edge*, then converted back to its center.
    tip = 16.835 - 0.75 + 1.2 + (6 - 0.85) - 3.5
    assert abs(tip - sites["J2"]["xy"][1]) < 1e-7
    offset = tip - 18.585  # reuse the 05 solver, not the 05 seat or its aperture test
    with open("models.csv") as f:
        model = {r["model"]: r for r in csv.DictReader(f)}
    # Both faces. The seated J2 itself is not a foreign obstacle. For a second
    # check bound each illustrated body plus its lands at full model height.
    # Full width of the straight strip in this check is ONLY 15.50 mm.
    nearby = []
    for r, p in sites.items():
        x, y, u, v = p["court"]
        if r == "J2" or x > 25 or u < 9.5 or y > 39 or not p["model"]:
            continue
        a = model[p["model"]]
        h = float(a["top"])
        _cx, cy = p["xy"]
        sgn = 1 if p["face"] == "F" else -1
        angle = math.radians(p["deg"])
        ys = [
            cy - dx * math.sin(angle) + sgn * dy * math.cos(angle)
            for dx, dy in product(
                [float(a["xmin"]), float(a["xmax"])],
                [float(a["ymin"]), float(a["ymax"])],
            )
        ]
        for pad in p["pads"]:
            ys.extend(pad["native_bounds"][1::2])
        if (p["face"] == "B" and v > 21.635) or (p["face"] == "F" and v > 34.9):
            nearby.append((r, p["face"], h, y, v, min(ys), max(ys)))
    assert {t[0] for t in nearby} >= {"C28", "U3", "U4", "U7"}
    pooled = []
    coords = []
    bad = [0, 0]
    angles = []
    for l, root, z, entry, error, thick in product(
        (27.65, 28.25),
        (35.55, 35.75),
        (3.05, 3.45),
        (0.735, 0.765),
        (-0.05, 0.05),
        (1.55, 1.65),
    ):
        guards = [[], []]
        for r, side, h, y, v, m, n in nearby:
            lo, hi = (0, h) if side == "B" else (-thick - h, -thick)
            guards[0].append((r, sh.box(y, lo, v, hi)))
            guards[1].append((r, sh.box(m, lo, n, hi)))
        for i in range(15):
            f = stroke * i / 14
            y, front, _, line = flex.solve(
                l, root, z + f, entry, offset + error + f, thick
            )
            ls = sh.LineString(line)
            gaps = []
            for k in range(2):
                g = min((ls.distance(shape) - 0.1751, r) for r, shape in guards[k])
                gaps.append(g)
                bad[k] += int(g[0] <= 0)
            # The two rounded bends are outside the slab, even after inflating the centerline.
            assert min(z + f - 1.5, 2.70 - 1.5) > 0.175
            d = front + 1.5 * math.pi / 2 + z + f - 1.5
            assert check_strip(7.75, 7.75, y, 0.175)
            pooled.append(
                (
                    y,
                    front,
                    min(y - 36.85, 38.65 - y) - 0.175,
                    gaps[0],
                    gaps[1],
                    d,
                    d + thick,
                )
            )
            coords.extend([chord(y - 0.175), chord(y + 0.175)])
            angles.extend(
                [
                    (front, front + math.pi * 0.75),
                    (d + thick + 1.2, d + thick + 1.2 + math.pi * 0.75),
                ]
            )

    def span(a):
        return [min(a), max(a)]

    vals = list(zip(*pooled))
    left = max(p[0] for p in coords)
    right = min(p[1] for p in coords)
    assert min(vals[0]) >= 37.526 and max(vals[0]) <= 38.235
    assert max(vals[6]) < 11.1
    out = {
        "travel": stroke,
        "samples": len(pooled),
        "mid_y": span(vals[0]),
        "front_lead_in": span(vals[1]),
        "rim": min(vals[2]),
        "court_min": min(vals[3]),
        "model_and_pad_min": min(vals[4]),
        "court_hits": bad[0],
        "model_and_pad_hits": bad[1],
        "straight_crossing_from_root": [min(vals[5]), max(vals[6])],
        "x_range": [left, right],
        "reach_from_center": [17.25 - left, right - 17.25],
        "front_bend_from_root": [
            min(x[0] for x in angles[::2]),
            max(x[1] for x in angles[::2]),
        ],
        "rear_bend_from_root": [
            min(x[0] for x in angles[1::2]),
            max(x[1] for x in angles[1::2]),
        ],
    }
    try:
        fixed = flex.solve(27.95, 35.65, 3.25, 0.75, offset + stroke, 1.60)[0]
    except AssertionError:
        fixed = None
    out["fixed_nominal_rim"] = None if fixed is None else 38.65 - fixed - 0.175
    return out


def slot(sites, tracks):
    # Evaluate only the two horizontal extensions at the existing y and radius.
    # A trace can meet the obround earlier than its intersection at mid-height.
    bridge = {}
    y = 37.75
    for net, z, w, a, b in tracks:
        if z == 4 or not min(a[1], b[1]) <= y < max(a[1], b[1]):
            continue
        x = a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        assert x < 7.65 or x > 29.10
        bridge.setdefault(net, []).append((round(x, 6), ("F", "B", "In2", "In1")[z], w))

    def limit(side):
        end = 8.55 if side < 0 else 28.2
        obstacles = [
            (n, z, w / 2, sh.Point(a) if z == 4 else sh.LineString([a, b]))
            for n, z, w, a, b in tracks
            if abs(a[1] - y) < 2
            or (b and abs(b[1] - y) < 2)
            or (b and min(a[1], b[1]) < y < max(a[1], b[1]))
        ]
        for r, t in sites.items():
            if t["court"][1] > 41 or t["court"][3] < 34:
                continue
            obstacles.extend(
                (r + "." + p["pin"], t["face"], 0, sh.box(*p["native_bounds"]))
                for p in t["pads"]
            )

        def active(extension):
            added = sh.LineString([(end, y), (end + extension * side, y)])
            return [
                (net, z)
                for net, z, d, geom in obstacles
                if geom.distance(added) - 0.9 - d < 0.50 - 1e-9
            ]

        lo, hi = 0, 3
        assert not active(lo) and active(hi)
        for _ in range(28):
            m = (lo + hi) / 2
            if active(m):
                hi = m
            else:
                lo = m
        return {
            "upper_bound_before_refill_mm": round(lo, 6),
            "first_fixed_copper": sorted(set(active(hi + 0.000001))),
        }

    # With an empty web, SW1 remains in the way of a rightward extension.
    return {
        "crossings": bridge,
        "left": limit(-1),
        "right": limit(1),
        "switch_x": sites["SW1"]["court"][0],
        "tip_to_switch_court": sites["SW1"]["court"][0] - 29.1,
    }


def placement(sites, tracks):
    # Remove the original backlight group in projection. Do not count its
    # old tracks as obstacles. Keep the four-layer board and all foreign vias.
    members = {"Q1", "R21", "R22"}
    others = sh.union_all(
        [
            sh.box(*v["court"])
            for n, v in sites.items()
            if n not in members and v["face"] == "B"
        ]
    )
    copper = [
        (n, z, w, sh.Point(p) if z == 4 else sh.LineString([p, q]))
        for n, z, w, p, q in tracks
        if z in (1, 4) and n not in ("LED_K", "LED_SW", "BL_PWM")
    ]
    idx = sh.STRtree([t[3] for t in copper])

    def pose(r, x, y, turn):
        cx, cy = sites[r]["xy"]

        def mv(a):
            return translate(rotate(a, turn, (cx, cy)), x - cx, y - cy)

        court = mv(sh.box(*sites[r]["court"]))
        if court.distance(others) < 0.1:
            return None
        holes = set()
        nets = set()
        pins = {}
        for pad in sites[r]["pads"]:
            target = mv(sh.box(*pad["native_bounds"]))
            pins[r + "." + pad["pin"]] = mv(sh.Point(pad["pos"])).coords[0]
            for i in idx.query(target.buffer(1.5)):
                name, z, w, shape = copper[i]
                d = shape.distance(target)
                if z == 4 and d < 0.4:
                    holes.add(name)
                if name != pad["net"].split("/")[-1] and d < 0.16 + w / 2:
                    nets.add(name)
        return court, holes, nets, pins

    count = [0, 0, 0]
    best = []
    for x, y, rot in product(range(131, 164), range(103, 135), (0, 90, 180, 270)):
        a = pose("Q1", x / 10, y / 10, rot)
        if not a:
            continue
        count[0] += 1
        if a[1]:
            continue
        count[1] += 1
        if not a[2]:
            count[2] += 1
        best.append((len(a[2]), sorted(a[2])))
    trial = {"Q1": (13.5, 11.1, 270), "R22": (12.55, 14.65, 180), "R21": (15, 14.65, 0)}
    boxes = []
    obs = {}
    pin = {r + "." + p["pin"]: p["pos"] for r, t in sites.items() for p in t["pads"]}
    proposed = pin.copy()
    for r, loc in trial.items():
        b, holes, hits, pins = pose(r, *loc)
        assert not holes
        boxes.append(b)
        obs[r] = sorted(hits)
        proposed.update(pins)
    assert all(a.distance(b) > 0.10 for a, b in combinations(boxes, 2))

    def lengths(p):
        return [
            math.dist(p[a], p[b])
            for a, b in (
                ("J2.29", "R22.1"),
                ("R22.2", "Q1.3"),
                ("U1.43", "Q1.1"),
                ("Q1.1", "R21.1"),
            )
        ]

    return {
        "tested_Q1": 33 * 32 * 4,
        "court_clear_hole_clear_copper_clear": count,
        "best_Q1_obstacles": min(best),
        "candidate_xy_and_rotation_delta": trial,
        "collisions": obs,
        "chords_now": lengths(pin),
        "chords_trial": lengths(proposed),
    }


def cleaned(a):
    if isinstance(a, float):
        return round(a, 6)
    if isinstance(a, (list, tuple)):
        return [cleaned(i) for i in a]
    if isinstance(a, dict):
        return {k: cleaned(v) for k, v in a.items()}
    return a


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("normal Python required")
    raw = json.loads(Path("native.json").read_text())
    sites = raw["sites"]
    tracks = raw["tracks"]
    normal, stress = [path_test(sites, x) for x in (2.7, 3.5)]
    assert (
        not normal["court_hits"]
        and stress["court_hits"]
        and normal["fixed_nominal_rim"] < 0
    )
    out = cleaned(
        {
            "loose": normal,
            "extended": stress,
            "slot": slot(sites, tracks),
            "backlight": placement(sites, tracks),
        }
    )
    Path("fit.json").write_text(json.dumps(out, sort_keys=True, indent=2) + "\n")
    print(
        "Nominal loose-panel throat and extended stroke:",
        normal["samples"],
        stress["samples"],
        "sections. Shoulder shape unmeasured. HOLD.",
    )
