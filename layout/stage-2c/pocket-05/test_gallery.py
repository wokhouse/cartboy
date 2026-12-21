import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image


class Gallery(unittest.TestCase):
    def test_matched(self):
        self.assertTrue(Path("look.png").exists())
        with Image.open("look.png") as frame:
            self.assertEqual(frame.size, (1800, 1640))
            im = frame.convert("RGB")

            def pixel(x, y):
                r, g, b = im.getpixel((x, y))
                return r < 62 and g < 79 and b < 100 and b - r > 12

            for x, top, expect in [(465, 192, 12.53), (1335, 230, 4.88)]:
                y = top + round((expect + 14) * 20)
                self.assertTrue(pixel(x, y))
                self.assertLessEqual(
                    abs(
                        min(a for a in range(top, y) if pixel(x, a)) - top - expect * 20
                    ),
                    2,
                )
                for sign in [1, -1]:
                    outer = x + 375 * sign
                    self.assertLessEqual(
                        abs(
                            min(j for j in range(375) if pixel(outer - j * sign, y))
                            - 4.88 * 20
                        ),
                        2,
                    )

    def test_checked_dimensions(self):
        self.assertTrue(Path("section.png").exists())
        for file in ["compare", "section", "power", "look"]:
            svg = ET.parse(file + ".svg")
            with Image.open(file + ".png") as im:
                self.assertGreaterEqual(im.width, 1800)
                self.assertAlmostEqual(
                    im.width / im.height,
                    float(svg.getroot().get("width"))
                    / float(svg.getroot().get("height")),
                    places=2,
                )
        scale = ET.parse("scale.svg")
        self.assertTrue(
            any(
                i.get("width") == "37.5"
                and abs(float(i.get("height")) - 59.766667) < 0.00001
                for i in scale.iter()
                if i.get("height")
            )
        )
        self.assertEqual(
            sum("data-strip" in n.attrib for n in ET.parse("power.svg").iter()), 4
        )
        self.assertEqual(
            sum("data-cut" in n.attrib for n in ET.parse("locator.svg").iter()), 2
        )

    def test_slot_in_orthos(self):
        for k in ("face", "back"):
            with Image.open(k + ".png") as image:
                for x in (10, 15, 25):
                    a = round(111 + 930 * (x if k == "face" else 34.5 - x) / 34.5)
                    self.assertEqual(
                        image.getpixel((a, round(92 + 1528 * 37.75 / 56.733333)))[3], 0
                    )

    def test_movement(self):
        import csv

        with open("moves.csv") as f:
            changes = list(csv.DictReader(f))
        self.assertEqual(len(changes), 135)
        self.assertEqual(sum(float(r["move_mm"]) > 0 for r in changes), 73)
        self.assertEqual(len([r for r in changes if r["face"][0] != r["face"][-1]]), 9)

    def test_wire_overlay(self):
        self.assertTrue(Path("carrier.svg").is_file())
        root = ET.parse("carrier.svg")
        paths = [x for x in root.iter() if x.get("data-wire")]
        self.assertEqual(len(paths), 4)
        for line in paths:
            self.assertEqual(len(line.get("points").split()), 8)
        with Image.open("carrier.png") as im:
            self.assertGreaterEqual(im.width, 2000)
