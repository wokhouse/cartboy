import unittest
from pathlib import Path

P = Path(__file__).resolve().parent


class Parts(unittest.TestCase):
    def test_all_physical_positions(self):
        self.assertTrue((P / "review5.py").exists(), "missing reproducible comparison")
        import review5 as r

        inv, cat = r.inputs()
        self.assertTrue((P / "inventory.csv").is_file())
        self.assertEqual(len({v["id"] for v in inv}), len(inv))
        self.assertTrue(all(v["quantity"] == "1" for v in inv))
        self.assertTrue(all(v["id"] != "Ug" for v in inv))
        self.assertTrue(
            {"U1", "U4", "U6", "U11", "U17B", "UfA", "UfB", "Utoken", "Lguard", "Dfree"}
            <= {v["id"] for v in inv}
        )
        self.assertGreater(len(inv), 65)
        for bad in (
            inv + [inv[0]],
            inv[:-1],
            [dict(inv[0], quantity="?")] + inv[1:],
            [dict(x, code="C1525") if x["id"] == "Lguard" else x for x in inv],
            [dict(x, mpn="?") if x["id"] == "U11" else x for x in inv],
        ):
            with self.assertRaises(AssertionError):
                r.validate(bad, cat)
        self.assertEqual(
            r.tally("r03", r.read(P.parent / "r03/inventory.csv"), cat)["parts_USD"],
            r.D("46.7965"),
        )
        self.assertEqual(
            r.tally("r04", r.read(P.parent / "r04/inventory.csv"), cat)["parts_USD"],
            r.D("45.0628"),
        )
        self.assertFalse(r.tally("r05", inv, cat)["short"])

    def test_report_sources(self):
        self.assertTrue((P / "review5.py").exists(), "missing report generator")
        import review5 as r

        reports = r.run()
        for doc in (
            "results.json",
            "prices.csv",
            "changes.csv",
            "failures.csv",
            "operations.csv",
            "levels.csv",
            "bank.csv",
            "totals.csv",
        ):
            self.assertIn(doc, reports)
        self.assertTrue(
            all((P / doc).read_bytes() == v.encode() for doc, v in reports.items())
        )


class Trade(unittest.TestCase):
    def test_count_support_before_taking_converter_credit(self):
        import review5 as r

        self.assertTrue(hasattr(r, "trade"), "missing pooled support comparison")
        inv, cat = r.inputs()
        rows = r.trade(inv, cat)
        self.assertEqual([x["placements"] for x in rows], [12, 7, 190])
        self.assertGreater(rows[1]["parts_USD"], rows[0]["parts_USD"])
        self.assertTrue(all(not x["short"] for x in rows))
