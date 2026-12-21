"""Measure KiCad plotted strokes, with the mask, tented drills and actual fitted bounds."""

import csv
import json
import math
import re
from pathlib import Path

from films import xml
from shapely import LineString, union_all
from space import geom

here = Path(__file__).resolve().parent
rows = list(csv.DictReader((here / "legends.csv").open()))


def glyphs(face):
    doc = xml(Path("svg/Pocket-" + face + "_Silkscreen.svg"))
    shapes = {}
    lines = []
    for g in doc:
        for sub in g.findall("g"):
            assert sub.get("class") == "stroked-text"
            word = sub.find("desc").text
            z = float(re.search("stroke-width:([0-9.]+)", g.get("style"))[1])
            segs = []
            for e in sub.findall("path"):
                d = e.get("d")
                assert "".join(re.findall("[A-Za-z]", d)) == "ML", d
                pts = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", d)]
                assert len(pts) == 4
                lines.append((*pts, z))
                segs.append(LineString((pts[:2], pts[2:])).buffer(z / 2, quad_segs=24))
            a = union_all(segs)
            u, v = a.envelope.centroid.coords[0]
            r = min(
                [r for r in rows if r["text"] == word and r["face"] == face],
                key=lambda r: math.hypot(float(r["x"]) - u, float(r["y"]) - v),
            )
            key = r["id"]
            assert (
                math.hypot(float(r["x"]) - u, float(r["y"]) - v) < 0.28
                and key not in shapes
                and z == float(r["thickness"])
            ), (key, u, v)
            shapes[key] = a
    assert set(shapes) == {r["id"] for r in rows if r["face"] == face}
    return shapes, lines


def check(face, shapes):
    board, g = geom(face)
    results = []
    for k, a in shapes.items():
        others = union_all([b for j, b in shapes.items() if j != k])
        v = {
            n: round(a.distance(b), 5)
            for n, b in dict(**g, edge=board.boundary, other=others).items()
        }
        if not board.contains(a):
            v["edge"] = -1
        results.append(dict(id=k, face=face, **v))
    return results


def compare(face):
    # SVG identifies each native string. Do not give a pass unless all its
    # strokes are independently present in the final Gerber, including dot widths.
    words, expected = glyphs(face)
    data = json.loads(Path("scan.json").read_text())["parts"]
    label = Path(
        "films/Pocket-" + face + "_Silkscreen." + ("gto" if face == "F" else "gbo")
    ).read_text()
    assert "%FSLAX46Y46*%" in label and "%MOMM*%" in label
    assert ("FileFunction,Legend," + ("Top" if face == "F" else "Bot")) in label
    ap = {int(k): float(z) for k, z in re.findall(r"%ADD(\d+)C,([0-9.]+)\*%", label)}
    assert min(ap.values()) >= 0.15
    strokes = []
    at = None
    for line in label.split("APERTURE END LIST*\n")[1].splitlines():
        if line == "M02*":
            break
        if line.startswith("D"):
            width = ap[int(line[1:-1])]
            continue
        m = re.fullmatch(r"X(\d+)Y-(\d+)D0([12])\*", line)
        assert m, line
        x, y, op = m.groups()
        p = (int(x) / 1e6 - 100, int(y) / 1e6 - 35)
        if op == "1":
            strokes.append((*at, *p, width))
        at = p
    for mark in csv.DictReader((here / "marks.csv").open()):
        if mark["face"] != face:
            continue
        x, y, k = float(mark["x"]), float(mark["y"]), mark["ref"]
        assert data[k]["face"] == face
        ranked = sorted(
            (math.dist((x, y), p[2:4]), p[0]) for p in data[k]["pads"] if p[0]
        )
        assert (
            ranked[0][1] == "1"
            and ranked[0][0] < 1.61
            and ranked[1][0] - ranked[0][0] > 0.10
        ), (k, ranked[:3])
        expected.append((x - 0.02, y, x + 0.02, y, 0.48))
        words["index_" + k] = LineString([(x - 0.02, y), (x + 0.02, y)]).buffer(
            0.24, quad_segs=48
        )

    # Compare each stroke including multiplicity. SVG rounds coordinates to 4 decimals.
    def key(t):
        return sorted((t[:2], t[2:4]))

    assert len(strokes) == len(expected), (len(strokes), len(expected))
    for seg in expected:
        for i, s in enumerate(strokes):
            if s[4] == seg[4] and all(
                math.dist(a, b) < 0.00009 for a, b in zip(key(s), key(seg))
            ):
                strokes.pop(i)
                break
        else:
            raise ValueError(("missing Gerber stroke", face, seg))
    return check(face, words), len(expected)


if __name__ == "__main__":
    limits = {
        "mask": 0.15,
        "via_hole": 0.08,
        "edge": 0.30,
        "body": 0.10,
        "seat": 0.05,
        "other": 0.15,
    }
    records = []
    for side in "FB":
        rows_checked, n = compare(side)
        records.extend(rows_checked)
        print(
            side,
            n,
            "Gerber strokes",
            len(rows_checked),
            "marks;",
            {k: min((r[k], r["id"]) for r in rows_checked) for k in limits},
        )
    assert len(records) == 46
    with open("clearances.csv", "w") as out:
        w = csv.DictWriter(out, fieldnames=records[0], lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    bad = [(r["id"], k, r[k]) for r in records for k, v in limits.items() if r[k] < v]
    assert not bad, bad
