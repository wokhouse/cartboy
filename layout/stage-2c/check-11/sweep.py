"""Front coordinates, mm. Check an untwisted strip, not a reconstructed EastRising part."""

import csv
import json
import math
from itertools import product
from pathlib import Path

from fit import cleaned, path_test
from flex import solve
from passage import check_strip, chord
from shapely import LineString, Point, box

AXIS = 17.25


def motion(sites, stroke):
    # The 10 solver's longitudinal (y,z) section is reusable as J2 has not moved.
    # Its opening check must resolve to *this* revision's passage module.
    assert path_test.__globals__["chord"] is chord
    sample = path_test(sites, stroke)
    assert sample["samples"] == 960 and sample["fixed_nominal_rim"] < 0
    assert sample["court_hits"] == sample["model_and_pad_hits"] == 0
    assert abs(sample["reach_from_center"][0] - sample["reach_from_center"][1]) < 1e-8
    return sample


def obstacles(sites):
    with open("models.csv") as f:
        catalog = {r["model"]: r for r in csv.DictReader(f)}
    for ref, s in sites.items():
        if ref == "J2" or not s["model"]:
            continue
        m = catalog[s["model"]]
        x, y = s["xy"]
        a = math.radians(s["deg"])
        sign = 1 if s["face"] == "F" else -1
        corners = [
            (
                x + u * math.cos(a) + sign * v * math.sin(a),
                y - u * math.sin(a) + sign * v * math.cos(a),
            )
            for u, v in product(
                [float(m["xmin"]), float(m["xmax"])],
                [float(m["ymin"]), float(m["ymax"])],
            )
        ]
        corners.extend(
            q
            for pad in s["pads"]
            for q in (pad["native_bounds"][:2], pad["native_bounds"][2:])
        )
        xx, yy = zip(*corners)
        envelope = (min(xx), min(yy), max(xx), max(yy))
        for mode, rect in [("court", s["court"]), ("body_and_lands", envelope)]:
            lo, start, hi, end = rect
            if end < 18 or start > 39.5 or hi < 5.95 or lo > 28.55:
                continue
            yield mode, ref, s["face"], lo, hi, start, end, float(m["top"])


def width_test(sites):
    # Independent transverse bound: start with a constant-width tail; when its
    # longitudinal sweep intersects a keepout, record how far out that keepout starts.
    obstacles_by_side = list(obstacles(sites))
    caps = {}
    u3 = math.inf
    for length, root, z, h, err, pcb in product(
        (27.65, 28.25),
        (35.55, 35.75),
        (3.05, 3.45),
        (0.735, 0.765),
        (-0.05, 0.05),
        (1.55, 1.65),
    ):
        shapes = []
        for mode, ref, side, x0, x1, y0, y1, height in obstacles_by_side:
            low, high = (0, height) if side == "B" else (-pcb - height, -pcb)
            shapes.append((mode, ref, x0, x1, box(y0, low, y1, high)))
        for step in range(15):
            t = 3.50 * step / 14
            y, _, _, pts = solve(length, root, z + t, h, 0.350 + err + t, pcb)
            assert check_strip(7.75, 7.75, y, 0.175)
            line = LineString(pts)
            for mode, ref, x0, x1, ob in shapes:
                gap = line.distance(ob) - 0.1751
                if ref == "U3" and mode == "court":
                    u3 = min(u3, gap)
                if gap > 0:
                    continue
                assert x1 < AXIS - 7.75 or x0 > AXIS + 7.75, (ref, mode, gap)
                key = "toward_30" if x1 < AXIS else "toward_1"
                reach = AXIS - x1 if x1 < AXIS else x0 - AXIS
                caps.setdefault(mode, {}).setdefault(key, {})[ref] = reach
    assert u3 > 0
    return {"extended_U3_court_gap": u3, "constant_strip_exclusion_begins_at": caps}


def position(data):
    line = LineString([(6.85, 37.75), (27.65, 37.75)])
    tracks = []
    moves = {}
    s = data["sites"]
    for net, z, width, p, q in data["tracks"]:
        el = Point(p) if z == 4 else LineString([p, q])
        tracks.append((line.distance(el) - 0.90 - width / 2, net, z))
    holes = []
    pads = []
    courts = []
    for ref, t in s.items():
        courts.append((line.distance(box(*t["court"])) - 0.90, ref))
        for p in t["pads"]:
            pads.append((line.distance(box(*p["native_bounds"])) - 0.90, ref, p["pin"]))
        for a, b, d in t["holes"]:
            holes.append(
                (
                    line.distance(LineString([a, b]) if a != b else Point(a))
                    - 0.90
                    - d / 2,
                    ref,
                )
            )
    assert (
        min(courts)[0] > 0 and min(min(pads)[0], min(holes)[0], min(tracks)[0]) >= 0.5
    )
    with open("positions.csv") as f:
        for r in csv.DictReader(f):
            if r["ref"] in ("R8", "C25", "U3", "Q1", "R21", "R22", "R111", "R112"):
                moves[r["ref"]] = s[r["ref"]]["xy"]
    return {
        "moves": moves,
        "nearest_court": min(courts),
        "nearest_pad_box": min(pads),
        "nearest_mechanical_hole": min(holes),
        "tracks_vias_only": min(tracks),
        "switch_court_to_tip": s["SW1"]["court"][0] - 28.55,
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("normal Python required")
    data = json.loads(Path("native.json").read_text())
    s = data["sites"]
    out = cleaned(
        {
            "loose": motion(s, 2.7),
            "extended": motion(s, 3.5),
            "neighbors": width_test(s),
            "cut": position(data),
        }
    )
    Path("fit.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    print(
        "Centered 15.50 mm strip only. Loose motion and fixed negative controls reproduced. Check actual root and shoulder."
    )
