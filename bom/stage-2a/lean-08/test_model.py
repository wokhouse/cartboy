"""08 benchless acceptance: healthy controls, then faults at the same inputs."""

import unittest
from pathlib import Path


class Thermal(unittest.TestCase):
    def test_hot_after_positive_control(self):
        self.assertTrue(
            Path(__file__).with_name("model.py").exists(), "08 circuit model absent"
        )
        import model as m

        for fault in ("none", "U12.13", "U10.13", "feed-weld", "CE-ground"):
            with self.subTest(fault=fault):
                history = m.thermal(fault, 4700)
                self.assertLess(history["active"]["cell_A"], -0.4)
                self.assertGreater(history["active"]["feed"], 1)
                self.assertGreaterEqual(history["trip"]["cell_A"], 0)
                if fault == "U12.13":
                    self.assertLess(history["trip"]["feed"], 0.35)
                if fault == "U10.13":
                    self.assertGreater(history["trip"]["ce_n"], 1.3)
        with self.assertRaises(ValueError):
            m.thermal("U12.10", 4700)

    def test_known_limits_are_exposed(self):
        import model as m

        self.assertLess(m.thermal("feed-weld", 4700)["held"]["cell_A"], -0.4)
        self.assertLess(m.thermal("U12.14", 18410)["trip"]["cell_A"], -0.4)
        for ohms in (18410, 4700, 1, 1e9):
            self.assertGreaterEqual(m.thermal("none", ohms)["trip"]["cell_A"], 0)


class Draw(unittest.TestCase):
    def test_intent_and_drop(self):
        import model as m

        self.assertTrue(hasattr(m, "Guard"), "no pressure latch")
        g = m.Guard()
        self.assertEqual(g.edge(False, False), "00")
        self.assertEqual(g.edge(True, False), "00")
        self.assertEqual(g.edge(True, True), "11")
        self.assertEqual(g.edge(True, False), "00")
        self.assertEqual(g.edge(True, True), "10")
        self.assertEqual(g.edge(False, False), "00")
        g.edge(True, False)
        self.assertEqual(g.edge(True, True), "11")
        self.assertEqual(g.edge(False, True), "10")
        self.assertEqual(g.edge(True, True), "10")
        self.assertEqual(g.starts, 2)

    def test_frozen_enable(self):
        import model as m

        for event in [
            dict(cc1=0.42),
            dict(cc2=0.42),
            dict(usb=5),
            dict(amps=3),
            dict(age=2.4),
            dict(kill=True),
        ]:
            g = m.Guard()
            g.edge(True, False)
            self.assertEqual(g.edge(True, True), "11")
            self.assertEqual(g.edge(True, True, **event), "10")
            self.assertEqual(g.edge(True, True), "10")
            g.edge(True, False)
            self.assertEqual(g.edge(True, True), "10")
        self.assertEqual(m.Guard().edge(False, True), "10")

    def test_downstream_not_upstream(self):
        import model as m

        for level in m.sim.m.BITS:
            for r in (1.30, 1.40, 1.50):
                z = m.socket("11", level, r)
                self.assertGreater(z["load_V"], 2.0)
                self.assertLess(z["load_V"], 3.0)
                self.assertAlmostEqual(z["load_V"] / r, z["rsock"] / 0.03, places=5)
            off = m.socket("10", level, 1.4)
            self.assertGreater(off["out"], 2.0)
            self.assertLess(off["load_V"], 0.001)
            self.assertGreater(m.socket("10", level, 1.4, weld=True)["load_V"], 2.0)
            for other in ("00", "01"):
                self.assertLess(m.socket(other, level, 1.4)["load_V"], 0.001)


