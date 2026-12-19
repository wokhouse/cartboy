"""Analytic bounds and independent passive transients. No timer macromodel."""

import math
import unittest


class Timing(unittest.TestCase):
    def test_both_temperature_endpoints(self):
        from timing import corners

        w = corners()
        # Test the old failures separately before asking how long settling takes.
        self.assertGreater(w["cold_prime_mV"], 0)
        self.assertGreater(w["hot_prime_mV"], 0)
        self.assertGreater(w["hot_clamped_mV"], 0)
        self.assertLess(w["hot_both_mV"], 0)
        self.assertGreater(w["cold_clamped_mV"], 0)
        self.assertGreater(w["room_mV"], 0)
        self.assertGreater(w["gap_ms"], 0)
        self.assertLess(w["gap_ms"], 3)
        self.assertGreater(w["open_latest_ms"], 10)
        self.assertEqual(w["cases"], 2**15)

    def test_endpoints_track_resistors(self):
        from timing import corners
        from check import HERE, rows

        p = rows(HERE / "parts.csv")
        with self.assertRaisesRegex(ValueError, "R40"):
            corners([{**x, "code": "C25803"} if x["ref"] == "R40" else x for x in p])
        with self.assertRaisesRegex(ValueError, "R32"):
            corners([x for x in p if x["ref"] != "R32"])

    def test_current(self):
        from timing import currents

        c = currents()
        self.assertTrue(0.4 < c["min_floor_A"] < c["max_floor_A"] < 1)
        self.assertTrue(2.3 < c["min_top_A"] < c["max_top_A"] < 3.1)
        self.assertGreater(c["allow_min_ms"], 1)
        self.assertLess(c["allow_max_ms"], 5)
        self.assertLess(c["allow_min_ms"], c["allow_max_ms"])
        self.assertAlmostEqual(c["nominal_top_A"], 3.3 * 2550 / 102550 / 0.030)

    def test_pressure_deadline(self):
        from timing import pressure, deadlines

        self.assertAlmostEqual(pressure(3.3, 2.2), 4.7 * math.log(3))
        self.assertIsNone(pressure(2.2, 2.2))
        self.assertIsNone(pressure(2.1, 2.2))
        self.assertGreater(pressure(2.5, 2.2), pressure(3.3, 2.2))
        d = deadlines()
        self.assertIsNone(d["qualified_ms"])
        self.assertAlmostEqual(d["early_4V5_ms"], 0.7)
        self.assertAlmostEqual(d["main_4V5_ms"], 3290.0)
        self.assertGreater(d["pressure_3V3_s"][0], 3)
        self.assertIsNone(d["pressure_2V1_s"])

    def test_load_transient(self):
        from timing import transient

        coarse = transient(2)
        fine = transient(1)
        for k, v in fine.items():
            self.assertAlmostEqual(coarse[k], v, delta=0.005, msg=k)
        self.assertGreater(fine["healthy_min_mV"], 18)
        self.assertGreater(fine["delayed_min_mV"], 18)
        self.assertGreater(fine["open_1ms_mV"], 18)
        self.assertLess(fine["open_5ms_mV"], 18)
        self.assertLess(fine["lost_9ms_mV"], 18)
        self.assertGreater(fine["lost_10ms_mV"], 35)
        self.assertAlmostEqual(
            fine["ts_open_10ms_V"],
            3.3 * (1 - math.exp(-0.010 / (1e-6 * (2551 + 1 / (1 / 1e5 + 1 / 470000))))),
            places=4,
        )
        self.assertGreater(fine["ts_open_10ms_V"], 0.2358)
        self.assertLess(fine["ts_open_10ms_V"], 0.4714)
        self.assertLess(fine["gap_4ms_V"], 0.235)

    def test_bank_precedes_converter(self):
        from timing import discharge

        for c in (10, 20):
            for r in (0.07, 0.15):
                sample = discharge(c, r)
                self.assertAlmostEqual(sample["peak_A"], 2.1326602 / r, places=3)
                self.assertAlmostEqual(
                    sample["shunt_uJ"], c * 2.1326602**2 / 2 * 0.03 / r, delta=0.025
                )
                self.assertGreater(sample["peak_A"], 10)
                self.assertLess(sample["final_V"], 0.001)
