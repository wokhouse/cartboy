"""Acceptance tests for the desk model; no device interfaces."""

import unittest
from itertools import product

from study import (
    LEVELS,
    MODES,
    InletLatch,
    charging_ok,
    commands,
    journal_test,
    loaded_ok,
    loads,
    logic_trials,
    mutations,
    off_ok,
    power,
    probe,
    running,
    schedule,
    shorts,
    source,
    therm_ok,
    thermal,
    timing,
    traces,
    transients,
    trials,
    ts_secondary,
    window,
)


class Inlet(unittest.TestCase):
    def test_grants(self):
        for cc1, cc2, ccbit, pg, volts in product(
            [0, 0.4, 0.9, 1.65], [0, 0.4, 0.9, 1.65], [0, 1], [0, 1], [4.4, 4.9, 5.6]
        ):
            self.assertEqual(
                source(cc1, cc2, ccbit, pg, volts),
                bool(
                    ccbit
                    and pg
                    and volts == 4.9
                    and (cc1, cc2) in ((0.9, 0), (0, 0.9), (1.65, 0), (0, 1.65))
                ),
            )

    def test_reentry(self):
        trip = InletLatch()
        self.assertTrue(trip.sample(4.95, True, False))
        self.assertFalse(trip.sample(5.8, False, False))
        self.assertFalse(trip.sample(4.8, True, False))
        self.assertFalse(trip.sample(5.0, True, False))
        self.assertFalse(trip.sample(0, False, True))
        self.assertTrue(trip.sample(5.0, True, False))

    def test_supply(self):
        p = power()
        self.assertLess(p["uv_up"][1], 4.75)
        self.assertGreater(p["ov_up"][0], 5.05)
        self.assertLess(p["ov_up"][1], 5.5)
        self.assertLess(p["pregrant_A"], 0.5)
        self.assertLess(p["active_A"], 0.85)
        self.assertGreater(p["tracking_headroom_V"], 0)
        self.assertGreater(p["logic_min_V"], 2)
        self.assertLess(p["after_trip_guarantee_V"], 5.0)

    def test_actuators(self):
        for a, b in product((0, 1), repeat=2):
            if not a * b:
                self.assertFalse(commands("charge", 0, a, b)[-1])
        self.assertTrue(commands("charge", 1)[-1])


class Boundaries(unittest.TestCase):
    def test_temp(self):
        r = thermal()
        self.assertTrue(r["accept_25"])
        self.assertTrue(r["reject_at_10_45"])
        self.assertGreater(r["mapping_budget_C"], 0)
        self.assertGreater(ts_secondary()["mapping_budget_C"], 0)
        for v in (0, 4095):
            self.assertFalse(therm_ok([930, 930, v, 930]))
        self.assertFalse(therm_ok([930] * 4, bond=False))

    def test_levels(self):
        rows = loads()
        self.assertEqual(len(rows), 36)
        self.assertTrue(
            all(
                not r["eligible"]
                for r in rows
                if r["pack"] == 3.30 and r["code"] == "11"
            )
        )
        self.assertTrue(
            all(any(r["eligible"] and r["code"] == c for r in rows) for c in LEVELS)
        )
        for c in LEVELS:
            for other, n in LEVELS.items():
                self.assertEqual(window(c, n), c == other)
        self.assertFalse(window("10", 2.6))

    def test_short(self):
        d = shorts()
        self.assertGreater(d["trip_A"][0], d["valid_A_max"])
        self.assertLess(d["trip_A"][1], 3)
        self.assertLess(d["candidate_stop_us"], d["proposed_ceiling_us"])
        self.assertFalse(d["hardware_pass"])

    def test_contact(self):
        d = probe()
        self.assertTrue(d["accept_range"])
        self.assertTrue(d["reject_short"])
        self.assertTrue(d["reject_open"])

    def test_time(self):
        self.assertLess(timing()["latest_s"], 0.51)
        self.assertLess(timing()["scan_us"], 100)