class UX(unittest.TestCase):
    def test_host_accepts_and_refuses(self):
        import model as m

        self.assertTrue(hasattr(m, "experience"), "host mapping absent")
        e = m.experience()
        self.assertEqual(e["boot"]["mode"], "locked")
        self.assertEqual(e["preheat"]["result"], "unsupported")
        for k in ("low", "middle", "high"):
            self.assertEqual(e[k]["pair"], "11")
            self.assertEqual(e[k]["observed"], "unknown")
            self.assertGreater(e[k]["tip_V"], 2.0)
        self.assertEqual(e["busy"]["result"], "busy")
        self.assertEqual(e["busy"]["level"], "low")
        self.assertEqual(e["refuse-high"]["result"], "unavailable")
        self.assertEqual(e["refuse-high"]["level"], "middle")
        self.assertEqual(e["attach"]["prior"], "10")
        self.assertEqual(e["attach"]["pair"], "00")
        self.assertEqual(e["pull"]["mode"], "locked")
        self.assertEqual(e["fresh"]["pair"], "11")
        self.assertEqual(e["reset"]["mode"], "service")

    def test_adc_bounds(self):
        import model as m

        for k in m.sim.m.BITS:
            for running in (False, True):
                cutoff = m.cutoff(k, running)
                self.assertGreater(
                    cutoff, (m.product.RUN if running else m.product.START)[k]
                )
                for code in range(4096):
                    self.assertEqual(
                        m.guarded(code)
                        >= (m.product.RUN if running else m.product.START)[k],
                        code >= cutoff,
                    )
        self.assertFalse(m.source(0, 0, 3102))
        for a, b in ((1150, 0), (0, 1150)):
            self.assertTrue(m.source(a, b, 3102))
            self.assertFalse(m.source(a, b, 2854))
        self.assertFalse(m.source(1150, 1150, 3102))

    def test_temperature_supervision(self):
        import model as m

        for fault, ohms in [
            ("U12.14", 18410),
            ("CE-ground", 18410),
            ("U12.13", 4700),
            ("feed-weld", 4700),
            ("none", 1e9),
        ]:
            cycle = m.supervised(fault, ohms)
            self.assertLess(cycle["active"]["cell_A"], 0)
            self.assertGreaterEqual(cycle["stop"]["cell_A"], 0)
            self.assertGreaterEqual(cycle["return"]["cell_A"], 0)
        self.assertGreater(m.thermal("none", 4700, 2.75)["active"]["cell_A"], -0.1)
        self.assertLess(m.thermal("none", 4700, 2.75)["active"]["cell_A"], -0.05)
        for t in [1, 4700, 18410, 1e9]:
            self.assertFalse(m.preflight(t))
        self.assertTrue(m.preflight(10000))


class Admission(unittest.TestCase):
    def test_room_span(self):
        import model as m

        for sensor in (8269, 10000, 12171):
            with self.subTest(sensor=sensor):
                self.assertTrue(m.preflight(sensor))
                q = m.admit(sensor)
                self.assertLess(q["cell_A"], -0.4)
        for fault in ("prime-stuck", "feed-weld", "none"):
            for sensor in (1, 4700, 18410, 1e9):
                self.assertIsNone(m.admit(sensor, fault))
        self.assertIsNone(m.admit(10000, "prime-stuck"))
        self.assertIsNone(m.admit(10000, "feed-weld"))
        self.assertIsNone(m.admit(10000, cc1=400))
        self.assertLess(m.admit(10000, cc1=0, cc2=1150)["cell_A"], -0.4)
        self.assertIsNone(m.admit(10000, rest=False))


