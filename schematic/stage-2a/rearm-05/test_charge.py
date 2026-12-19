"""Grade the signed cell current independently from both control pins."""

import unittest

from analog import Rig


class Charge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from charge import trials

        points = trials(Rig())
        cls.rows = {(r["voc"], r["trial"], r["event"]): r for r in points}
        assert len(cls.rows) == len(points)

    def test_boot(self):
        for voc in (2.75, 3.6):
            p = self.rows[voc, "healthy", "preflight"]
            self.assertGreater(p["v33"], 3)
            self.assertLess(p["vinchg"], 0.01)
            self.assertGreater(p["cell_A"], 0)
            self.assertAlmostEqual(p["ts"], 0.3, places=4)
            self.assertGreater(p["eligible"], 2.7)
            self.assertLess(p["feed"], 0.01)
            self.assertAlmostEqual(
                self.rows[voc, "healthy", "admitted"]["ts"], 0.38, places=4
            )

    def test_independent_denial(self):
        for voc in (2.75, 3.6):
            for fault in ("healthy", "ce", "weld"):

                def at(tag, voc=voc, fault=fault):
                    return self.rows[voc, fault, tag]

                self.assertLess(at("active")["cell_A"], -0.08 if voc < 3 else -0.4)
                self.assertGreater(at("stop")["cell_A"], 0)
                self.assertEqual(at("stop")["vinchg"] > 4.6, fault == "weld")
            self.assertLess(self.rows[voc, "ce", "stop"]["ce_n"], 0.05)
            self.assertLess(self.rows[voc, "ce", "admitted"]["cell_A"], -0.08)
            self.assertGreater(self.rows[voc, "healthy", "admitted"]["cell_A"], 0)

    def test_thermal_history(self):
        for voc in (2.75, 3.6):
            for trial in ("cold", "hot", "ntc-short", "ntc-open"):
                denied = self.rows[voc, trial, "refused"]
                self.assertLess(denied["feed"], 0.01)
                self.assertGreater(denied["cell_A"], 0)
            for trial in ("warm-trip", "cold-trip"):

                def get(tag, voc=voc, trial=trial):
                    return self.rows[voc, trial, tag]

                self.assertLess(get("active")["cell_A"], -0.08)
                self.assertGreater(get("tripped")["cell_A"], 0)
                self.assertGreater(get("held")["eligible"], 2.7)
                self.assertLess(get("held")["feed"], 0.01)
                self.assertLess(get("reclock")["cell_A"], -0.08)

    def test_status_loss(self):
        trip = self.rows[3.6, "status", "lost"]
        self.assertGreater(trip["v33"], 3)
        self.assertLess(trip["eligible"], 0.1)
        restore = self.rows[3.6, "status", "restored"]
        self.assertLess(restore["feed"], 0.1)
        self.assertGreater(restore["eligible"], 2.7)
        self.assertEqual(restore["clock_edge"], 0)

    def test_both_commands_off_during_charge_trials(self):
        self.assertEqual(len(self.rows), 82)
        for x in self.rows.values():
            for k in ("want", "en", "window", "time_ok"):
                self.assertLess(x[k], 0.1)
