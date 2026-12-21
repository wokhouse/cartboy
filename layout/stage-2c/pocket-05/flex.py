"""South return: fixed connector, trial curved strip, positive and adverse controls.
All dimensions mm. Positive z points from the display toward the battery.
"""

import csv
import json
import math
from itertools import pairwise, product
from pathlib import Path

from shapely import LineString, Point, box


def checkslot(data):
    edge = [row[1:] for row in data["guides"] if row[0] == "Edge.Cuts"]
    for kind, start, stop in [
        ("Line", [8.55, 36.85], [28.20, 36.85]),
        ("Line", [28.20, 38.65], [8.55, 38.65]),
        ("Arc", [8.55, 38.65], [8.55, 36.85]),
        ("Arc", [28.2, 36.85], [28.2, 38.65]),
    ]:
        assert [kind, start, stop] in edge
    assert len(edge) == 8
    opening = LineString([(8.55, 37.75), (28.2, 37.75)]).buffer(0.9, quad_segs=128)
    for ref, p in data["sites"].items():
        assert box(*p["court"]).disjoint(opening), ref
        for tip in p["pads"]:
            assert box(*tip["native_bounds"]).distance(opening) > 0.50, ref
        for a, b, d in p["holes"]:
            hole = Point(a) if a == b else LineString([a, b])
            assert hole.distance(opening) > d / 2 + 0.5
    return opening


def solve(L, root, seat, h, shift, pcb):
    # From the tip, 5 mm straight, S ramp over the rear parts, two quarter
    # turns through the board, finish at the back of the display. No stretch.
    rise = 2.7 - h
    run = 4
    radius = 1.50
    straight = 5.0
    stop = 17.55 + 4.535 - 3.50 + shift
    lo, hi = 0.0, 1.1
    for _ in range(60):
        theta = (lo + hi) / 2
        dy = run - 2 * radius * math.sin(theta)
        if dy * math.tan(theta) + 2 * radius * (1 - math.cos(theta)) < rise:
            lo = theta
        else:
            hi = theta
    ramp = dy / math.cos(theta) + 2 * radius * theta
    # Cross perpendicular to PCB. p is midpoint of vertical run in y.
    p = (
        L + root + stop - (seat + pcb + 2.7) - (math.pi - 4) * radius - (ramp - run)
    ) / 2
    rear = p - radius - (stop + straight + run)
    front = p - radius - root
    assert min(rear, front, 2.7 - radius, seat - radius, dy) > 0
    # Trace tangent endpoints independently, measuring the centerline by chords.
    y = stop
    z = h
    direction = 0.0
    pts = [(y, z)]

    def segment(length):
        nonlocal y, z
        y += length * math.cos(direction)
        z += length * math.sin(direction)
        pts.append((y, z))

    def bend(angle):
        nonlocal direction
        step = angle / 80
        for _ in range(80):
            direction += step / 2
            segment(2 * radius * math.sin(abs(step) / 2))
            direction += step / 2

    segment(straight)
    bend(theta)
    segment(dy / math.cos(theta))
    bend(-theta)
    assert math.dist((y, z), (stop + straight + run, 2.7)) < 1e-7
    segment(rear)
    bend(-math.pi / 2)
    assert abs(y - p) < 1e-7
    segment(seat + pcb + 2.7 - 2 * radius)
    bend(-math.pi / 2)
    segment(front)
    assert math.dist((y, z), (root, -pcb - seat)) < 1e-7
    assert abs(L - sum(math.dist(a, b) for a, b in pairwise(pts))) < 0.0002
    return p, front, rear, pts


