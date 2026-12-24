"""Read the complete native board. Only the title paths, one text and rev may differ."""

import sys
from collections import Counter
from pathlib import Path
from kicad_mcp import sexpr as sx

G = sx.get_first


def parts(d):
    b = sx.load_file_checked(d / "Pocket.kicad_pcb")
    rev = G(G(b, "title_block"), "rev")
    value = rev[1]
    rev[1] = "revision"
    paths = {}
    rest = []
    stamp = []
    for t in b:
        if (
            isinstance(t, list)
            and t[0] == "gr_line"
            and G(t, "layer")[1] == "F.SilkS"
            and float(G(G(t, "stroke"), "width")[1]) == 0.315
        ):
            uid = G(t, "uuid")[1]
            assert uid not in paths
            paths[uid] = [tuple(map(float, G(t, k)[1:])) for k in ("start", "end")]
            continue
        if (
            isinstance(t, list)
            and t[0] == "gr_text"
            and G(t, "uuid")[1] == "c7a11309-80a7-549f-b8e2-bebcf31c953a"
        ):
            stamp.append(t)
            continue
        rest.append(t)
    assert len(stamp) == 1 and len(paths) == 45
    return value, paths, stamp[0], rest


def test(control, trial):
    rev, old, footer, before = parts(control)
    rev2, new, version, after = parts(trial)
    assert rev == "2c.38" and footer[1] == "CARTBOY  38R"
    assert old.keys() == new.keys() and before == after, (
        "unrelated board records changed"
    )
    assert version[1] == "39R" and G(version, "layer")[1] == "F.SilkS", (
        "expected only 39R in place of bottom title"
    )
    assert rev2 == "2c.39"
    x, y, a = map(float, G(version, "at")[1:])
    assert 124 < x < 127 and y < 36.05 and a == 0

    # Each endpoint must belong to the original letter, now on an upright grid.
    # Compare slopes using the actual vertical stems, not a label italic flag.
    def decode(x, y):
        i = round((x - 110.425 - 0.645) / 1.96)
        col = (x - 110.425 - i * 1.96) / 0.3225
        row = (y - 35.595) / 0.217
        assert (
            0 <= i < 7 and abs(col - round(col)) < 1e-5 and abs(row - round(row)) < 1e-5
        ), "wordmark not upright"
        assert 0 <= round(col) <= 4 and 0 <= round(row) <= 6
        return i, str(round(col)) + str(round(row))

    def edges(s):
        return Counter(
            tuple(sorted((a, b)))
            for path in s.split("/")
            for a, b in zip(path.split(), path.split()[1:])
        )

    expected = [
        "41 30 10 01 05 16 36 45",
        "06 01 10 30 41 46/03 43",
        "06 00 30 41 42 33 03/23 46",
        "00 40/20 26",
        "00 30 41 42 33 03/33 44 45 36 06 00",
        "10 30 41 45 36 16 05 01 10",
        "00 02 24 42 40/24 26",
    ]
    actual = [Counter() for _ in expected]
    for p, q in new.values():
        i, a = decode(*p)
        j, b = decode(*q)
        assert i == j
        actual[i][tuple(sorted((a, b)))] += 1
    assert actual == list(map(edges, expected))
    print("Upright CARTBOY, 45 strokes, 39R at top; all other board records identical.")


if __name__ == "__main__":
    assert __debug__
    test(*map(Path, sys.argv[1:]))
