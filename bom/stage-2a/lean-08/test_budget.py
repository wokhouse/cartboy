"""Cost and scope must fail closed, even for a cheaper proposal."""

import copy
import unittest
from pathlib import Path


class Budget(unittest.TestCase):
    def test_numbered_population(self):
        self.assertTrue(
            Path(__file__).with_name("parts.csv").is_file(),
            "missing candidate inventory",
        )
        import budget as b

        parts = b.read(b.HERE / "parts.csv")
        audit = b.reconcile(parts)
        self.assertEqual((len(parts), len(audit)), (65, 114))
        self.assertEqual(b.counts(parts), (15, 19, 65))
        self.assertEqual(sum(r["lean"] == "-" and r["r07"] != "-" for r in audit), 48)
        self.assertEqual(sum(r["lean"] != "-" and r["r07"] == "-" for r in audit), 4)
        self.assertEqual(b.band(50, 50, 65), "target")
        self.assertEqual(b.band(51, 50, 65), "explain")
        self.assertEqual(b.band(65, 50, 65), "explain")
        self.assertEqual(b.band(66, 50, 65), "review")

    def test_no_budget_tricks(self):
        import budget as b

        parts = b.read(b.HERE / "parts.csv")
        for ref, field, replacement in [
            ("U3", "qty", "0"),
            ("U7", "ref", "U1"),
            ("RN6", "pins_by_number", "0 " * 8),
            ("U10", "status", "defer"),
            ("U8", "code", "C1525"),
            ("C25", "ref", "C999"),
        ]:
            trial = copy.deepcopy(parts)
            next(x for x in trial if x["ref"] == ref)[field] = replacement
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                b.reconcile(trial)
        for ref in [
            "C25",
            "U7",
            "U8",
            "U10",
            "RN3",
            "RN10",
            "R32",
            "Q2",
            "U14",
            "D1",
            "SW1",
        ]:
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                b.reconcile([x for x in parts if x["ref"] != ref])

    def test_five_board_bills(self):
        import budget as b

        self.assertTrue(hasattr(b, "report"), "pricing and gates missing")
        for path, cost in ((b.ROUTED, "11.55628"), (b.OLD, "14.01994")):
            self.assertEqual(b.report(b.read(path / "parts.csv"))[0]["each"], b.D(cost))
        parts = b.read(b.HERE / "parts.csv")
        data, quotes = b.report(parts)
        self.assertEqual(len(quotes), 35)
        self.assertIn("C22795", {x["code"] for x in quotes})
        self.assertEqual(sum(q["demand"] for q in quotes), 325)
        self.assertEqual(data["placements"], 65)
        self.assertEqual(data["placement_band"], "explain")
        self.assertNotEqual(data["np_band"], "target")
        self.assertEqual(len([q for q in quotes if q["code"] == "C173315"]), 1)
        for field, value in [("code", "unpriced"), ("qty", "?"), ("mpn", "wrong")]:
            with self.assertRaises(ValueError):
                b.report([{**parts[0], field: value}] + parts[1:])
        changed = parts + [dict(parts[1], ref="L99")]
        self.assertEqual(b.report(changed)[0]["placement_band"], "review")

    def test_full_scope_and_connections(self):
        import budget as b

        ids = b.index(b.read(b.HERE / "parts.csv"))
        for name, role, field in [
            ("risks", "role", "refs"),
            ("sites", "site", "related"),
        ]:
            here = b.read(b.HERE / (name + ".csv"))
            prior = b.read(b.OLD / ("coverage.csv" if name == "risks" else "sites.csv"))
            self.assertEqual([x[role] for x in here], [x[role] for x in prior])
            for row in here:
                self.assertTrue(row[field] and set(row[field].split()) <= ids.keys())
        self.assertTrue(
            (b.HERE / "verify.sh").is_file(), "need an input-checked replay entry point"
        )