def check(data):
    slot = checkslot(data)
    s = data["sites"]
    j = s["J2"]
    assert j["face"] == "B" and j["deg"] % 360 == 180 and j["xy"] == [17.25, 17.55]
    pads = {p["pin"]: p["pos"] for p in j["pads"]}
    for i in range(30):
        assert pads[str(i + 1)] == [24.5 - 0.5 * i, 15.70]

    def guide(a, b):
        assert ["Face-study", "Rect", a, b] in data["guides"]
        return box(*a, *b)

    face = guide([-1.5, -1.5], [36, 58.266667])
    mask = guide([1.49, 1.49], [33.01, 33.01])
    active = guide([3.38, 3.38], [31.12, 31.12])
    panel = guide([1.49, 1.93], [33.01, 35.65])
    assert mask.contains(active) and panel.contains(active)
    margins = []
    for b in (mask, active):
        m = [
            round(t, 5)
            for t in [b.bounds[0] + 1.5, b.bounds[1] + 1.5, 36 - b.bounds[2]]
        ]
        assert max(m) == min(m)
        margins.append(m[0])
    assert math.isclose(face.bounds[3] - face.bounds[1], 59.766667)
    heights = {
        r["model"]: float(r["top"])
        for r in csv.DictReader(Path("models.csv").read_text().splitlines())
    }
    # Use the full housing courtyards and a guarded thickness, not just the tip line.
    gauge = 0.165
    candidates = []
    for ref, t in s.items():
        if t["face"] != "B" or ref == "J2":
            continue
        a, b, c, d = t["court"]
        if c < 8.9 or a > 26.10 or d < 22.09 or b > 38.65:
            continue
        candidates.append((ref, box(b, 0, d, heights.get(t["model"], 0.0))))
    cases = []
    for args in product(
        (27.65, 28.25),
        (35.55, 35.75),
        (3.05, 3.45),
        (0.80, 0.90),
        (-0.05, 0.05),
        (1.55, 1.65),
    ):
        p, front, rear, path = solve(*args)
        lim = min(p - 36.85, 38.65 - p) - gauge
        assert lim > 0
        assert slot.contains(box(8.90, p - gauge, 26.10, p + gauge))
        line = LineString(path)
        gap, part = min(
            (line.distance(shape) - gauge - 0.0001, ref) for ref, shape in candidates
        )
        assert gap > 0, (gap, part)
        cases.append((p, front, rear, lim, gap, part, args))
    # Nominal flex, from modelled seat to root. 25 mm centered shoulder deliberately fails.
    mid, _f, _r, path = solve(27.95, 35.65, 3.25, 0.85, 0, 1.6)
    assert not slot.contains(box(4.75, mid - gauge, 29.75, mid + gauge))
    limiting = min(cases, key=lambda c: c[4])
    width = 2 * min(17.25 - 8.55, 28.2 - 17.25)
    return {
        "mask_mm": margins[0],
        "top_mm": margins[1],
        "side_mm": margins[1],
        "case_height": 59.766667,
        "old_top": round(margins[1] - 4.53, 5),
        "pin1_x": pads["1"][0],
        "pin30_x": pads["30"][0],
        "contacts": round(0.3 - (0.35 - 0.03), 3),
        "tip_thickness_margin": 0.02,
        "side_view_margin": 0.0,
        "corners": len(cases),
        "nominal_y": mid,
        "fold_mm": [min(c[0] for c in cases), max(c[0] for c in cases)],
        "front_straight_min": min(c[1] for c in cases),
        "rear_straight_min": min(c[2] for c in cases),
        "slot_gap": min(c[3] for c in cases),
        "component_gap": limiting[4],
        "component": limiting[5],
        "critical_corner": limiting[6],
        "centered_width_flat": width,
        "miss_wide": width - 25,
        "terminal_side_margin": (width - 15.5) / 2,
        "throat_x": [8.55, 28.2],
        "remaining_side_webs": [7.65, 5.40],
        "example_yz": [[round(a, 6), round(b, 6)] for a, b in path],
    }


def stroke(data):
    # Failure control: translate only the free end with the panel already fixed.
    unseated = solve(27.95, 35.65, 3.25, 0.85, 3.50, 1.60)[0]
    locked = 38.65 - unseated - 0.165
    # Alternative: hold the panel above its seat, then lower it by the same
    # amount as the illustrative insertion travel. Test each section against
    # every rear obstacle overlapping the lateral band (not against the housing
    # being mated). This is a comparison, not a latch or free-motion model.
    sites = data["sites"]
    slot = checkslot(data)
    H = {
        r["model"]: float(r["top"])
        for r in csv.DictReader(Path("models.csv").read_text().splitlines())
    }
    blocks = []
    for ref, s in sites.items():
        x, y, u, v = s["court"]
        if (
            s["face"] == "B"
            and ref != "J2"
            and u >= 8.90
            and x <= 26.10
            and v > 21.9
            and y < 38.65
        ):
            blocks.append((ref, box(y, 0, v, H.get(s["model"], 0.0))))
    gaps = []
    runs = []
    rims = []
    stations = []
    for L, root, seat, h, error, T in product(
        (27.65, 28.25),
        (35.55, 35.75),
        (3.05, 3.45),
        (0.80, 0.90),
        (-0.05, 0.05),
        (1.55, 1.65),
    ):
        for i in range(15):
            lift = i / 4
            y, front, rear, points = solve(L, root, seat + lift, h, error + lift, T)
            obs = LineString(points)
            smallest = min((obs.distance(b) - 0.1651, r) for r, b in blocks)
            assert smallest[0] > 0.1, smallest
            gaps.append(smallest)
            runs.append(min(front, rear))
            first = front + math.pi * 1.50 / 2 + seat + lift - 1.50
            stations.append((first, first + T))
            strip = box(8.90, y - 0.165, 26.10, y + 0.165)
            assert slot.contains(strip)
            rims.append(slot.boundary.distance(strip))
    assert locked < 0
    return {
        "root_band": [min(x for x, y in stations), max(y for x, y in stations)],
        "free_gap": min(gaps)[0],
        "limiter": min(gaps)[1],
        "min_straight": min(runs),
        "rim": min(rims),
        "locked_gap": locked,
        "old_cap_margin": 26.555 - 22.085 - 5,
        "stencil_width_delta": round(0.30 - (0.25 + 0.03), 3),
        "samples": len(gaps),
    }


if __name__ == "__main__":
    result = check(json.loads(Path("readback.json").read_text()))
    result["approach"] = stroke(json.loads(Path("readback.json").read_text()))
    Path("fold.json").write_text(json.dumps(result, indent=2) + "\n")
