"""Check label z-order and both component views on the generated locator."""

import csv
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


def check(path):
    rows = {
        r["ref"]: r for r in csv.DictReader(Path("key.csv").read_text().splitlines())
    }
    doc = ET.parse(path).getroot()
    groups = doc.findall("{*}g")
    assert len(groups) == 2
    for side, face in zip("FB", groups):
        holes = [
            i
            for i, item in enumerate(face)
            if item.tag.endswith("text") and item.text.startswith("H")
        ]
        assert len(holes) == 4 and min(holes) > max(
            i for i, n in enumerate(face) if n.tag.endswith("path")
        ), "mount IDs hidden by plot"
        assert [
            face[i].text
            for i in sorted(
                holes, key=lambda j: (float(face[j].get("y")), float(face[j].get("x")))
            )
        ] == (["H1", "H2", "H3", "H4"] if side == "F" else ["H2", "H1", "H4", "H3"])
        labels = [n for n in face if n.get("class") == "mark"]
        assert {n.get("id") for n in labels} == {
            r for r, row in rows.items() if row["side"] == side
        }
        for item in labels:
            r = item.get("id")
            row = rows[r]
            assert item.get("tabindex") == "0", "no keyboard selection: " + r
            overlay = face.find(f"{{*}}g[@id='trace-{r}']")
            assert overlay is not None and list(face).index(overlay) > list(face).index(
                labels[-1]
            ), "obscured trace: " + r
            assert overlay.get("class") == "trace"
            assert (
                overlay.find("{*}path").get("d")
                == f"M{float(row['mm_x'])},{float(row['mm_y'])} L{float(row['ink_x'])},{float(row['ink_y'])}"
            )
            glyph = overlay.find("{*}path[@class='ink']")
            assert (
                glyph is not None
                and glyph.get("d")
                and glyph.get("fill-rule") == "evenodd"
            ), r
    print(
        "locator: visible H1-H4 on both faces,", len(rows), "component-to-silk overlays"
    )


if __name__ == "__main__":
    check(sys.argv[1])
