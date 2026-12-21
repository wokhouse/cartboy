"""Translate existing native footprints in a disposable project. No routing operations."""

import csv
import sys
from pathlib import Path

import pcbnew as k

from test_board import rows

BASE = Path("../pocket-03")
SPEAKER = (22.5, 38, 33.5, 53)
# Wires start here, below the raised shelf. This box is NOT a column through the pack.
LANDS = {"a": (20.85, 29, 24.25, 36.4), "b": (14.08, 21.4, 17.48, 28.58)}


def targets(variant):
    common = {
        r: (round(9.8 + i * 1.235, 4), 5.875)
        for i, r in enumerate("C11 C12 C17 C10 R7 C9".split())
    }
    common.update(
        {
            "C31": (32.58, 17.025),
            "C32": (29.66, 16.65),
            "C18": (25.35, 51.95),
            "C19": (25.35, 54.2),
            "R20": (14.95, 20.4),
            "R22": (25.55, 20.4),
            "R21": (27.45, 21.98),
            "R112": (2.2, 38.65),
            "C26": (23.35, 22.30),
            "C28": (18.82, 28.05),
            "C27": (11.6575, 34.1),
            "P101": (22.55, 30.85),
            "P102": (22.55, 34.55),
        }
    )
    if variant == "b":
        common.update(
            {
                "U5": (9.45, 24.05),
                "C29": (12.7, 24.05),
                "R13": (9.75, 26.85),
                "R14": (12.05, 26.85),
                "R16": (9.75, 28.35),
                "R15": (12.05, 28.35),
                "U4": (16.60, 30.70),
                "C28": (18.78, 28.05),
                "U3": (24.95, 27.70),
                "C25": (21.65, 27.95),
                "C26": (24.25, 24.30),
                "R8": (21.65, 26.45),
                "P101": (15.78, 23.18),
                "P102": (15.78, 26.8),
            }
        )
    return common


def pt(x, y):
    return k.VECTOR2I(round((x + 100) * 1e6), round((y + 35) * 1e6))


def make(variant):
    assert variant in LANDS and Path.cwd().name == variant
    src = BASE / "Pocket.kicad_pcb"
    board = k.LoadBoard(str(src.resolve()))
    bparts = {f.GetReference(): f for f in board.GetFootprints()}
    groups = rows(BASE / "groups.csv")
    wanted = targets(variant)
    assert wanted.keys() <= bparts.keys()
    for row in groups:
        ref = row["ref"]
        if ref in wanted:
            x, y = wanted[ref]
            bparts[ref].SetPosition(pt(x, y))
            row.update(x_mm=x, y_mm=y)
    with open("groups.csv", "w") as f:
        w = csv.DictWriter(f, fieldnames=list(groups[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(groups)
    version = "2c.04" + variant
    block = board.GetTitleBlock()
    block.SetRevision(version)
    board.SetTitleBlock(block)
    dr = board.Drawings()
    changes = set()
    for i in range(dr.size()):
        if dr[i].Type() == k.PCB_TEXT_T:
            label = k.Cast_to_PCB_TEXT(dr[i])
            text = label.GetText()
            if "2c.03" in text:
                label.SetText(text.replace("2c.03", version))
                changes.add("title")
            if text == "05":
                label.SetPosition(bparts["U3"].GetPosition())
                changes.add("audio")
            if text == "raised speaker   30 x 20":
                label.SetText("11 x 15")
                label.SetPosition(pt(28, 45.5))
                changes.add("note")
            if text.startswith("raised pack gauge"):
                label.SetPosition(pt(13.6, 15.6))
        if dr[i].Type() != k.PCB_SHAPE_T or dr[i].GetLayer() != k.User_3:
            continue
        g = k.Cast_to_PCB_SHAPE(dr[i])
        if g.GetShapeStr() == "Rect":
            if g.GetStart() == pt(27.05, -1.5):
                x, y, u, v = LANDS[variant]
                changes.add("leads")
            elif g.GetStart() == pt(2.25, 35.65):
                x, y, u, v = SPEAKER
                changes.add("speaker")
            else:
                continue
            g.SetStart(pt(x, y))
            g.SetEnd(pt(u, v))
        elif g.GetShapeStr() == "Line" and g.GetStart() == pt(31.1, 29):
            g.SetEnd(pt(31.1, 38))
            changes.add("chord")
    assert changes == {"title", "audio", "note", "leads", "speaker", "chord"}, changes
    assert k.SaveBoard(str(Path("Pocket.kicad_pcb").resolve()), board, True)
    print(version, len(wanted), "translations")


if __name__ == "__main__":
    make(sys.argv[1])
