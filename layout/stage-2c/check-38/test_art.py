"""Check the front art delta independently of the editor. KiCad coordinates are mm."""

import sys, math
from pathlib import Path
from collections import Counter
from kicad_mcp import sexpr as sx

G = sx.get_first


def items(d):
    tree = sx.load_file_checked(d / "Pocket.kicad_pcb")
    lines = {}
    rings = []
    other = []
    stamp = []
    for g in tree:
        if isinstance(g, list) and g[0] == "title_block":
            G(g, "rev")[1] = "rev"
        if (
            isinstance(g, list)
            and g[0] in ("gr_line", "gr_circle", "gr_text")
            and G(g, "layer")[1] == "F.SilkS"
        ):
            if g[0] == "gr_circle":
                rings.append(g)
                continue
            if g[0] == "gr_line":
                uid = G(g, "uuid")[1]
                assert uid not in lines
                lines[uid] = g
                continue
            if g[1].startswith("CARTBOY  "):
                stamp.append(g)
                continue
        other.append(g)
    assert len(stamp) == 1
    return lines, rings, stamp[0], other


def pair(t):
    return tuple(float(n) for n in t[1:])


def test(old, new):
    a, oldrings, original, control = items(old)
    b, rings, label, after = items(new)
    assert len(a) == 150 and not oldrings
    assert control == after, "unrelated board change"
    assert all(a.get(k) == v for k, v in b.items())
    removed = [v for k, v in a.items() if k not in b]
    counts = Counter()
    marks = [
        (104.88, 41.86),
        (106.13, 40.07),
        (108.41, 40.62),
        (110.622308, 41.400056),
        (113.02, 39.34),
        (124.37, 39.0),
        (127.65, 37.47),
    ]
    center = (115.7, 87.81)
    for g in removed:
        p = pair(G(g, "start"))
        q = pair(G(g, "end"))
        if abs(math.dist(p, center) - 2.02) < 0.00001:
            assert (
                abs(math.dist(q, center) - 2.32) < 0.00001
                or abs(math.dist(q, center) - 2.58) < 0.00001
            )
            counts["rays"] += 1
            continue
        choices = [
            j
            for j, m in enumerate(marks)
            if max(math.dist(m, p), math.dist(m, q)) < 0.8
        ]
        assert len(choices) == 1 and float(G(G(g, "stroke"), "width")[1]) < 0.25
        counts[choices[0]] += 1
    assert [counts[j] for j in range(7)] == [6] * 7, (
        "expected seven decorative crosses removed"
    )
    assert counts["rays"] == 9 and len(removed) == 51 and len(b) == 99
    assert len(rings) == 1, "expected one circular air guide"
    ring = rings[0]
    assert pair(G(ring, "center")) == center and G(ring, "fill")[1] == "no"
    radius = math.dist(pair(G(ring, "end")), center)
    pen = float(G(G(ring, "stroke"), "width")[1])
    assert pen >= 0.15 and radius - pen / 2 >= 1.85 and radius + pen / 2 < 2.10
    assert (
        radius > 1.9
        and G(label, "uuid") == G(original, "uuid")
        and label[1] == "CARTBOY  38R"
    )
    print(
        "7 stars and 9 rays removed; other front strokes, rear and non-art board records identical. Ring:",
        round(radius, 5),
        pen,
    )


if __name__ == "__main__":
    assert __debug__
    test(*map(Path, sys.argv[1:]))
