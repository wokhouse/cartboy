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
            self.assertAlmostEqual(
                p["ts"],
                3.3 * 10000 / (10000 + 2551 + 1 / (1 / 1e5 + 1 / 470000)),
                places=5,
            )
            self.assertGreater(p["eligible"], 2.7)
            self.assertLess(p["feed"], 0.01)
            self.assertAlmostEqual(
                self.rows[voc, "healthy", "admitted"]["ts"], 0.344425, places=5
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
        self.assertEqual(len(self.rows), 104)
        for x in self.rows.values():
            for k in ("want", "en", "window", "time_ok"):
                self.assertLess(x[k], 0.1)

    def test_bias_handoff_without_help_from_the_caller(self):
        for v in (2.75, 3.6):
            for label in ("healthy", "ce"):
                row = self.rows[v, label, "admitted"]
                # Deliberately keep PB9 high through the supply change.
                self.assertEqual(row["prime_after"], 1)
                self.assertGreater(row["prime"], 3)
                self.assertGreater(row["feed_s"], row["third"])
                self.assertLess(row["bias"], 0.06)
                self.assertAlmostEqual(row["ts"], 0.3444, delta=0.001)
                self.assertAlmostEqual(
                    self.rows[v, label, "active"]["ts"], 0.3389, delta=0.0001
                )

    def test_welded_feed_is_not_a_temperature_stop(self):
        for v in (2.75, 3.6):
            row = self.rows[v, "weld-hot", "hot"]
            self.assertLess(row["ts"], row["hot"])
            self.assertLess(row["eligible"], 0.1)
            self.assertLess(row["feed"], 0.1)
            self.assertGreater(row["vinchg"], 4.6)
            self.assertLess(row["cell_A"], -0.08)
            self.assertGreater(self.rows[v, "weld-hot", "withdraw"]["cell_A"], 0)

    def test_prime_failure_and_rejection(self):
        for v in (2.75, 3.6):
            x = self.rows[v, "clamp-open", "denied"]
            self.assertTrue(x["pre_ok"] and x["clock_edge"])
            self.assertGreater(x["first_ts"], x["cold"])
            self.assertFalse(x["feed"] > 0.1)
            self.assertGreater(x["cell_A"], 0)
            hot = self.rows[v, "hold-prime", "hot"]
            self.assertLess(hot["first_ts"], hot["hot"])
            self.assertLess(hot["feed"], 0.1)
            self.assertGreater(hot["cell_A"], 0)
