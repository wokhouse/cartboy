"""Check both healthy transfer and early false permission from a discharged TS."""

import unittest


class Timing(unittest.TestCase):
    def test_open_and_cold_false_entry(self):
        from timing import preflight

        for temp, lo, hi in [("open", 7.41, 15.42), (10, 9.56, 39.04)]:
            pair = preflight(temp)
            self.assertAlmostEqual(pair[0], lo, delta=0.02)
            self.assertAlmostEqual(pair[1], hi, delta=0.02)
            self.assertLess(pair[0], 12)
            self.assertGreater(pair[1], 12)

    def test_handoff(self):
        from timing import corners, transfer

        quiet = transfer()
        self.assertAlmostEqual(quiet["gap_ms"], 2.412, delta=0.002)
        self.assertAlmostEqual(quiet["overlap_ms"], 6.233, delta=0.002)
        result = corners()
        self.assertAlmostEqual(result["gap_leak_ms"], 0.518422, places=5)
        self.assertGreater(result["gap_ms"], 0)
        self.assertLess(result["gap_ms"], 1)
        self.assertGreater(result["overlap_ms"], 0)
        self.assertLess(result["cold_prime_mV"], 0)
        self.assertGreater(result["cold_run_mV"], 0)
        self.assertGreater(result["hot_run_mV"], 0)
        self.assertGreater(result["hot_prime_mV"], 0)
        self.assertLess(result["hot_both_mV"], 0)

    def test_blink(self):
        from timing import collapse

        p = collapse(3.0)
        self.assertAlmostEqual(p["trip_ms"], 5.79, delta=0.012)
        self.assertAlmostEqual(p["proof_1ms_V"], 1.228, delta=0.001)
        self.assertAlmostEqual(p["memory_50us_V"], 0.161, delta=0.001)

    def test_dynamic(self):
        from timing import transient

        slow = transient(2)
        fine = transient(1)
        for tag in (
            "ts_open_12ms",
            "ts_cold_12ms",
            "proof_1ms",
            "memory_50us",
            "gap_3ms",
            "overlap_7ms",
        ):
            self.assertAlmostEqual(slow[tag], fine[tag], delta=0.001)
        self.assertLess(fine["gap_3ms"], 0.235)
        self.assertGreater(fine["overlap_7ms"], 0.472)
        for tag in ("ts_open_12ms", "ts_cold_12ms"):
            self.assertGreater(fine[tag], 0.236)
            self.assertLess(fine[tag], 0.471)
        self.assertAlmostEqual(fine["proof_1ms"], 1.228, delta=0.001)
        self.assertAlmostEqual(fine["memory_50us"], 0.161, delta=0.002)

    def test_history_resets_before_proof(self):
        from timing import transient

        for dt in (2, 1):
            v = transient(dt)
            self.assertAlmostEqual(v["memory_drop_3ms"], 0.16430, delta=0.001)
            self.assertAlmostEqual(v["proof_low_3ms"], 0.57709, delta=0.001)
            self.assertAlmostEqual(v["proof_review_3ms"], 0.68601, delta=0.001)
            self.assertAlmostEqual(v["proof_low_7ms"], 0.25930, delta=0.001)
            self.assertLess(v["proof_low_7ms"], 0.471)
            self.assertGreater(v["proof_low_3ms"], 0.472)
