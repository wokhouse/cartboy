"""Exercise the numbered gate model. These are settled-level checks, not timing proof."""

import unittest


class GateTests(unittest.TestCase):
    def test_run(self):
        from logic import run

        log = run()
        self.assertEqual(log["draw"], "111")
        self.assertEqual(log["preheat"], "111")
        self.assertEqual(log["held_on_recovery"], "000")
        self.assertEqual(log["expiry"], "000")
        self.assertEqual(log["charge"], "11")
        self.assertEqual(log["charge_after_loss"], "00")
        self.assertEqual(log["service_held"], 0)
        self.assertEqual(log["fresh_service"], 1)

    def test_single_package(self):
        from logic import run

        log = run()
        for key in ["idle_dual_command", "stop_dual_command", "charge_dual_command"]:
            self.assertEqual(log[key], [])
        self.assertGreater(log["idle_vectors"], 0)
        self.assertIn("100", log["stop_all_high_counts"])
        self.assertIn("01", log["charge_all_high_counts"])


if __name__ == "__main__":
    unittest.main()
