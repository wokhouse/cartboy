"""Registration and coverage for the two plan views."""

import csv
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image


class Maps(unittest.TestCase):
    def test_sites(self):
        self.assertTrue(Path("locator.svg").exists(), "missing locator")
        with open("groups.csv") as f:
            items = {r["ref"]: r for r in csv.DictReader(f)}
        for name in ("placement", "locator"):
            root = ET.parse(name + ".svg")
            tags = [t for t in root.iter() if t.get("data-ref")]
            self.assertCountEqual([t.get("data-ref") for t in tags], list(items))
            if name == "locator":
                for t in tags:
                    self.assertIn(
                        t.get("data-ref"),
                        [a.text for a in t.iter() if a.tag.endswith("}text")],
                    )
            else:
                self.assertEqual(
                    {t.get("data-number") for t in root.iter() if t.get("data-number")},
                    {str(i).zfill(2) for i in range(1, 14)},
                )

    def test_renders(self):
        for n in ["face", "back", "angle", "placement", "fit"]:
            p = Path(n + ".png")
            self.assertTrue(p.exists(), str(p))
            with Image.open(p) as f:
                self.assertGreater(f.width, 1450)
                self.assertGreater(f.height, 1450)
                if n in ("face", "back", "angle"):
                    a = f.getchannel("A")
                    x, y, u, v = a.getbbox()
                    self.assertGreater(min(x, y, f.width - u, f.height - v), 0)
                    if n != "angle":
                        line = a.crop(
                            (0, int(0.55 * f.height), f.width, int(0.60 * f.height))
                        )
                        left, _, right, _ = line.point(
                            lambda z: 255 if z > 128 else 0
                        ).getbbox()
                        self.assertAlmostEqual(
                            (right - left) / (v - y), 94 / 132, delta=0.001
                        )
                        if n == "face":
                            with open("groups.csv") as h:
                                pad = next(
                                    t for t in csv.DictReader(h) if t["ref"] == "P101"
                                )
                            i = round(left + float(pad["x_mm"]) * (right - left) / 94)
                            j = round(y + float(pad["y_mm"]) * (v - y) / 132)
                            red, green, blue = f.getpixel((i, j))[:3]
                            self.assertGreater(min(red, green) - blue, 75)


if __name__ == "__main__":
    unittest.main()
