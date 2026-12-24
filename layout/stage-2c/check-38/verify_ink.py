"""Verify actual Gerber pens against native art and type before measuring or rendering."""

import csv
import math
import re
import sys
from collections import Counter
from pathlib import Path

from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "check-33"))
from shape import Face, Point, board, np, sh, stroke, union_all, vx

PADS = dict(
    zip(
        [
            "TP1",
            "TP2",
            "TP3",
            "TP4",
            "TP5",
            "TP6",
            "TP7",
            "TP8",
            "TP101",
            "TP102",
            "TP103",
            "TP104",
            "TP105",
            "TP106",
            "TP107",
            "TP108",
            "TP109",
            "P101",
            "P102",
        ],
        [
            "G",
            "V",
            "C",
            "D",
            "R",
            "B",
            "T",
            "X",
            "G",
            "V",
            "D",
            "C",
            "R",
            "T",
            "X",
            "IO",
            "VG",
            "+",
            "-",
        ],
        strict=True,
    )
)
KEYS = dict(
    zip(
        ["SW1", "SW2", "SW3", "SW4", "SW5", "SW6", "SW7", "SW8", "SW9", "SW10", "SW11"],
        ["GAME", "UP", "DN", "L", "R", "A", "B", "SEL", "STA", "BOOT", "RST"],
        strict=True,
    )
)
FUNCTIONS = {
    **KEYS,
    "J2": "LCD",
    "J3": "SPK",
    "J4": "USB-C",
    "J5": "SD",
    "D101": "RGB",
    "U104": "AIR",
    "U118": "GUARD",
    "U120": "ISO",
    "J102": "BAT",
}
# This print directory is not the position list. All assembly contacts use the unmodified control data.
INDEX = [
    "Q103",
    "U1",
    "U2",
    "U3",
    "U4",
    "U5",
    "U7",
    "U101",
    "U103",
    "U105",
    "U106",
    "U117",
    "U118",
    "U119",
    "U120",
    "U121",
    "Q1",
    "Q101",
    "Q102",
    "D1",
    "D101",
    "D102",
    "J2",
    "J3",
    "J4",
    "J5",
    "L1",
    "Y1",
]


def gerber(d, s):
    label = (
        d / "films" / ("Pocket-" + s + "_Silkscreen." + ("gto" if s == "F" else "gbo"))
    ).read_text()
    assert (
        "%FSLAX46Y46*%" in label
        and "%MOMM*%" in label
        and "FileFunction,Legend," + ("Top" if s == "F" else "Bot") in label
    )
    if s == "F":
        from air import split_ring

        label = split_ring(label, d)
    aps = {int(k): float(z) for k, z in re.findall(r"%ADD(\d+)C,([0-9.]+)\*%", label)}
    assert min(aps.values()) >= 0.15
    strokes = []
    at = None
    for line in label.split("APERTURE END LIST*\n")[1].splitlines():
        if line == "M02*":
            break
        if line.startswith("D"):
            width = aps[int(line[1:-1])]
            continue
        m = re.fullmatch(r"X(\d+)Y-(\d+)D0([12])\*", line)
        assert m, line
        x, y, op = m.groups()
        p = (int(x) / 1e6 - 100, int(y) / 1e6 - 35)
        if op == "1":
            strokes.append((*at, *p, width))
        at = p
    return strokes


def match(strokes, pens):
    assert len(pens) == len(strokes), (len(pens), len(strokes))
    tree = cKDTree(np.array(strokes))
    used = set()
    for x, y, u, v, w in pens:
        options = tree.query_ball_point(
            (x, y, u, v, w), 0.00006, p=np.inf
        ) + tree.query_ball_point((u, v, x, y, w), 0.00006, p=np.inf)
        ok = next((j for j in options if j not in used and strokes[j][4] == w), None)
        assert ok is not None, (x, y, u, v, w)
        used.add(ok)
    assert len(used) == len(pens)