class Screening(unittest.TestCase):
    def test_observed_outputs(self):
        import model as m

        self.assertTrue(hasattr(m, "observe"), "missing socket observation")
        for accepted in m.sim.m.BITS:
            for physical in m.sim.m.BITS:
                for load in m.sim.m.LOADS:
                    actual = m.socket("11", physical, load)
                    self.assertEqual(
                        m.observe(actual, accepted),
                        "match" if accepted == physical else "refuse",
                    )
            unexpected = m.socket("11", accepted, 1e8)
            self.assertEqual(m.observe(unexpected, accepted), "refuse")
        self.assertEqual(m.observe(m.socket("00", "low"), None), "off")
        self.assertEqual(m.observe(m.socket("11", "low"), None), "refuse")

    def test_no_credit_for_missing_pulse_or_hidden_trip(self):
        import model as m

        g = m.Guard()
        g.edge(True, False)
        g.edge(True, True)
        self.assertEqual(g.edge(True, False, miss_loss=True), "01")
        self.assertEqual(g.edge(True, True), "11")
        self.assertEqual(g.edge(True, True, kill=True), "10")
        self.assertEqual(g.edge(True, False, kill=True, miss_loss=True), "00")
        self.assertEqual(g.edge(True, True), "10")
        with self.assertRaises(ValueError):
            m.Guard().edge(True, True)
        # A second late sample does not see an intervening physical contact gap.
        self.assertEqual(m.observe(m.socket("11", "low"), "low"), "match")

    def test_replay_evidence(self):
        self.assertTrue(
            Path(__file__).with_name("evidence.py").exists(), "missing result tables"
        )
        import evidence as e

        s = e.screens()
        self.assertGreater(s["timer_full_s"], 3.0)
        self.assertLess(s["timer_half_s"], 3.0)
        self.assertGreater(s["bank_peak_A"], 8.0)
        self.assertLess(s["min_low_corner_V"], 2.0)
        self.assertLess(s["previous_hot_A"], -0.4)
        self.assertLess(s["trip_low_A"], s["trip_high_A"])
        self.assertLess(s["false_level_adc_cases"], 1)
        self.assertTrue(s["admit_C"] and 25 in s["admit_C"] and 45 not in s["admit_C"])


class Prime(unittest.TestCase):
    def test_prime_high_during_charge(self):
        import model as m

        self.assertTrue(hasattr(m, "run_ok"), "no prime pin monitor")
        masked = m.charge_point("none", 4700, True, True, 1, 1)
        self.assertLess(masked["cell_A"], -0.4)
        self.assertTrue(m.run_ok(masked["ts"], False))
        self.assertFalse(m.run_ok(masked["ts"], True))
        self.assertFalse(m.run_ok(masked["ts"], None))
        for k in ("stop", "return"):
            self.assertGreaterEqual(m.supervised("prime-stuck", 4700)[k]["cell_A"], 0.0)


class Bound(unittest.TestCase):
    def test_feed_hot_threshold_including_two_input_leakages(self):
        import model as m

        # 1% divider parts, 1% rail, 3mV sensitivity. Include both MCU inputs.
        q = m.thermal("U12.13", 4700)["active"]
        ratio = q["hot_b"] / 3.3
        low = 3.267 * (ratio * 0.99) / (ratio * 0.99 + (1 - ratio) * 1.01) - 0.003
        self.assertGreater(low, (39.5 + 2 + 2) * 1e-6 * 4847 * 1.01)


class ReferencePlane(unittest.TestCase):
    def test_compare_pad_voltage_against_pads_not_tip(self):
        import model as m

        for level in m.sim.m.BITS:
            for ohms in m.sim.m.LOADS:
                p = m.socket("11", level, ohms)
                with self.subTest(level=level, r=ohms):
                    self.assertEqual(
                        m.observe(
                            p,
                            level,
                            rail=3.267,
                            scale=1.01,
                            offset=24,
                            shunt_offset=-24,
                        ),
                        "match",
                    )


class Transition(unittest.TestCase):
    def test_draw_to_charge_to_new_draw_and_bad_selector(self):
        import model as m

        ux = m.experience()
        self.assertIn("charging", ux)
        self.assertEqual(ux["attach"]["charge_A"], "")
        self.assertLess(ux["charging"]["charge_A"], -0.40)
        for point in ux.values():
            if point["charge_A"] != "":
                self.assertEqual((point["pair"], point["mode"]), ("00", "locked"))
        self.assertEqual(ux["fresh"]["pair"], "11")
        self.assertEqual(ux["wrong"]["check"], "refuse")
        self.assertEqual(ux["trip"]["pair"], "00")
        self.assertEqual(ux["trip"]["mode"], "service")


