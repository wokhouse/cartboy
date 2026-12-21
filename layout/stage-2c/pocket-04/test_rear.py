import unittest

from rear import inspect_wires, layout, study


class Rear(unittest.TestCase):
    def test_clear_both_trials(self):
        for k in ("a", "b"):
            record = study(k)
            self.assertLess(record["low_z_gap"], 0)
            self.assertGreater(record["high_z_gap"], 0)
            self.assertTrue(record["wires"]["clear"])
            self.assertGreater(record["tool_gap"], 0)
            self.assertAlmostEqual(record["cart"][1], -19.4)
            self.assertAlmostEqual(record["cart"][3], 42.5)
            self.assertAlmostEqual(
                record["mouth_tests"][1]["bottom_space"], 37.5 * 148 / 90 - 3.4 - 50.5
            )
            self.assertLess(record["joint"]["panel_clear"], 0)
            self.assertGreater(record["joint"]["dropped_mm"], 10)
            self.assertLess(
                record["mouth_tests"][0]["bottom_space"],
                record["mouth_tests"][-1]["bottom_space"],
            )

    def test_compression(self):
        scene = layout("b")
        self.assertTrue(inspect_wires(scene, 6.25)["clear"])
        self.assertFalse(inspect_wires(scene, 4)["clear"])

    def test_tool(self):
        scene = layout("b")
        scene["sites"]["SW10"]["xy"] = scene["sites"]["P101"]["xy"]
        self.assertFalse(inspect_wires(scene, 6.25)["clear"])
