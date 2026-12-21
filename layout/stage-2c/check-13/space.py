import csv
import json
from pathlib import Path

from films import read_plot
from shapely import LineString, Point, box, union_all


def geom(face):
    d = json.loads(Path("scan.json").read_text())
    parts = d["parts"]
    outline = (
        box(1.2, 1.2, 33.3, 55.533333)
        .buffer(1.2, quad_segs=64)
        .difference(
            LineString([(6.85, 37.75), (27.65, 37.75)]).buffer(0.9, quad_segs=64)
        )
    )
    openings = union_all(read_plot(Path("svg/Pocket-" + face + "_Mask.svg"))[0])
    vias = union_all([Point(x, y).buffer(w / 2) for x, y, w in d["vias"]])
    bodies = union_all(
        [
            box(*(float(t[q]) for q in ["x_min", "y_min", "x_max", "y_max"]))
            for t in csv.DictReader(Path("envelopes.csv").read_text().splitlines())
            if t["face"] == face
        ]
    )
    seats = union_all(
        [
            Point(*p["xy"]).buffer(2.95 if face == "F" else 2.85)
            for r, p in parts.items()
            if r.startswith("H")
        ]
        + [Point(17.25, 53.4).buffer(1.8)]
    )
    return outline, {"mask": openings, "via_hole": vias, "body": bodies, "seat": seats}