class Interlock(unittest.TestCase):
    def test_held(self):
        for mode in MODES:
            x = running(mode)
            self.assertTrue(x.live)
            x.stop("normal")
            self.assertFalse(x.live)
            self.assertFalse(x.commit(mode))
            self.assertFalse(x.finish(False))
            self.assertFalse(x.commit(mode))
            self.assertTrue(x.finish(True))
            self.assertFalse(x.commit(mode))
            self.assertTrue(x.idle())
            self.assertTrue(x.commit(mode))

    def test_loss(self):
        for mode in MODES:
            x = running(mode)
            self.assertTrue(x.reboot().locked_out)
            x.stop("severe")
            self.assertFalse(x.finish(True))
            y = x.reboot()
            self.assertTrue(y.locked_out)
            self.assertFalse(y.service(True, True))
            self.assertFalse(y.service(False, True))
            self.assertFalse(y.service(True, False))
            self.assertFalse(y.service(True, True))
            y.service(False, True)
            self.assertTrue(y.service(True, True))
            self.assertFalse(y.live)

    def test_timeout(self):
        for mode, wire in product(("draw", "preheat"), ("A", "B", "none")):
            x = running(mode)
            x.observe(True, True, wire, 6_000_000)
            self.assertFalse(x.live)
            self.assertEqual(x.state, "timeout")
            self.assertTrue(x.finish(True))
            self.assertEqual(x.state, "locked")

    def test_early_short(self):
        x = running("draw")
        x.check(overcurrent=True)
        self.assertTrue(x.locked_out)
        self.assertFalse(x.live)

    def test_opportunities(self):
        results = trials()
        self.assertGreater(len(results), 70)
        self.assertTrue(all(t["ok"] for t in results))
        self.assertTrue(all(mutations().values()))

    def test_durable(self):
        self.assertGreater(journal_test()["cases"], 100)
        self.assertTrue(journal_test()["normal_boot"])


class Integration(unittest.TestCase):
    def test_analog(self):
        self.assertTrue(off_ok())
        for key, value in [
            ("poles", True),
            ("rail", 0.3),
            ("terminal", 0.091),
            ("load_a", 0.10),
            ("charge_a", 0.05),
            ("timems", 80),
            ("valid", False),
            ("vfeed", 2.1),
            ("pending", True),
        ]:
            self.assertFalse(off_ok(**{key: value}), key)
        for code in LEVELS:
            self.assertTrue(loaded_ok(code, code, LEVELS[code], LEVELS[code] / 1.40))
            self.assertFalse(loaded_ok(code, code, LEVELS[code], 0.03))
            self.assertFalse(loaded_ok(code, code, LEVELS[code], 3.8))
            self.assertFalse(loaded_ok(code, "10", LEVELS[code], LEVELS[code] / 1.4))

    def test_scan(self):
        self.assertEqual(schedule()["frames"], 48)
        self.assertLess(schedule()["vplus_interval_us"], 12)
        self.assertLess(schedule()["collapse_path_us"], 50)

    def test_exposure(self):
        for t in transients():
            self.assertFalse(t["pole_path_after_cut"])
            self.assertLessEqual(t["first_A"], shorts()["capacitive_peak_envelope_A"])
        self.assertLess(shorts()["capacitive_peak_envelope_A"], 240)

    def test_severe_priority(self):
        for mode in MODES:
            x = running(mode)
            x.stop("timeout")
            x.check(overcurrent=True)
            self.assertFalse(x.finish(True))
            self.assertTrue(x.reboot().locked_out)
            self.assertFalse(x.service(False, True, local=False))
            self.assertFalse(x.service(True, True, local=False))

    def test_bias(self):
        for cc, pg, good, seat, sensor in product((True, False), repeat=5):
            f = charging_ok(
                0.9, 0, cc, pg, 4.9, [932] * 4, seat, good, 0.38 if sensor else 0.11, 0
            )
            self.assertEqual(f, cc and pg and good and seat and sensor)
        self.assertFalse(
            charging_ok(0.9, 0, True, True, 4.9, [932] * 4, True, True, 0.38, 0.06)
        )

    def test_coverage(self):
        self.assertEqual(logic_trials(), 32768)
        self.assertTrue(all(t["ok"] for t in trials()))
        self.assertTrue(
            all(t["all_corners_in_inner_window"] for t in loads() if t["eligible"])
        )
        self.assertEqual(len([r for r in traces() if r["step"] == "charge"]), 1)


if __name__ == "__main__":
    unittest.main()
