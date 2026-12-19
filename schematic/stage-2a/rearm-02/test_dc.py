"""Keep the downstream command, upstream energy and inert endpoint separate."""

import unittest


class Electrical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from dc import run

        cls.rows, cls.nominal = run()

    def test_active_cancel_retry_release(self):
        for rev in ("03c", "rearm"):
            row = self.rows[rev]
            for event in ("first", "fresh"):
                self.assertGreater(row[event]["tip_V"], 2)
            self.assertLess(row["drop"]["tip_V"], 0.001)
            self.assertEqual(row["retry"]["time_available"], 1)
            self.assertEqual(row["late-retry"]["time_available"], 0)
            self.assertGreater(row["retry"]["out_V"], 2)
            self.assertLess(row["expired"]["tip_V"], 0.001)
            self.assertLess(row["late-retry"]["tip_V"], 0.001)
        self.assertGreater(self.rows["03c"]["retry"]["tip_V"], 2)
        for event in ("drop", "retry", "again"):
            r = self.rows["rearm"][event]
            self.assertLess(r["tip_V"], 0.001)
            self.assertLess(r["window_V"], 0.001)
            self.assertLess(r["run_ok_V"], 0.001)
            self.assertLess(r["armed_V"], 0.05)
            self.assertLess(r["accept_V"], 0.05)
            self.assertEqual(r["grants"], 1)
        self.assertGreater(self.rows["rearm"]["retry"]["en_V"], 3)

    def test_veto_on_each_input_while_frozen(self):
        r = self.rows["rearm"]
        for key in ("cc1", "cc2", "usb"):
            self.assertLess(r[key]["clear_V"], 0.05)
            for event in (key, key + "-held", key + "-retry"):
                self.assertGreater(r[event]["out_V"], 2)
                self.assertLess(r[event]["tip_V"], 0.001)
            self.assertGreater(r[key + "-new"]["tip_V"], 2)

    def test_negative_controls_not_fixed_by_latch(self):
        r = self.rows["rearm"]
        self.assertGreater(r["bypass"]["tip_V"], 2)
        self.assertLess(r["ce-short"]["cell_A"], -0.4)
        self.assertGreater(r["ce-ok"]["cell_A"], 0)

    def test_normal_profile(self):
        rows = self.nominal
        self.assertEqual(len(rows), 145)
        live = {r["level"] for r in rows if r["tip_V"] > 2}
        self.assertEqual(live, {"low", "middle", "high"})
        self.assertTrue(any(r["cell_A"] < -0.4 for r in rows))
        self.assertTrue(all(r["tip_V"] < 0.001 for r in rows if r["cell_A"] < 0))
        self.assertLess(max(abs(r["difference_V"]) for r in rows), 1e-5)
