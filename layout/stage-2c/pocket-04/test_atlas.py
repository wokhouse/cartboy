import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageChops


class Atlas(unittest.TestCase):
    def test_comparisons(self):
        for file in ("compare", "shifts", "power", "section", "clearance"):
            svg = ET.parse(file + ".svg")
            with Image.open(file + ".png") as im:
                self.assertGreater(im.width, 1700)
                self.assertGreater(im.height, 900)
                self.assertAlmostEqual(
                    im.width / im.height,
                    float(svg.getroot().get("width"))
                    / float(svg.getroot().get("height")),
                    places=2,
                )
        self.assertEqual(
            sum(x.get("data-site") is not None for x in ET.parse("shifts.svg").iter()),
            405,
        )
        self.assertEqual(
            sum(x.get("data-mm") is not None for x in ET.parse("power.svg").iter()), 6
        )
        self.assertEqual(
            sum(
                x.get("data-window") is not None
                for x in ET.parse("clearance.svg").iter()
            ),
            4,
        )

    def test_front(self):
        def front(folder):
            return {
                r: s
                for r, s in json.loads(Path(folder, "readback.json").read_text())[
                    "sites"
                ].items()
                if s["face"] == "F"
            }

        self.assertEqual(front("../a"), front("."))
        self.assertNotEqual(front("../origin"), front("."))
        for folder in ("../a/", ""):
            self.assertFalse(
                Path(folder + "face.png").read_bytes()
                == Path("../origin/face.png").read_bytes()
            )

    def test_distinct_renders(self):
        frames = []
        for folder in ("../origin/", "../a/", ""):
            with Image.open(folder + "back.png") as im:
                self.assertEqual(im.size, (1152, 1712))
                self.assertEqual(im.getchannel("A").getbbox()[1::2], (92, 1620))
                frames.append(im.convert("RGB"))
        for a, b in zip(frames, frames[1:]):
            self.assertIsNotNone(ImageChops.difference(a, b).getbbox())
        for folder in ("../origin/", "../a/", ""):
            data = json.loads(Path(folder + "readback.json").read_text())["sites"]
            with Image.open(folder + "back.png") as im:
                for ref in ("P101", "P102"):
                    x, y = data[ref]["xy"]
                    red, green, blue, _ = im.getpixel(
                        (
                            round(111 + (34.5 - x) * 930 / 34.5),
                            round(92 + y * 1528 / 56.733333),
                        )
                    )
                    self.assertTrue(min(red, green) > 150 and blue < 130, ref)
