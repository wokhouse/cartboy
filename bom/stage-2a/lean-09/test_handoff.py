import unittest
from csv import DictReader
from io import StringIO
from pathlib import Path


class Handoff(unittest.TestCase):
    def test_report_covers_all_references_and_controls(self):
        self.assertTrue(Path("compare.py").exists(), "missing cross-revision output")
        import compare

        out = compare.tables()

        def rows(k):
            return list(DictReader(StringIO(out[k + ".csv"])))

        self.assertEqual(len(rows("parts")), 61)
        self.assertEqual(len(rows("pins")), 28)
        self.assertEqual(len(rows("coverage")), 12)
        self.assertEqual(len(rows("sites")), 9)
        self.assertEqual(len(rows("delta")), 66)
        self.assertEqual(len(rows("gaps")), 4)
        self.assertEqual(len(rows("corners")), 8)
        self.assertEqual(len(rows("budget")), 20)
        self.assertEqual(len(rows("prices")), len({r["code"] for r in rows("parts")}))
        for version, expected in [
            ("08E", 65),
            ("select", 61),
            ("mcu", 60),
            ("linear", 59),
        ]:
            self.assertEqual(sum(r[version] != "-" for r in rows("delta")), expected)
        sel = {r["ref"] for r in rows("parts")}
        for r in rows("coverage") + rows("sites"):
            self.assertTrue(set(r["refs"].split()) <= sel)
        for name, body in out.items():
            self.assertTrue(body.endswith("\n"), name)

    def test_release_gap_and_interlock_control(self):
        import compare

        rows = compare.faults()
        self.assertEqual(len(rows), 24)
        for x in rows:
            self.assertEqual(x["active"], "11")
            if x["version"] in ("mcu", "select"):
                self.assertEqual(
                    [x["trip"], x["clear_held"], x["fresh"]], ["10", "10", "11"]
                )
            else:
                self.assertEqual(x["clear_held"], "11")