class Review(unittest.TestCase):
    def test_ordered_withdrawal_without_feedback(self):
        import model as m

        self.assertTrue(hasattr(m.Guard, "withdraw"), "no ordered host withdrawal")
        rev = m.Guard()
        self.assertEqual([rev.edge(False, True), rev.edge(True, True)], ["10", "10"])
        g = m.Guard()
        self.assertEqual([g.edge(True, False), g.edge(True, True)], ["00", "11"])
        self.assertEqual(g.withdraw(gate=True, miss_loss=True), ("10", "00"))
        self.assertTrue(g.gate)
        self.assertEqual(g.edge(True, True, miss_loss=True), "10")
        self.assertEqual(g.edge(False, False, kill=True), "00")
        g.edge(False, False)
        g.edge(True, False)
        self.assertEqual(g.edge(True, True), "11")
        self.assertEqual(g.starts, 2)
        ux = m.experience()
        for name, prior in [("trip", "11"), ("release-low", "10"), ("attach", "10")]:
            row = ux[name]
            self.assertEqual(
                (row["prior"], row["after_kill"], row["pair"]), (prior, "10", "00")
            )

    def test_pressure_release_at_withdrawal_permits_a_fresh_draw(self):
        import model as m

        g = m.Guard()
        self.assertEqual(g.edge(True, False), "00")
        self.assertEqual(g.edge(True, True), "11")
        # No extra low-pressure sample between withdrawal and the next rise.
        self.assertEqual(g.withdraw(gate=False, miss_loss=True), ("10", "00"))
        self.assertFalse(g.gate)
        self.assertEqual(g.edge(True, False), "00")
        self.assertEqual(g.edge(True, True), "11")
        self.assertEqual(g.starts, 2)

    def test_cold_fault_after_normal_admission(self):
        import csv
        import io

        import evidence as e
        import model as m

        # The 15 kΩ challenge trips the external limit but is still inside the pack range.
        sensor = round(e.ntc(5))
        for fault in ("none", "U12.14", "CE-ground"):
            with self.subTest(cold_start=fault):
                self.assertIsNone(m.admit(sensor, fault))
                self.assertLess(m.admit(10000, fault)["cell_A"], -0.4)
        currents = {}
        for row in csv.DictReader(io.StringIO(e.reports()["charge.csv"])):
            key = (row["trial"], row["event"])
            self.assertNotIn(key, currents)
            currents[key] = float(row["cell_A"])
        for ohms in (15000, sensor):
            for fault in ("none", "U12.14", "CE-ground"):
                with self.subTest(sensor=ohms, fault=fault):
                    held = f"held/{fault}/{ohms}"
                    sampled = f"sampled/{fault}/{ohms}"
                    # A grounded enable starts charging before normal permission.
                    if fault == "CE-ground":
                        self.assertLess(currents[held, "overlap"], -0.4)
                    else:
                        self.assertGreaterEqual(currents[held, "overlap"], 0)
                    self.assertLess(currents[held, "active"], -0.4)
                    self.assertLess(currents[sampled, "active"], -0.4)
                    if fault == "none":
                        self.assertGreaterEqual(currents[held, "trip"], 0)
                        self.assertGreaterEqual(currents[sampled, "demand"], 0)
                    else:
                        self.assertLess(currents[held, "trip"], -0.4)
                        self.assertLess(currents[sampled, "demand"], -0.4)
                    # Even a healthy stop releases when the requests stay high.
                    self.assertLess(currents[held, "held"], -0.4)
                    self.assertGreaterEqual(currents[held, "withdraw"], 0)
                    self.assertGreaterEqual(currents[sampled, "stop"], 0)
                    self.assertGreaterEqual(currents[sampled, "return"], 0)

    def test_sampled_stop_before_pack_boundary(self):
        import evidence as e
        import model as m

        for fault in ("U12.14", "CE-ground"):
            with self.subTest(fault=fault):
                warm = m.supervised(fault, e.ntc(20))
                cool = m.supervised(fault, e.ntc(19))
                self.assertLess(warm["stop"]["cell_A"], -0.4)
                self.assertLess(cool["demand"]["cell_A"], -0.4)
                self.assertGreaterEqual(cool["stop"]["cell_A"], 0)
                self.assertGreaterEqual(cool["return"]["cell_A"], 0)

    def test_warm_start_margin(self):
        import evidence as e
        import model as m

        self.assertLess(m.admit(8269)["cell_A"], -0.4)
        margins = e.screens()
        self.assertIn("warm_stress_mV", margins)
        self.assertAlmostEqual(margins["warm_stress_mV"], -20.67, places=2)
        self.assertAlmostEqual(margins["warm_nominal_mV"], 16.32, places=2)
