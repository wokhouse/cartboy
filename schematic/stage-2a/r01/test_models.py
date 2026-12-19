"""These assertions are screens on a disconnected fixture model, not acceptance limits."""

import unittest
from pathlib import Path

base = Path(__file__).resolve().parent


class Models(unittest.TestCase):
    def test_cold(self):
        self.assertTrue(
            (base / "screens.py").exists(), "no power transient simulation yet"
        )
        from screens import analog

        x = analog()
        self.assertGreater(x["logic_before_charge_V"], 3.15)
        self.assertLess(x["circular_control_V"], 0.1)
        self.assertLess(x["after_loss_V"], 0.3)
        self.assertLess(x["ce_stuck_off_A"], 1e-6)
        self.assertLess(x["break_stuck_off_A"], 1e-6)
        self.assertGreater(x["enabled_A"], 0.1)

    def test_inert_load(self):
        self.assertTrue(
            (base / "load.cir").exists(), "no inert-load transient deck yet"
        )
        from screens import output

        result = output()
        self.assertEqual(len(result["sweep"]), 36)
        self.assertTrue(any(r["result"] == "refuse" for r in result["sweep"]))
        self.assertTrue(any(r["result"] == "in-window" for r in result["sweep"]))
        for case in ["A_weld", "B_weld", "normal_stop", "short", "wrong_level"]:
            self.assertLess(result[case]["late_V"], 0.05)
        self.assertGreater(result["both_failed"]["late_V"], 2)
        self.assertGreater(result["short"]["peak_shunt_A"], 3)
        self.assertGreater(result["wrong_level"]["event_V"], 3)
        self.assertTrue(
            all(
                2.5 * 2 / (1 + 6.98 / 11.5) < v < 2.5 * 2 / (1 + 7.32 / 13.7)
                for v in result["high_control_3V9"].values()
            )
        )

    def test_corner(self):
        self.assertTrue(
            (base / "limits.py").exists(), "no actual-value tolerance replay yet"
        )
        from limits import screen

        q = screen()
        self.assertLess(q["ov_rise_V"][1], 5.5)
        self.assertLessEqual(q["bat_max_V"][1], 4.1)
        self.assertGreaterEqual(q["bat_min_V"][0], 3.3)
        for j in range(3):
            target = 0.6 * (4 + j * 30 / 45.3)
            self.assertGreaterEqual(q[f"socket_{j}_lo_V"][0], target * 0.95)
            self.assertLessEqual(q[f"socket_{j}_hi_V"][1], target * 1.05)
        self.assertGreater(q["cc1_lo_V"][0], 0.61)
        self.assertLess(q["cc1_lo_V"][1], 0.75)
        self.assertLess(q["preheat_trip_s"][1], q["common_trip_s"][0])
        self.assertGreater(q["cold_contact_V"][0], q["contact_lo_V"][1])
        self.assertLess(q["cold_contact_V"][1], q["contact_hi_V"][0])

    def test_permission(self):
        self.assertTrue(
            (base / "protocol.py").exists(), "no cold-boot journal model yet"
        )
        import protocol as p

        self.assertTrue(p.tests() > 0)


if __name__ == "__main__":
    unittest.main()
