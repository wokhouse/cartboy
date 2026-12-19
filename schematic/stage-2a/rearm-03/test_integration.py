"""Handoff must preserve normal operation and confirmed failure traces."""

import unittest


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from integration import evaluate

        cls.files = evaluate()

    def test_port(self):
        data = self.files["load.csv"]
        by = {(r["trial"], r["step"]): r for r in data}
        self.assertEqual(len(data), len(by))
        for key in ("cc1", "cc2", "bus"):
            for fault in ("clamp", "backup", "intact"):
                name = key + "-" + fault
                for event in ("veto", "held", "retry"):
                    self.assertLess(by[name, event]["tip"], 0.001)
                    self.assertGreater(by[name, event]["out"], 2)
                    self.assertEqual(by[name, event]["pair"], "10")
                self.assertEqual(by[name, "fresh"]["starts"], 2)
                self.assertGreater(by[key + "-bridge", "veto"]["tip"], 2)

    def test_stuck_spent_defeats_active_veto(self):
        by = {(r["trial"], r["step"]): r for r in self.files["load.csv"]}
        for port in ("cc1", "cc2", "bus"):
            name = port + "-spent-low"
            good = by[port + "-intact", "veto"]
            self.assertEqual((good["pair"], good["starts"]), ("10", 1))
            self.assertLess(good["tip"], 0.001)
            bad = by[name, "veto"]
            for pin in ("clear", "accept", "armed", "spent_n"):
                self.assertLess(bad[pin], 0.1)
            self.assertGreater(good["spent_n"], 3)
            for step in ("start", "stuck", "veto", "held"):
                row = by[name, step]
                self.assertEqual((row["pair"], row["starts"]), ("11", 1))
                self.assertGreater(row["out"], 2)
                self.assertGreater(row["tip"], 2)
                self.assertGreater(row["proof"], row["cold"])
            end = by[name, "expiry"]
            self.assertEqual((end["pair"], end["starts"], end["trip"]), ("10", 1, 1))
            self.assertLess(end["tip"], 0.001)
            self.assertLess(end["proof"], end["cold"])
        usb = self.files["outcomes.json"]["USB"]
        self.assertGreater(usb["min_spent_low_veto_V"], 2)

    def test_release_retriggers_with_stuck_spent(self):
        by = {(r["trial"], r["step"]): r for r in self.files["load.csv"]}
        for name, pair, count in (
            ("release-intact", "10", 1),
            ("release-spent-low", "11", 2),
        ):
            before = by[name, "start"]
            self.assertEqual((before["pair"], before["starts"]), ("11", 1))
            self.assertGreater(before["seen"], 3)
            for step in ("release", "held"):
                row = by[name, step]
                self.assertLess(row["accept"], 0.1)
                self.assertLess(row["seen"], 0.1)
                self.assertGreater(row["armed"], 3)
                self.assertEqual((row["pair"], row["starts"]), (pair, count))
                if count == 2:
                    self.assertGreater(row["tip"], 2)
                else:
                    self.assertLess(row["tip"], 0.001)
            end = by[name, "expiry"]
            self.assertEqual((end["pair"], end["starts"]), ("10", count))
            self.assertLess(end["tip"], 0.001)
        fault = self.files["outcomes.json"]["FAULT"]
        self.assertEqual(fault["spent_low_release_starts"], 2)

    def test_loss(self):
        data = {(r["trial"], r["step"]): r for r in self.files["load.csv"]}
        for name in ("blink", "wire", "receiver", "vin", "switch-open"):
            self.assertLess(data[name, "lost"]["tip"], 0.001)
            self.assertEqual(
                data[name, "lost"]["trip"], int(name not in ("blink", "wire"))
            )
            self.assertEqual(data[name, "back"]["tip"] > 2, name in ("blink", "wire"))
            self.assertEqual(data[name, "back"]["starts"], 1)

    def test_host(self):
        host = {r["event"]: r for r in self.files["host.csv"]}
        self.assertEqual(host["boot"]["mode"], "locked")
        self.assertEqual(host["preheat"]["result"], "unsupported")
        powers = [host[name]["tip_V"] for name in ("low", "middle", "high")]
        self.assertTrue(2 < powers[0] < powers[1] < powers[2])
        self.assertGreater(host["silent"]["tip_V"], 2)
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
