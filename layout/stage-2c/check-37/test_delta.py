"""A silk edit may change text size/position and revision; never the design below it."""

import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


def strip_text(root, rev):
    body = (root / "Pocket.kicad_pcb").read_text()
    stamp = f'(rev "2c.{rev}")'
    assert body.count(stamp) == 1
    body = body.replace(stamp, '(rev "*")')
    labels = {}

    def save(m):
        s = m[0]
        if not re.search(r'\(layer "[FB]\.SilkS"\)', s):
            return s
        tag = re.search(r'\(uuid "([^"]+)"', s)[1]
        assert tag not in labels
        name = re.search(r'gr_text "([^"]+)"', s)[1]
        at = tuple(map(float, re.search(r"\(at ([^)]+)\)", s)[1].split()))
        h, w = map(float, re.search(r"\(size ([^)]+)\)", s)[1].split())
        rest = re.sub(r"\((at|size) [^()]+\)", r"(\1)", s).replace(
            "CARTBOY  " + rev + "R", "CARTBOY  REV"
        )
        labels[tag] = (name, at, h, w, rest)
        return ""

    base = re.sub(r"(?ms)^\t\(gr_text .*?^\t\)\n", save, body)
    assert len(labels) == 191
    return base, labels


def plot(p):
    text = p.read_text().splitlines()
    # Keep all actual draw commands. Drop only creation time and the project revision token.
    return [
        row.replace(",2c.37*%", ",2c.36*%") if row.startswith("%TF.ProjectId,") else row
        for row in text
        if not row.startswith(
            (
                "%TF.CreationDate,",
                "G04 Created by KiCad (PCBNEW ",
                "; DRILL file KiCad ",
                "; #@! TF.CreationDate,",
            )
        )
    ]


def compare(a, b):
    x, labels = strip_text(a, "36")
    y, edited = strip_text(b, "37")
    assert x == y and labels.keys() == edited.keys(), "non-text edit or missing label"
    scene, scene2 = [json.loads((d / "scene.json").read_text()) for d in (a, b)]
    assert scene["parts"] == scene2["parts"] and len(scene["parts"]) == 162
    lines = Counter(tuple(v) for v in scene["lines"])
    assert lines == Counter(tuple(v) for v in scene2["lines"])
    assert len(scene["lines"]) == 757
    counts = Counter()
    wider = []
    for tag, (name, at, h, w, rest) in labels.items():
        title, pt, hh, ww, v = edited[tag]
        assert rest == v and title == name.replace("CARTBOY  36R", "CARTBOY  37R"), tag
        assert hh == max(h, 1.0) and ww >= w
        if ww > w:
            wider.append(name)
        counts["raised"] += h < hh
        counts["repositioned"] += at != pt
        counts["reoriented"] += at[2] != pt[2]
        if name in (
            "+",
            "-",
            "BAT",
            "T",
            "GAME",
            "CTRL",
            "SWD",
            "SPK",
            "A",
            "B",
            "UP",
            "L",
            "R",
            "SEL",
            "STA",
            "BOOT",
            "LCD",
            "SD",
            "RST",
            "IO",
            "VG",
            "USB-C",
            "AIR",
            "OUT",
            "OFF",
            "ON",
            "DN",
            "ISO",
            "GUARD",
            "UPDI",
            "RGB",
            "G",
            "D",
            "V",
            "C",
            "X",
        ):
            assert at[2] == pt[2] and math.dist(at[:2], pt[:2]) < 0.85, name
            if name in ("+", "-", "BAT", "T"):
                assert at == pt
    assert (
        counts["raised"] == 156
        and counts["repositioned"] == 145
        and sorted(wider) == sorted(["L2", "L1", "L101", "L102", "SW3", "SW7"])
    )
    for p in [
        "routes.json",
        "saved-pads.json",
        "included.csv",
        "readback.json",
        "outside.csv",
        "pad-review.csv",
    ]:
        assert (a / p).read_bytes() == (b / p).read_bytes(), p

    def inventory(d):
        return {
            p.relative_to(d)
            for f in ("films", "drills")
            for p in (d / f).iterdir()
            if p.suffix != ".gbrjob"
        }

    files = inventory(a)
    assert files == inventory(b) and len(files) == 15
    different = {p.suffix for p in files if plot(a / p) != plot(b / p)}
    assert different == {".gbo", ".gto"}, different
    keys = list(csv.DictReader((b / "key.csv").open()))
    assert len(keys) == 162

    def span(row):
        return math.dist(
            [float(row["mm_x"]), float(row["mm_y"])],
            [float(row["ink_x"]), float(row["ink_y"])],
        )

    far = max(keys, key=span)
    result = dict(
        changes=dict(counts),
        width_increased=sorted(wider),
        preserved_graphics=len(scene["lines"]),
        unchanged_sites=len(keys),
        unchanged_nonsilk_plots=13,
        changed_plots=sorted(different),
        furthest_reference=far["ref"],
        distance_mm=round(span(far), 4),
    )
    print(result)
    (b / "delta.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    assert __debug__
    compare(*map(Path, sys.argv[1:]))
