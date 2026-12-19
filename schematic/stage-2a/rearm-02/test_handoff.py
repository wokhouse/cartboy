"""Reject drift between review points, tested faults and the numbered export."""

import json
import unittest

from check import HERE, NATIVE, rows
from edges import export


class Handoff(unittest.TestCase):
    def test_review_points(self):
        pins = export(HERE)
        source = rows(HERE / "fixture.csv")
        cases = {r["id"]: r for r in source}
        holds = json.loads((HERE / "outcomes.json").read_text())
        self.assertEqual(len(source), len(cases))
        self.assertEqual(
            set(cases), set(holds) | {"START", "LINK", "AIR", "LOCAL", "RETRY", "TIMER"}
        )
        for name, r in cases.items():
            self.assertTrue(all(r.values()), name)
            self.assertEqual(r["decision"], "HOLD")
            self.assertTrue((HERE / r["evidence"]).is_file())
            for pin in r["model_pins"].split():
                ref, n = pin.split(".")
                net = pins[f"{NATIVE.get(ref, ref)}.{n}"]
                if pin == "U4.1":
                    self.assertTrue(net.startswith("unconnected-"))  # inspection only
                else:
                    self.assertTrue(net.startswith("/"), (name, pin, net))
        for k, expected in {
            "RETRY": {"U10.13", "U8.8", "U11.10", "U8.1", "U8.13"},
            "LOCAL": {"U1.1", "U1.6", "R22.1", "U3.17", "U7.3"},
            "TIMER": {"U9.3", "U9.5", "U11.13"},
            "USB": {"Q2.3", "U8.5", "U8.13", "U7.3"},
            "CHARGE": {"U5.4", "U5.10", "U5.6", "U6.5", "J2.1"},
        }.items():
            self.assertTrue(expected.issubset(cases[k]["model_pins"].split()), k)

    def test_fault_table_has_active_and_recovery_controls(self):
        traces = rows(HERE / "faults.csv")
        for failure, starts in [("feedback", 1), ("drain", 2)]:
            for rev in ("01", "02"):
                part = {
                    r["event"]: r
                    for r in traces
                    if r["revision"] == rev and r["fault"] == failure
                }
                self.assertEqual(len(part), 10)
                retry = part["retry"]
                self.assertEqual(int(retry["starts"]), starts if rev == "01" else 1)
                self.assertEqual(retry["command"], "11" if rev == "01" else "10")
                for n in ("draw", "fresh"):
                    self.assertGreater(float(part[n]["tip_V"]), 2)
                self.assertEqual(int(part["fresh"]["starts"]), int(retry["starts"]) + 1)
