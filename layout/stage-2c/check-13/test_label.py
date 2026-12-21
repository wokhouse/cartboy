import json
import unittest
from pathlib import Path


class Board(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(Path("scan.json").read_text())

    def test_usb(self):
        text = Path("Pocket.kicad_pcb").read_text()
        for t in [
            text,
            Path("USB.kicad_sch").read_text(),
            Path("parts.csv").read_text(),
        ]:
            for v in ("C25100", "0402WGF270JTCE"):
                self.assertEqual(t.count(v), 2)
            for v in ("C25099", "0402WGF2700TCE"):
                self.assertEqual(t.count(v), 0)

    def test_inductor(self):
        self.assertIn(
            "(start -3.3 -3.5)", Path("Trial65.pretty/FXL0630.kicad_mod").read_text()
        )
        t = (
            Path("Pocket.kicad_pcb")
            .read_text()
            .split('"Trial65:FXL0630"')[1]
            .split("(embedded_fonts")[0]
        )
        self.assertIn("(start -3.3 3.5)", t)

    def test_old_ink_removed(self):
        self.assertEqual(len(self.data["stock"]), 0)

    def test_legends(self):
        ink = self.data["legend"]
        texts = {(s, t) for s, t, *rest in ink}
        for face, words in [
            ("F", "A B UP DN L R SEL STA ON OFF"),
            ("B", "BOOT RST + -"),
        ]:
            self.assertFalse({(face, w) for w in words.split()} - texts)
        for s, t, x, y, d, w, h, z, m in ink:
            self.assertEqual(m, s == "B")
            self.assertGreaterEqual(h, 1.016)
            self.assertGreaterEqual(z, 0.15)


if __name__ == "__main__":
    unittest.main()