def review(f):
    s = f.s
    data = f.data
    raw = [r for r in data["txt"] if r[0] == s]
    lines = [r[2:] for r in data["lines"] if r[0] == s]
    assert set(
        [
            "IO",
            "VG",
            "UPDI",
            "RGB",
            "SWD",
            "CTRL",
            "GAME",
            "ON",
            "OFF",
            "A",
            "B",
            "SEL",
            "STA",
            "UP",
            "DN",
            "L",
            "R",
            "GUARD",
            "ISO",
        ]
        if s == "F"
        else [
            "USB-C",
            "BOOT",
            "RST",
            "SPK",
            "LCD",
            "SD",
            "AIR",
            "BAT",
            "+",
            "-",
            "T",
            "OUT",
        ]
    ) <= {v[2] for v in raw}
    assert Counter(t[2] for t in raw) == Counter(n for n, _ in f.words)
    assert all(t[6] >= 1.0 and t[7] >= 0.15 and t[-1] == (s == "B") for t in raw)
    guides = {}
    for n, g in f.words:
        a = g.envelope.centroid
        d, t = min((math.dist((p[3], p[4]), (a.x, a.y)), p) for p in raw if p[2] == n)
        assert d < 0.30
        raw.remove(t)
        guides[n, t[1]] = g
    assert not raw and len(guides) == len(f.words)
    strokes = gerber(f.d, s)
    match(strokes, f.pen + lines)
    # Reject losing even one repeated pen stroke.
    try:
        match(strokes[:-1], f.pen + lines)
    except AssertionError:
        pass
    else:
        raise AssertionError("missing stroke not detected")
    ink = union_all([stroke((x, y), (u, v), w) for x, y, u, v, w in strokes])
    if s == "F":
        from air import ring

        circle, gaps = ring(f)
        print("air guide", gaps)
        ink = ink.union(circle)
    assert board.contains(ink)
    gap = f.gap(ink)
    assert (
        gap["edge"] >= 0.30
        and gap["mask"] >= 0.15
        and gap["drill"] >= 0.08
        and gap["seat"] >= 0.05
        and gap["body"] >= 0.1
    ), gap
    allp = [z for _, z in f.words + f.lines]
    tree = sh.STRtree(allp)
    for i, (_, g) in enumerate(f.words):
        assert set(tree.query(g, predicate="dwithin", distance=0.1499)) == {i}, f.words[
            i
        ][0]
    dots = {}
    for k in INDEX:
        if k not in f.parts:
            continue
        p = f.parts[k]["pads"]
        a = next((x, y) for j, x, y, n in p if j == "1")
        ranking = []
        for x, y, u, v, w in lines:
            if w < 0.35 or math.dist((x, y), (u, v)) > 0.041:
                continue
            cx = (x + u) / 2
            cy = (y + v) / 2
            ranking.append((math.dist(a, (cx, cy)), cx, cy))
        d, x, y = min(ranking)
        q = sorted((math.dist((x, y), (u, v)), j) for j, u, v, n in p)
        assert q[0][1] == "1" and d < 1.61 and q[1][0] - d > 0.1, (k, q[:2])
        dots[k] = (x, y)
    assert len(set(dots.values())) == len(dots)
    result = []
    for k, p in f.parts.items():
        if k == "J103":
            word = "T"
            lng = guides["T", "J103"]
            assert p["fit"] == "bare" and len(p["pads"]) == 2
            assert lng.distance(Point(*p["xy"])) < 1.6
        elif k in PADS:
            assert p["value"] == p["pads"][0][3].rsplit("/", 1)[-1]
            word = PADS[k]
            key = (word, k) if k not in ("TP108", "TP109") else (word, "")
            lng = guides[key]
            x, y = p["xy"]
            opening = next(
                area
                for area in sh.get_parts(f.geom["mask"])
                if area.contains(Point(x, y))
            )
            assert 0.15 <= lng.distance(opening) < 1.2, (k, lng.bounds)
            q = min(
                (lng.distance(Point(*a["xy"])), r)
                for r, a in f.parts.items()
                if r in PADS
            )
            assert q[1] == k, (k, q)
        else:
            word = k
            lng = guides[k, ""]
            assert p["fit"] == "fit"
        if k in FUNCTIONS:
            assert any(n == FUNCTIONS[k] for n, r in guides)
        x, y = p["xy"]
        u, v = lng.envelope.centroid.coords[0]
        result.append(
            {
                "ref": k,
                "side": s,
                "mm_x": round(vx(x, s), 4),
                "mm_y": round(y, 4),
                "silk": word,
                "ink_x": round(vx(u, s), 4),
                "ink_y": round(v, 4),
                "cue": FUNCTIONS.get(k, ""),
                "dot_1": "yes" if k in dots else "",
                "value": p["value"],
            }
        )
    if s == "B":
        for j, k in enumerate(["+", "-"]):
            pin = f.parts["J102"]["pads"]
            pos = guides[k, "J102"].centroid
            assert min((pos.distance(Point(x, y)), i) for i, x, y, n in pin)[1] == str(
                j + 1
            )
    print(
        s,
        len(f.words),
        "labels,",
        len(lines),
        "graphic lines,",
        len(dots),
        "pad-one dots,",
        len(strokes),
        "printed strokes;",
        gap,
    )
    return result


if __name__ == "__main__":
    assert __debug__
    rows = []
    d = Path(sys.argv[2])
    for s in "FB":
        rows.extend(review(Face(d, s)))
    assert len(rows) == len({r["ref"] for r in rows}) == 162
    with open("key.csv", "w") as stream:
        out = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
