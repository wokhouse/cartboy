"""These tests are expected to reproduce failures, not to authorize a device."""

import unittest

import outcomes as o


class DeskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = o.assess()

    def test_coverage(self):
        self.assertEqual(set(self.data), {"USB", "TEMP", "LEVEL", "FAULT", "CHARGE"})
        self.assertTrue(all(row["decision"] == "HOLD" for row in self.data.values()))
        matrix = o.read(o.HERE / "fixture.csv")
        o.coverage(matrix)
        with self.assertRaises(ValueError):
            o.coverage(matrix + [matrix[0]])
        with self.assertRaises(ValueError):
            o.coverage(matrix[1:])
        with self.assertRaises(ValueError):
            o.coverage([{**matrix[0], "model_pins": "U3.55"}] + matrix[1:])

    def test_port(self):
        r = self.data["USB"]
        self.assertLess(r["largest_live_stop_V"], 0.001)
        self.assertGreater(r["silent_V"], 2)
        self.assertEqual(r["normal_command_overlap"], 0)

    def test_temperature(self):
        r = self.data["TEMP"]
        self.assertAlmostEqual(r["cold_mV"], -43.016, places=2)
        self.assertAlmostEqual(r["hot_mV"], -30.142, places=2)

    def test_level(self):
        r = self.data["LEVEL"]
        self.assertGreater(r["wrong_W"], r["commanded_W"])
        self.assertLess(r["wrong_A_V"], 0.1)
        self.assertGreater(r["requested_A_V"], 3)

    def test_shared_sensor_and_restart(self):
        r = self.data["FAULT"]
        self.assertLess(r["rest_V"], 0.001)
        self.assertGreater(r["false_edge_V"], 2)
        self.assertGreater(r["restart_V"], 2)
        self.assertLess(r["interrupted_V"], 0.001)
        self.assertLess(r["expired_V"], 0.001)

    def test_ineffective_charge_disable(self):
        r = self.data["CHARGE"]
        self.assertLess(r["ce_grounded_A"], -0.4)
        self.assertGreater(r["ce_normal_A"], 0)
        self.assertGreater(r["headroom_before_sys_mA"], 0)
