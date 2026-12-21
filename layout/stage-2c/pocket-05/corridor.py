"""Two-layer clearance proxies from the shared pack windows to the game input bank.
No copper, assumed plane use, fixed order and no optimality or current claim.
"""

import json
from pathlib import Path

import numpy as np
import shapely as g

from margins import assess
from power import PROFILE, WIDTHS, Screen, clear


def read(path):
    return json.loads(Path(path).read_text())


def setup():
    scene = read("readback.json")["sites"]
    ports = read("windows.json")
    assess(ports)
    screen = Screen(scene)
    wins = {k: g.box(*p["window"]) for k, p in ports.items()}
    for k, t in ports.items():
        for layer, xy in [("B", t["rear"]), ("F", t["front"])]:
            ob = g.LineString([xy, wins[k].centroid.coords[0]]).buffer(
                t["width"] / 2 + 0.001, quad_segs=48
            )
            screen.reserve[layer].append(ob.union(wins[k]))
    return scene, screen, wins


def choose():
    _, screen, wins = setup()
    found = []
    inside = []
    for key, pin in [("pack", "C18.1"), ("negative", "C19.2")]:
        target, _, layer = screen.points[pin]
        assert layer == "B"
        a = wins[key].centroid.coords[0]
        grid = np.arange(-25, 26) * 0.20
        p = (
            np.array(np.meshgrid(grid, grid)).reshape(2, -1).T
            + np.round(np.array(target) * 5) / 5
        )
        pos = np.vstack([p, p])
        x, y = pos.T
        dx = np.repeat([0.7, 0.3], len(p))
        dy = 1 - dx
        windows = g.box(x - dx, y - dy, x + dx, y + dy)
        ok = g.contains(PROFILE.buffer(-0.502), windows)
        ok &= clear(
            windows,
            [z for _, _, z in screen.pads]
            + screen.reserve["F"]
            + screen.reserve["B"]
            + inside,
            0.201,
        )
        ok &= clear(windows, screen.holes, 0.252)
        pos = pos[ok]
        windows = windows[ok]
        outer = g.linestrings(np.stack([pos, np.tile(target, (len(pos), 1))], axis=1))
        inner = g.linestrings(np.stack([pos, np.tile(a, (len(pos), 1))], axis=1))
        walls = [h for other, h in wins.items() if other != key]
        ok = (
            clear(inner, walls, 1.201)
            & clear(inner, screen.holes, 1.252)
            & g.contains(PROFILE.buffer(-1.502), inner)
        )
        for w in WIDTHS:
            q = ok & clear(
                outer,
                [z for sides, name, z in screen.pads if "B" in sides and name != pin]
                + screen.reserve["B"],
                w / 2 + 0.201,
            )
            q &= clear(outer, screen.holes, w / 2 + 0.252) & g.contains(
                PROFILE.buffer(-0.502 - w / 2), outer
            )
            if not q.any():
                continue
            index = np.flatnonzero(q)[
                np.argmin(np.round(g.length(inner[q]) + g.length(outer[q]), 6))
            ]
            win = windows[index]
            path = inner[index]
            tap = outer[index]
            found.append(
                {
                    "leg": key,
                    "layer": "In2.Cu" if key == "pack" else "In1.Cu",
                    "pin": pin,
                    "end": [round(i, 4) for i in win.bounds],
                    "inner_width": 2.0,
                    "tap_width": w,
                    "tap_mm": round(tap.length, 5),
                    "inner_mm": round(path.length, 5),
                }
            )
            inside.append(path.buffer(1.001, quad_segs=48))
            wins[pin] = win
            screen.reserve["B"].append(
                win.union(tap.buffer(w / 2 + 0.001, quad_segs=48))
            )
            break
    return found


def validate(rows):
    _, screen, wins = setup()
    paths = []
    assert [(t["leg"], t["pin"]) for t in rows] == [
        ("pack", "C18.1"),
        ("negative", "C19.2"),
    ]
    assert [r["layer"] for r in rows] == ["In2.Cu", "In1.Cu"]
    for t in rows:
        p = t["pin"]
        end = g.box(*t["end"])
        x, y, u, v = end.bounds
        assert sorted([round(u - x, 4), round(v - y, 4)]) == [0.6, 1.4]
        xy, n, f = screen.points[p]
        assert (
            f == "B"
            and n == screen.points["J102." + ("1" if t["leg"] == "pack" else "3")][1]
        )
        tap = g.LineString([xy, end.centroid.coords[0]])
        stem = g.LineString([wins[t["leg"]].centroid.coords[0], end.centroid.coords[0]])
        r = t["tap_width"] / 2
        z = t["inner_width"] / 2
        assert (
            r > 0
            and z > 0
            and abs(tap.length - t["tap_mm"]) < 0.000006
            and abs(stem.length - t["inner_mm"]) < 0.000006
        )
        for geo, off in [(tap, r), (stem, z), (end, 0)]:
            assert PROFILE.contains(geo) and PROFILE.boundary.distance(geo) > off + 0.5
            assert all(item.distance(geo) > off + 0.25 for item in screen.holes)
        assert all(end.distance(h) > 0.20 for _, _, h in screen.pads)
        assert all(
            end.distance(h) > 0.20 for h in screen.reserve["B"] + screen.reserve["F"]
        )
        assert all(
            tap.distance(h) > r + 0.20
            for sides, name, h in screen.pads
            if "B" in sides and name != p
        )
        assert all(tap.distance(h) > r + 0.20 for h in screen.reserve["B"])
        assert all(
            stem.distance(h) > z + 0.2 for key, h in wins.items() if key != t["leg"]
        )
        for last, prior_tap, prior_strip, r0, z0 in paths:
            assert (
                last.distance(end) > 0.20
                and last.distance(tap) > r + 0.2
                and end.distance(prior_tap) > r0 + 0.2
            )
            assert (
                end.distance(prior_strip) > z0 + 0.2 and last.distance(stem) > z + 0.2
            )
            assert tap.distance(prior_tap) > r0 + r + 0.2
        paths.append((end, tap, stem, r, z))


if __name__ == "__main__":
    choices = choose()
    print(choices)
    validate(choices)
    Path("inner.json").write_text(json.dumps(choices, indent=2) + "\n")
