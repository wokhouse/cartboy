"""Cut and bridge the real artwork in memory. Never write the damaged board."""

import unittest
from pathlib import Path

from shapely import box


class Artwork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert Path(__file__).with_name("artwork.py").exists(), (
            "no independent copper check"
        )
        import artwork

        cls.data = artwork.inspect_board(Path("."))

    def test_actual(self):
        a = self.data
        self.assertEqual(a["metrics"]["numbered_lands"], 381)
        self.assertEqual(a["metrics"]["functional_nets"], 60)
        self.assertEqual(a["metrics"]["front_sites"], 84)
        self.assertGreater(a["metrics"]["paste_to_bore_mm"], 0.20)
        self.assertEqual(a["metrics"]["key_combinations"], 256)

    def damage(self, modify):
        from artwork import group

        a = self.data
        copper = a["copper"].copy()
        copper["F"] = modify(copper["F"])
        return group(copper, a["holes"], a["terminals"])[:2]

    def test_open(self):
        self.assertEqual(
            self.damage(lambda g: g - box(24, 98.16, 24.2, 98.44)),
            ([], ["/05    USB-C/LINK_N"]),
        )

    def test_bridge(self):
        self.assertEqual(
            self.damage(lambda g: g | box(24, 98.25, 24.2, 98.75)),
            ([["/05    USB-C/LINK_N", "/05    USB-C/LINK_P"]], []),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
