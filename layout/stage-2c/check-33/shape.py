"""Measure in mm from upper left, +x right, +y down. Use actual KiCad SVG and Gerber pens."""

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import LineString, Point, box, union_all
from shapely.affinity import rotate, scale, translate

sys.path.insert(0, str(Path(sys.argv[1]).resolve().parent / "stage-2a/vape-14"))
from films import read_plot, xml

W, H = 34.5, 56.5
board = (
    box(2.75, 2.75, 31.75, 53.75)
    .buffer(2.75, quad_segs=64)
    .difference(LineString([(6.85, 37.75), (27.65, 37.75)]).buffer(0.9, quad_segs=64))
)


def mirror(obj, s):
    return obj if s == "F" else scale(obj, xfact=-1, origin=(17.25, 0))


def vx(x, s):
    return x if s == "F" else W - x


def stroke(a, b, w):
    return LineString([a, b]).buffer(w / 2, quad_segs=20)


def svg(d, s, what):
    return union_all(read_plot(d / "svg" / ("Pocket-" + s + "_" + what + ".svg"))[0])


def drill(d):
    holes = []
    for path in sorted((d / "drills").glob("*.drl")):
        tools = {}
        for a in path.read_text().splitlines():
            if a.startswith("T"):
                if "C" in a:
                    t, w = a.split("C")
                    tools[t] = float(w)
                else:
                    w = tools[a]
            if not a.startswith("X"):
                continue
            pts = [
                (round(float(x) - 100, 6), round(-float(y) - 35, 6))
                for x, y in re.findall(r"X([.0-9]+)Y(-[.0-9]+)", a)
            ]
            assert len(pts) == 1 or (len(pts) == 2 and "G85" in a)
            holes.append(
                (Point(pts[0]) if len(pts) == 1 else LineString(pts)).buffer(
                    w / 2, quad_segs=32
                )
            )
    assert (
        len(holes)
        == sum(l == "V" for n, l, w, p in json.loads((d / "routes.json").read_text()))
        + 13
    )
    return union_all(holes)


def legend(d, s):
    doc = xml(d / "svg" / f"Pocket-{s}_Silkscreen.svg")
    out = []
    segs = []
    for g in doc:
        if g.tag != "g" or not len(g):
            continue
        for sub in g.findall("g"):
            if sub.get("class") != "stroked-text":
                assert sub.find("text") is not None
                continue
            name = sub.find("desc").text
            w = float(re.search(r"stroke-width:([0-9.]+)", g.get("style"))[1])
            st = []
            for z in sub.findall("path"):
                p = z.get("d")
                assert "".join(re.findall("[A-Za-z]", p)) == "ML"
                x, y, u, v = map(float, re.findall(r"-?\d+(?:\.\d+)?", p))
                segs.append((x, y, u, v, w))
                st.append(stroke((x, y), (u, v), w))
            out.append([name, union_all(st)])
    return out, segs


def solids(d, ps):
    table = {
        r["model"]: r
        for r in csv.DictReader((Path(d) / "models.csv").read_text().splitlines())
    }
    for k, p in ps.items():
        for name in p["models"]:
            r = table[name]
            x, y = p["xy"]
            z = box(*[float(r[t]) for t in ["xmin", "ymin", "xmax", "ymax"]])
            z = scale(z, yfact=1 if p["side"] == "F" else -1, origin=(0, 0))
            z = rotate(z, -p["angle"], origin=(0, 0))
            z = translate(z, x, y)
            yield k, z


class Face:
    def __init__(self, d, s):
        self.s = s
        self.d = d = Path(d)
        self.data = data = json.loads((d / "scene.json").read_text())
        self.parts = ps = {r: v for r, v in data["parts"].items() if v["side"] == s}
        self.bodies = {r: box(*v["body"]) for r, v in ps.items() if "body" in v}
        self.words, self.pen = legend(d, s)
        self.lines = [
            (r, stroke((x, y), (u, v), w))
            for side, r, x, y, u, v, w in data["lines"]
            if s == side
        ]
        self.seats = [
            Point(x, y).buffer(2.95 if s == "F" else 2.85, quad_segs=40)
            for x in (2.75, 31.75)
            for y in (2.75, 53.75)
        ]
        self.seats += (
            [Point(15.7, 52.81).buffer(1.8, quad_segs=32)]
            if s == "F"
            else [box(12.275, 48.345, 19.125, 56.095), box(30.94, 41.89, 34.5, 49.0)]
        )
        self.geom = {
            "edge": board.boundary,
            "mask": svg(d, s, "Mask"),
            "drill": drill(d),
            "body": union_all(
                list(self.bodies.values()) + [g for _, g in solids(d, ps)]
            ),
            "seat": union_all(self.seats),
        }
        self.trees = {
            key: sh.STRtree(list(sh.get_parts(geom))) for key, geom in self.geom.items()
        }

    def gap(self, g):
        return {
            k: round(float(np.min(dd.query_nearest(g, return_distance=True)[1])), 5)
            for k, dd in self.trees.items()
        }
