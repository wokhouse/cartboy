"""Always refusing is not a positive control. Do not feed the validation host."""

import unittest

from analog import Rig
from charge import Charge
from guard import Session, Store, runs


class Attempt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = Rig()
        cases = runs(cls.r)
        cls.points = {(p["voc"], p["trial"], p["event"]): p for p in cases}
        if len(cls.points) != len(cases):
            raise ValueError("duplicate observations")

    def test_no_retry(self):
        for v in (2.75, 3.6):
            for name in ("cold", "hot", "caller-reset", "open", "unreadable", "torn"):
                for step in (
                    "retry",
                    "reboot",
                    "held",
                    "released",
                    "unqualified",
                    "service",
                    "locked",
                ):
                    row = self.points[v, name, step]
                    self.assertEqual(row["edge"], 0)
                    self.assertLess(row["feed_V"], 0.1)
                    self.assertGreater(row["cell_A"], 0)
                    if step not in ("service", "locked"):
                        self.assertNotEqual(row["marker"], "clean")
                self.assertEqual(self.points[v, name, "locked"]["mode"], "locked")
                self.assertEqual(self.points[v, name, "new-attempt"]["edge"], 1)
                self.assertGreater(self.points[v, name, "new-attempt"]["cell_A"], 0)
                self.assertLess(self.points[v, name, "new-run"]["cell_A"], -0.08)
                if name in ("cold", "hot", "caller-reset"):
                    self.assertLess(self.points[v, name, "admit"]["cell_A"], -0.08)
                    self.assertEqual(self.points[v, name, "admit"]["marker"], "dirty")
                if name in ("unreadable", "torn"):
                    self.assertEqual(self.points[v, name, "admit"]["edge"], 0)
                if name == "open":
                    self.assertEqual(self.points[v, name, "admit"]["edge"], 1)
                    self.assertLess(self.points[v, name, "admit"]["feed_V"], 0.1)

    def test_healthy_end(self):
        for v in (2.75, 3.6):
            p = self.points
            self.assertGreater(p[v, "normal", "admit"]["cell_A"], 0)
            self.assertLess(p[v, "normal", "run"]["cell_A"], -0.08)
            self.assertEqual(p[v, "normal", "stop"]["marker"], "clean")
            self.assertEqual(p[v, "normal", "reboot"]["mode"], "locked")
            self.assertEqual(p[v, "normal", "new-attempt"]["edge"], 1)

    def test_held_contact_is_not_service(self):
        s = Store("dirty")
        c = Session(s, Charge(self.r, 3.6, "contact", "ce"))
        c.service("held", pressed=True, qualified=True)
        c.service("again", pressed=True, qualified=True)
        self.assertEqual(s.marker, "dirty")
        c.service("release", pressed=False, qualified=True)
        c.service("bad", pressed=True, qualified=False)
        c.service("stale", pressed=True, qualified=True)
        self.assertEqual(s.marker, "dirty")

    def test_no_false_clean_on_unwitnessed_stop(self):
        s = Store("clean")
        c = Session(s, Charge(self.r, 3.6, "failure", "ce"))
        c.admit("ok")
        c.run("go")
        c.close("end", confirmed=False)
        self.assertEqual(s.marker, "dirty")
        c.admit("retry")
        self.assertEqual(c.rows[-1]["edge"], 0)
