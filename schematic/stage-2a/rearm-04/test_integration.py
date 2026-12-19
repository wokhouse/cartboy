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
                ("backup", "00"),
                ("bridge", "00"),
                ("spent-low", "10"),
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
        for trial, starts in [
            ("idle-unused", 1),
            ("idle-used", 2),
            ("frozen-3", 2),
            ("frozen-7", 1),
        ]:
            row = data[trial, "back"]
            self.assertEqual(row["starts"], starts)
            self.assertGreater(row["want"], 3)
            self.assertEqual(row["tip"] > 2, trial != "frozen-7")
        for trial in ("idle-unused", "idle-used"):
            for step in ("inverted", "pressure"):
                row = data[trial, step]
                self.assertLess(row["ask"], 0.1)
                self.assertGreater(row["want"], 3)
            self.assertGreater(data[trial, "back"]["ask"], 3)

    def test_loss(self):
        data = {(r["trial"], r["step"]): r for r in self.files["load.csv"]}
        for name in ("blink", "wire", "receiver", "vin", "switch-open"):
            self.assertLess(data[name, "lost"]["tip"], 0.001)
            self.assertEqual(
                data[name, "lost"]["trip"], int(name not in ("blink", "wire"))
            )
            self.assertEqual(data[name, "back"]["tip"] > 2, name in ("blink", "wire"))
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

    def test_passive_release_crosscheck(self):
        from timing import transient

        rows = {(r["trial"], r["step"]): r for r in self.files["load.csv"]}
        samples = transient(1)
        for ms in (3, 7):
            name = f"frozen-{ms}"
            self.assertAlmostEqual(rows[name, "before"]["proof"], 1.0515199, places=6)
            self.assertAlmostEqual(
                rows[name, "release"]["proof"],
                samples[f"proof_low_{ms}ms"],
                delta=0.001,
            )
        self.assertAlmostEqual(
            rows["frozen-3", "release"]["memory"],
            samples["memory_drop_3ms"],
            delta=0.001,
        )

    def test_host(self):
        host = {r["event"]: r for r in self.files["host.csv"]}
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
        self.assertLess(results["TEMP"]["cold_preflight_mV"], 0)
