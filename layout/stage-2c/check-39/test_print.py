"""Test the two factory cutoffs independently on KiCad text and actual printed words."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path


def test(d):
    native = json.loads((d / "scene.json").read_bytes())["txt"]
    plotted = list(csv.DictReader((d / "legend.csv").open()))
    assert Counter((t[0], t[1], t[2]) for t in native) == Counter(
        (t["side"], t["owner"], t["text"]) for t in plotted
    )
    words = [t for t in plotted if t["text"] not in ("+", "-")]
    assert len(native) == 191 and len(words) == 187
    assert Counter(
        (t["owner"], t["text"]) for t in plotted if t not in words
    ) == Counter([("J102", "+"), ("J102", "-"), ("P101", "+"), ("P102", "-")])
    problems = dict(
        height=sum(t[6] < 1 for t in native),
        stroke=sum(t[7] < 0.15 for t in native),
        printed=sum(float(t["ink_span_mm"]) < 1 for t in words),
    )
    assert not any(problems.values()), problems
    assert all(
        t[5] >= 0.60 and t[8] in (-90, 0, 90) and t[9] == (t[0] == "B") for t in native
    )
    assert (
        all("CARTBOY" not in r["text"] and r["text"] != "38R" for r in words)
        and sum(r["text"] == "39R" for r in words) == 1
    )
    print(
        "187 labels + 4 polarity signs, min nominal / stroke / printed word (mm):",
        min(t[6] for t in native),
        min(t[7] for t in native),
        min(float(r["ink_span_mm"]) for r in words),
    )


if __name__ == "__main__":
    assert __debug__
    test(Path(sys.argv[1]))
