"""Acceptance tests for the new electrical inventory, export and failure cases."""

import csv
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, strict=True))


class Changes(unittest.TestCase):
    def test_inventory(self):
        dest = HERE / "parts.csv"
        self.assertTrue(dest.exists(), "missing revised inventory")
        parts = load(dest)
        ref = {r["ref"]: r for r in parts}
        self.assertEqual(len(parts), len(ref))
        select = {r["ref"]: r for r in load(HERE.parent / "lean-09/parts.csv")}
        self.assertEqual(select.keys() - ref.keys(), {"C8", "C3", "R9", "R10"})
        self.assertEqual(ref.keys() - select.keys(), {"RN11"})
        self.assertEqual(
            {k for k in ref.keys() & select.keys() if ref[k] != select[k]}, {"C2", "U7"}
        )
        self.assertEqual(
            {k for k in ref["U7"] if ref["U7"][k] != select["U7"][k]}, {"purpose"}
        )
        self.assertEqual(ref["C2"]["mpn"], "CL32B226KAJNNNE")
        self.assertEqual(ref["C2"]["pins_by_number"], "out 0")
        self.assertEqual(ref["RN11"]["mpn"], "YC164-FR-075K1L")
        self.assertEqual(ref["RN11"]["pins_by_number"], "cc1 0 0 cc2 0 0 0 0")
        self.assertEqual(ref["U3"]["pins_by_number"].split()[7], "reset")
        self.assertEqual(ref["RN2"]["pins_by_number"].split()[1::5], ["reset", "v33"])
        self.assertTrue(all(r["qty"] == "1" for r in parts))

    def test_stop_paths_and_model(self):
        self.assertTrue((HERE / "checks.py").exists(), "missing electrical checks")
        import checks as t

        rows = load(HERE / "parts.csv")
        t.validate(rows)
        by_ref = {r["ref"]: r for r in rows}
        for ref, pin, net in [
            ("RN11", 4, "cc1"),
            ("RN2", 7, "0"),
            ("U3", 8, "pg"),
            ("U11", 1, "0"),
            ("U7", 3, "want"),
            ("U14", 3, "usb"),
            ("U10", 13, "ce_gate"),
            ("RN1", 5, "0"),
            ("RN10", 6, "0"),
            ("C2", 1, "lead"),
        ]:
            bad = by_ref[ref].copy()
            pins = bad["pins_by_number"].split()
            self.assertNotEqual(pins[pin - 1], net)
            pins[pin - 1] = net
            bad["pins_by_number"] = " ".join(pins)
            with self.subTest(ref=ref, pin=pin), self.assertRaises(ValueError):
                t.validate([*({**by_ref, ref: bad}).values()])
        for change in [
            rows + rows[:1],
            [r for r in rows if r["ref"] != "C22"],
            [dict(r, qty="0") if r["ref"] == "U3" else r for r in rows],
        ]:
            with self.assertRaises(ValueError):
                t.validate(change)
        report = t.behavior(rows)
        self.assertEqual(report["reset_after_draw"], "00")
        self.assertEqual(report["held_after_boot"], "00")
        self.assertEqual(report["fresh_after_unlock"], "11")
        self.assertEqual(report["faults_held_off"], 6)
        self.assertEqual(report["restart_after_gap"], ["10"] * 3)
        self.assertEqual(report["counterexample"], ["11"] * 3)
        self.assertEqual(report["false_matches"], 0)
        self.assertGreater(report["cold_fault_charge_mA"], 400)
        self.assertLessEqual(report["after_sample_charge_mA"], 0)

    def test_passive_screens(self):
        self.assertTrue((HERE / "checks.py").exists(), "missing passive screens")
        import checks as t

        result = t.passives(load(HERE / "parts.csv"))
        self.assertGreater(result["effective_scenario_uF"], 10)
        self.assertLess(result["adverse_uF"], 10)
        self.assertGreater(result["max_stored_uJ"], result["previous_max_stored_uJ"])
        self.assertEqual(result["default_false_grants"], 0)
        self.assertGreater(result["open_parallel_default_grants"], 0)
        self.assertEqual(result["cc_valid_orientations"], 2)
        self.assertTrue(result["reset_probe_retained"])

    def test_unpowered_and_worst_corner(self):
        import checks as t

        result = t.passives(load(HERE / "parts.csv"))
        self.assertGreater(
            result["unpowered_ideal_cc_V"], result["unpowered_abs_max_V"]
        )
        self.assertTrue(0 < result["high_grants"] < result["high_range"][-1])
        self.assertGreater(result["matrix_upper_stored_uJ"], result["max_stored_uJ"])
        self.assertGreater(result["illustrative_retention_uF"], 14.3)
        self.assertLess(result["illustrative_retention_uF"], 22)

    def test_purchase_mismatch(self):
        import json

        import ledger

        for code in ("C711414", "C309062"):
            data = json.loads((HERE / "catalog" / f"{code}.json").read_text())
            data["rows"][0]["tiers"][0][2] = 0
            with self.assertRaises(ValueError):
                ledger.audit(code, data)

    def test_drawing_and_pricing(self):
        self.assertTrue((HERE / "budget.csv").exists(), "incomplete cost ledger")
        full = {
            q["revision"]: q for q in load(HERE / "budget.csv") if q["basis"] == "pool"
        }
        self.assertEqual(
            [int(full[k]["placements"]) for k in ("08E", "09", "reset", "array", "10")],
            [65, 61, 60, 59, 58],
        )
        self.assertEqual(len(load(HERE / "delta.csv")), 66)
        self.assertTrue(
            (HERE.parents[2] / "schematic/stage-2a/lean-10/Minimum.kicad_sch").exists()
        )
        self.assertEqual(len(load(HERE / "coverage.csv")), 12)
        self.assertEqual(len(load(HERE / "sites.csv")), 9)


if __name__ == "__main__":
    unittest.main()
