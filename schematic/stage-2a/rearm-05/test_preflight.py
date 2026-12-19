import unittest

from charge import ntc
from preflight import bounds, screen
from timing import ladder


class Preflight(unittest.TestCase):
    def test_boundary_in_voltage_domain(self):
        hot, cold = ladder()
        data = bounds(hot, cold, 3.3, 38e-6, 1, 1)
        for name, temp, limit, i in (
            ("prime_cold_max", 10, cold, 0),
            ("prime_hot_min", 45, hot, 0),
            ("allow25_min", 25, cold, 0),
            ("allow25_max", 25, hot, 0),
            ("overlap_hot_min", 45, hot, 38e-6),
        ):

            def measured(r, t=temp, bias=i):
                return (3.3 / r + bias) / (1 / r + 1 / ntc(t))

            r = data[name]
            self.assertAlmostEqual(measured(r), limit)
            self.assertGreater(measured(0.99 * r), limit)
            self.assertLess(measured(1.01 * r), limit)
        self.assertAlmostEqual(data["allow25_max"], 130000, places=4)
        self.assertGreater(data["overlap_hot_min"], 288000)

    def test_no_single_change(self):
        result = screen()
        w = result["screen"]
        self.assertEqual(result["corners"], 4096)
        self.assertFalse(result["joint_feasible"])
        self.assertGreater(w["exit_ms"], 15.42)
        self.assertLess(w["prime_cold_max"], 100000)
        self.assertGreater(w["overlap_hot_min"], w["allow25_max"])
        self.assertEqual(result["decision"], "HOLD")
