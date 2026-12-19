"""Compare host requests with the minimum-04 sampled circuit, never hardware."""

import unittest


class Interface(unittest.TestCase):
    def test_thresholds_cover_all_codes(self):
        import fixture as f

        self.assertEqual(f.compare_thresholds(), 24576)

    def test_charge_transition_and_refusal(self):
        import fixture as f

        trial = f.simulate()
        self.assertEqual(trial["startup"]["mode"], "locked")
        self.assertEqual(trial["denied"]["result"], "unsupported")
        self.assertGreater(trial["active"]["tip_V"], 2)
        self.assertFalse(trial["attach"]["charge"])
        self.assertTrue(trial["charge"]["charge"])
        self.assertLess(trial["charge"]["cell_A"], 0)
        self.assertGreater(trial["charge"]["raw_pack_V"], 3)
        self.assertEqual(trial["held"]["mode"], "locked")
        self.assertEqual(trial["post-reset"]["mode"], "service")
        self.assertFalse(trial["post-reset"]["charge"])
        for name, r in trial.items():
            self.assertFalse(r["en"] and r["charge"], name)
            self.assertEqual(r["observed"], "unknown")
            if name != "active":
                self.assertLess(r["tip_V"], 0.001, name)
