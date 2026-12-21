"""Check saved rasters, registration, references and 1:1 art. No physical-fit claim."""

import json
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from PIL import Image


class Views(unittest.TestCase):
    def test_image(self):
        for n in ("face", "back", "angle", "left"):
            with Image.open(n + ".png") as im:
                a = im.getchannel("A")
                x, y, r, b = a.getbbox()
                self.assertTrue(x > 0 and y > 0 and r < im.width and b < im.height)
                if n in ("face", "back"):
                    self.assertEqual((y, b), (92, 1620))
                    self.assertEqual(
                        a.crop((0, 100, im.width, 101)).getbbox(), (111, 0, 1041, 1)
                    )
                if n == "left":
                    self.assertEqual((x, r), (102, 1746))

    def test_key_marks(self):
        self.assertTrue(Path("fit.png").is_file())
        with Image.open("fit.png") as im:
            self.assertEqual(im.size, (2460, 1590))
            im = im.convert("RGB")

            def pixel(x, y, x0):
                return im.getpixel(
                    (round((x0 + 12.8 * x) * 1.5), round((212 + 12.8 * y) * 1.5))
                )

            dark = (26, 33, 44)
            for y in (11.05, 18.15):
                self.assertEqual(pixel(3.55, y, 1060), dark)
                self.assertNotEqual(pixel(30.95, y, 1060), dark)
            for x, y in ((8.7, 42.8), (8.7, 52.1), (4.05, 47.45), (13.35, 47.45)):
                self.assertLess(max(pixel(x, y, 243)), 100)
            for x, y in ((29.45, 45.4), (21.65, 49.65)):
                red, green, _blue = pixel(x, y + 1.9, 243)
                self.assertGreater(red, green + 60)

    def test_ref_coverage(self):
        self.assertTrue(Path("locator.svg").is_file())
        names = [
            el.get("data-ref")
            for el in ET.parse("locator.svg").iter()
            if el.get("data-ref")
        ]
        expected = json.loads(Path("readback.json").read_text())["sites"]
        self.assertEqual(Counter(names), Counter(expected.keys()))

    def test_paper(self):
        self.assertTrue(Path("scale.svg").is_file())
        root = ET.parse("scale.svg").getroot()
        self.assertEqual(
            [root.get(i) for i in ("width", "height", "viewBox")],
            ["215.9mm", "279.4mm", "0 0 215.9 279.4"],
        )
        self.assertTrue(Path("scale.pdf").is_file())
        self.assertEqual(Path("scale.pdf").read_bytes()[:5], b"%PDF-")
