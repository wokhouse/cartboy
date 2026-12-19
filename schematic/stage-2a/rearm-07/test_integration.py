"""Handoff must preserve normal operation and confirmed failure traces."""

import unittest


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from integration import evaluate

        cls.files = evaluate()

    def test_two_command_stops(self):
        data = self.files["load.csv"]
        by = {(r["trial"], r["step"]): r for r in data}
        self.assertEqual(len(data), len(by))
        for demand in ("cc1", "cc2", "bus", "release"):
            for fault, pair in [
                ("intact", "00"),
                ("clamp", "00"),
                ("backup", "00" if demand == "release" else "10"),
                ("bridge", "00"),
                ("spent-low", "00"),
                ("en-high", "10"),
                ("clear-high", "01"),
                ("window-high", "01"),
            ]:
                name = demand + "-" + fault
                with self.subTest(name=name):
                    self.assertEqual(by[name, "start"]["pair"], "11")
                    self.assertEqual(by[name, "before"]["pair"], "11")
                    self.assertGreater(by[name, "before"]["tip"], 2)
                    stop = by[name, "veto"]
                    self.assertEqual(stop["pair"], pair)
                    self.assertGreater(stop["want"], 3)
                    for step in ("veto", "held", "drop", "retry", "restore"):
                        self.assertLess(by[name, step]["tip"], 0.001)
                        self.assertEqual(by[name, step]["starts"], 1)
                    self.assertEqual(by[name, "fresh"]["starts"], 2)
                    self.assertGreater(by[name, "fresh"]["tip"], 2)

    def test_recovery_witnesses(self):
        data = {(r["trial"], r["step"]): r for r in self.files["load.csv"]}
        for trial, starts in (
            ("idle-unused", 0),
            ("idle-used", 1),
            ("frozen-3", 1),
            ("frozen-7", 1),
        ):
            for event in ("back", "retry"):
                row = data[trial, event]
                self.assertEqual(row["starts"], starts)
                self.assertGreater(row["want"], 3)
                self.assertLess(row["tip"], 0.001)
            self.assertGreater(data[trial, "fresh"]["tip"], 2)
        for event, n in (("start", 1), ("inverted", 1)):
            self.assertEqual(data["idle-used", event]["starts"], n)
            self.assertGreater(data["idle-used", event]["tip"], 2)
        for f, delayed in (("token-low", False), ("clear-low", False)):
            self.assertEqual(data[f + "-early", "lost"]["starts"], 0)
            self.assertLess(data[f + "-early", "lost"]["tip"], 0.001)
            back = data[f + "-early", "back"]
            self.assertEqual(back["starts"], int(delayed))
            if delayed:
                self.assertGreater(back["tip"], 2)
            else:
                self.assertLess(back["tip"], 0.001)
            self.assertEqual(data[f + "-late", "back"]["starts"], 1)
        self.assertLess(data["expires", "off"]["tip"], 0.001)
        self.assertLess(data["expires", "back"]["tip"], 0.001)
        self.assertEqual(data["expires", "back"]["starts"], 1)
        self.assertLess(data["expires-after-proof", "back"]["tip"], 0.001)

    def test_independent_current_and_bank(self):
        for row in self.files["load.csv"]:
            ohms = 0.6 if (row["trial"], row["step"]) == ("overload", "fault") else 1.4
            self.assertEqual(row["ohms"], ohms)
            self.assertAlmostEqual(row["tip"] / ohms, row["load_A"], places=6)
        failure = self.files["outcomes.json"]["FAULT"]
        self.assertGreater(failure["bank_before_switch_uJ"], 40)
        self.assertLess(failure["first_late_V"], 0.001)
        self.assertLess(failure["clear_recovery_V"], 0.001)

    def test_loss(self):
        data = {(r["trial"], r["step"]): r for r in self.files["load.csv"]}
        for name in ("blink", "wire", "en-low", "receiver", "vin", "switch-open"):
            self.assertLess(data[name, "lost"]["tip"], 0.001)
            self.assertEqual(
                data[name, "lost"]["trip"], int(name not in ("blink", "wire", "en-low"))
            )
            self.assertTrue(data[name, "lost"]["low_i"])
            self.assertLess(data[name, "back"]["tip"], 0.001)
            self.assertEqual(data[name, "back"]["starts"], 1)

    def test_reject_bad_gap_while_actually_running(self):
        from analog import Rig

        rig = Rig()
        for bad in (0, -1, float("inf"), float("nan"), 0.01):
            rig.start()
            with self.assertRaises(ValueError):
                rig.event(0, 1, fault="u8-active", gap_ms=bad)
        rig.start()
        with self.assertRaises(ValueError):
            rig.event(0, 1, gap_ms=3)

    def test_physical_observations(self):
        import math

        data = {(x["trial"], x["step"]): x for x in self.files["load.csv"]}
        for ms in (3, 7):
            name = "frozen-" + str(ms)
            self.assertAlmostEqual(
                data[name, "before"]["proof"] * math.exp(-ms / 5),
                data[name, "release"]["proof"],
                places=6,
            )
        for fault, expected in [
            ("intact", "00"),
            ("window-high", "01"),
            ("bridge", "00"),
            ("u8-active", "10"),
        ]:
            name = "pressure-" + fault
            self.assertGreater(data[name, "before"]["tip"], 2)
            self.assertEqual(data[name, "cut"]["pair"], expected)
            for step in ("cut", "held", "restore", "retry"):
                self.assertLess(data[name, step]["tip"], 0.001)
            self.assertGreater(data[name, "fresh"]["tip"], 2)
        for trial in ("open-on-first", "inside-aperture", "missed-contact"):
            self.assertLess(data[trial, "lost"]["tip"], 0.001)
            self.assertGreater(data[trial, "back"]["tip"], 2)
        self.assertGreater(data["overload", "fault"]["before_A"], 2.8)
        self.assertLess(data["overload", "back"]["tip"], 0.001)

    def test_host(self):
        host = {r["event"]: r for r in self.files["host.csv"]}
        self.assertEqual(len(host), len(self.files["host.csv"]))
        self.assertEqual(host["boot"]["mode"], "locked")
        self.assertEqual(host["preheat"]["result"], "unsupported")
        powers = [host[name]["tip_V"] for name in ("low", "middle", "high")]
        self.assertTrue(2 < powers[0] < powers[1] < powers[2])
        self.assertGreater(host["silent"]["tip_V"], 2)
        self.assertEqual(host["attach"]["prior_pair"], "00")
        self.assertLess(host["attach"]["tip_V"], 0.001)
        self.assertTrue(host["source"]["source_ok"])
        self.assertFalse(any(r["feed"] for r in host.values()))
        self.assertEqual(host["return"]["mode"], "locked")
        self.assertEqual(host["post-reset"]["mode"], "service")
        self.assertTrue(all(r["observed"] == "unknown" for r in host.values()))

    def test_five_real_holds(self):
        results = self.files["outcomes.json"]
        self.assertEqual(set(results), {"USB", "CHARGE", "FAULT", "TEMP", "LEVEL"})
        self.assertTrue(all(v["decision"] == "HOLD" for v in results.values()))
        self.assertLess(results["CHARGE"]["ce_failed_after_grant_A"], -0.4)
        self.assertGreater(results["LEVEL"]["wrong_W"], results["LEVEL"]["requested_W"])
        self.assertGreater(results["FAULT"]["false_pressure_V"], 2)
        self.assertGreater(results["TEMP"]["cold_preflight_mV"], 0)
        self.assertLess(results["TEMP"]["hot_both_mV"], 0)
        self.assertGreater(results["CHARGE"]["weld_hot_A"], 0)
        self.assertGreater(results["CHARGE"]["fresh_clock_after_trip_A"], 0)
        for case in ("hot_sink_open_A", "request_cycle_A", "feed_high_reenable_A"):
            self.assertLess(results["CHARGE"][case], -0.4)
        self.assertGreater(results["TEMP"]["one_clamp_open_A"], 0)
        self.assertGreater(results["CHARGE"]["weld_withdraw_A"], 0)
