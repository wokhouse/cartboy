"""Independent distance check of the chosen strip capsules and window rectangles."""

import csv
import json
import math
from pathlib import Path

import shapely as g

import power


def assess(selected, clear=0.20):
    data = json.loads(Path("readback.json").read_text())["sites"]
    ids = {}
    holes = []
    pads = []
    for r, site in data.items():
        for p in site["pads"]:
            ref = r + "." + p["pin"]
            ids.setdefault(ref, []).append(p)
            pads.append((ref, g.box(*p["native_bounds"]), p["faces"]))
        for x, y, d in site["holes"]:
            holes.append((g.Point(x) if x == y else g.LineString([x, y]), d / 2))
    fields = []
    rows = []
    outline = g.box(0, 0, 34.5, 56.733333).difference(g.box(7.65, 36.85, 29.1, 38.65))
    assert set(selected) == set(power.LEGS)
    for name, rec in selected.items():
        u, v, net = power.LEGS[name]
        win = g.box(*rec["window"])
        assert sorted(
            round(j - i, 6) for i, j in zip(rec["window"][:2], rec["window"][2:])
        ) == [0.6, 1.4]
        wclear = min(win.distance(p) for _, p, _ in pads)
        assert wclear > clear
        gaps = []
        length = 0
        for ref, key, face in [(u, "front", "F"), (v, "rear", "B")]:
            (p,) = ids[ref]
            assert (
                p["faces"] == face
                and p["net"].split("/")[-1] == net
                and p["pos"] == rec[key]
            )
            line = g.LineString([p["pos"], win.centroid.coords[0]])
            radius = rec["width"] / 2
            length += line.length
            gaps.extend(
                (line.distance(item) - radius, face, other)
                for other, item, sides in pads
                if face in sides and other != ref
            )
            for geo, r in ((line, radius), (win, 0)):
                assert outline.covers(geo) and geo.distance(outline.boundary) - r > 0.50
                assert min(geo.distance(h) - hr - r for h, hr in holes) > 0.23
                for prior, layer, item, off in fields:
                    if face == layer and prior != name:
                        assert geo.distance(item) - r - off > clear
                fields.append((name, face, geo, r))
        clearance, face, limiter = min(gaps)
        assert clearance > clear and math.isclose(
            length, rec["surface"], abs_tol=0.0000051
        )
        rows.append(
            {
                "leg": name,
                "width_mm": rec["width"],
                "surface_mm": rec["surface"],
                "pad_mm": round(clearance, 6),
                "face": face,
                "closest": limiter,
                "window_mm": round(wclear, 6),
            }
        )
    return rows


if __name__ == "__main__":
    sample = json.loads(Path("windows.json").read_text())
    rows = assess(sample)
    with open("margins.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    extra = {str(gap): power.variant(".", gap) for gap in (0.25, 0.30)}
    for limit, result in extra.items():
        assess(result, float(limit))
    Path("guardband.json").write_text(json.dumps(extra, indent=2) + "\n")
