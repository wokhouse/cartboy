"""Offline checks. Use the same two historical baskets as the report."""

import csv
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from decimal import Decimal as D
from pathlib import Path

import check as gate

HERE = Path(__file__).resolve().parent


class Evidence(unittest.TestCase):
    def setUp(self):
        self.parts = gate.table((gate.NEW / "parts.csv").read_bytes())
        self.raw = gate.records((gate.NEW / "evidence/catalog.jsonl").read_bytes())
        self.src = gate.table((gate.NEW / "evidence/catalog-origin.csv").read_bytes())

    def rejected(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            gate.basket(self.parts, self.raw, self.src)

    def test_one_package(self):
        self.parts[1]["qty"] = "0"
        self.rejected("qty")

    def test_duplicate_reference(self):
        self.parts[1]["ref"] = self.parts[0]["ref"]
        self.rejected("duplicate ref")

    def test_same_code_wrong_variant(self):
        self.parts[-1]["mpn"] += ".A"
        self.rejected("identity")

    def test_unsupported_package(self):
        self.raw[0]["detail"]["componentSpecificationEn"] = "DCT"
        self.rejected("componentSpecificationEn")

    def test_no_ambiguous_search(self):
        self.raw[0]["rows"] *= 2
        self.rejected("search")

    def test_unused_price_band_must_match(self):
        self.raw[0]["rows"][0]["tiers"][-1][-1] += D("0.01")
        self.rejected("tiers")

    def test_catalog_gap_elsewhere(self):
        for row in (self.raw[0]["detail"], self.raw[0]["rows"][0]):
            row["tiers"][-2][1] -= 1
        self.rejected("tier")

    def test_final_r18(self):
        gate.check_pullup(self.parts)
        parts = gate.unique(self.parts, "ref")
        for field in ("code", "rating", "package", "maker", "mpn", "pins_by_number"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "R18"):
                bad = deepcopy(parts)
                bad["R18"][field] += "?"
                gate.check_pullup(list(bad.values()))

    def test_pre_review_pullup_rejected(self):
        parts = gate.unique(self.parts, "ref")
        for k in ("code", "rating", "package", "maker", "mpn"):
            parts["R18"][k] = parts["R16"][k]
        with self.assertRaisesRegex(ValueError, "R18"):
            gate.check_pullup(self.parts)

    def test_missing_and_repeat(self):
        last = self.raw.pop()
        self.rejected("coverage")
        self.raw.extend([last, last])
        self.rejected("duplicate query")

    def test_origin(self):
        self.src[-1]["code"] = self.src[0]["code"]
        self.rejected("duplicate code")

    def test_timestamp(self):
        self.raw[0]["detailPT"] = self.raw[-1]["pagePT"]
        self.rejected("timestamp")

    def test_wrong_service(self):
        self.raw[0]["service"] = ["Economic and Standard", "Wave Soldering"]
        self.rejected("process")

    def test_no_silent_sensor_clearance(self):
        q = next(q for q in self.raw if q["query"] == gate.SENSOR)
        q["service"][-1] = "SMT Assembly"
        q["detail"].update(
            assemblyMode="smtWeld", assemblyModeBatch="smtWeld", assemblyProcess="SMT"
        )
        self.rejected("process")

    def test_no_duplicate_json_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            gate.records(b'{"query": "C1", "query": "C1"}')


class Prices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.new = gate.load()

    def test_tier_edges(self):
        line = self.new["C19269772"]
        self.assertEqual(line.cost(9), D("3.8106"))
        self.assertEqual(line.cost(10), D("4.1200"))
        self.assertEqual(line.cost(34), D("13.7836"))
        for n in (0, 35):
            with self.assertRaisesRegex(ValueError, "stock|quantity"):
                line.cost(n)

    def test_tier_integrity(self):
        for upper in (8, 10):
            line = deepcopy(self.new["C19269772"])
            line.detail["tiers"][0][1] = upper
            with self.assertRaisesRegex(ValueError, "tier"):
                line.cost(9 if upper == 8 else 10)
        line = deepcopy(self.new["C19269772"])
        line.detail["tiers"][0][2] = D(0)
        with self.assertRaisesRegex(ValueError, "tier"):
            line.cost(5)

    def test_both_stock_reads_bind_after_loss(self):
        for which in ("search", "detail"):
            line = deepcopy(self.new["C5212335"])
            (line.detail if which == "detail" else line.quote["rows"][0])[
                "stockCount"
            ] = 8
            self.assertEqual(line.cost(5), D("1.5810"))
            with self.assertRaisesRegex(ValueError, "stock"):
                line.cost(line.quantities()["pooled"])

    def test_cross_block_pool(self):
        line = self.new["C326728"]
        self.assertEqual(line.refs, ("R4", "R14", "R19"))
        self.assertEqual(
            line.quantities(),
            {
                "consumed": 15,
                "pooled": 23,
                "after": 28,
                "with_patch": 23,
                "purchase": 23,
            },
        )
        self.assertEqual(self.old[line.code].quantities()["after"], 28)

    def test_independent_minima(self):
        line = deepcopy(self.new["C5212335"])
        line.detail.update(leastPatchNumber=12, minPurchaseNum=17)
        self.assertEqual(
            line.quantities(),
            {"consumed": 5, "pooled": 9, "after": 9, "with_patch": 12, "purchase": 17},
        )

    def test_run_totals_and_sensor(self):
        expected = [
            ("36.9745", "40.9036", "42.0774"),
            ("51.0245", "57.7814", "58.9203"),
        ]
        for group, values in zip((self.old, self.new), expected):
            for case, usd in zip(("consumed", "pooled", "after"), values):
                self.assertEqual(gate.total(group, case), D(usd))
                self.assertEqual(
                    gate.total(group, case, smt=True), D(usd) - D("0.8050")
                )
        self.assertEqual(gate.total(self.new, "pooled", np=True), D("50.4633"))
        self.assertEqual(
            gate.total(self.new, "consumed", np=True, smt=True), D("45.3135")
        )

    def test_patch_as_physical_minimum(self):
        for group, expected in [(self.old, "130.9689"), (self.new, "185.0687")]:
            boards = gate.patch_run(group)
            self.assertEqual(boards, 20)
            self.assertEqual(gate.total(group, "pooled", boards), D(expected))

    def test_pinned_role(self):
        with self.assertRaisesRegex(ValueError, "digest.*parts.csv"):
            gate.load(gate.NEW, gate.OLD)

    def test_baseline_must_reconcile(self):
        baseline = gate.table((gate.OLD / "pricing.csv").read_bytes())
        baseline[2]["after_USD"] = "0"
        with self.assertRaisesRegex(ValueError, "C15850 after"):
            gate.check_prices(self.old, baseline, "minimum-03")

    def test_current_prices_are_cross_checked(self):
        current = gate.table((gate.NEW / "pricing.csv").read_bytes())
        gate.check_prices(self.new, current, "minimum-04")
        next(r for r in current if r["code"] == "C95204")["pooled_n"] = "40"
        with self.assertRaisesRegex(ValueError, "C95204 pooled"):
            gate.check_prices(self.new, current, "minimum-04")

    def test_delta_by_code(self):
        data = gate.table(gate.sheet(self.old, self.new).encode())
        for key, usd in [
            ("consumed", "14.0500"),
            ("pooled", "16.8778"),
            ("after", "16.8429"),
        ]:
            self.assertEqual(sum(D(row[key + "_delta_USD"]) for row in data), D(usd))
        self.assertEqual(sum(int(row["patch_shortfall"]) > 0 for row in data), 9)


class Report(unittest.TestCase):
    def test_hold_and_published_copy(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(HERE / "check.py")],
            check=False,
            capture_output=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for marker in (
            "HOLD",
            "minimum-03",
            "minimum-04",
            "R18=C95204",
            "31/32",
            "11.55628",
            "3.37556",
            "U4",
            "U10",
            "U8",
            "unknown",
            "unreserved",
        ):
            self.assertIn(marker, proc.stdout)

    def test_regenerate_and_detect_drift(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            shutil.copyfile(HERE / "check.py", root / "check.py")
            doc = (HERE / "README.md").read_text(encoding="utf-8")
            self.assertIn("11.55628", doc)
            (root / "README.md").write_text(
                doc.replace("11.55628", "stale"), encoding="utf-8"
            )
            cmd = [
                sys.executable,
                "-B",
                str(root / "check.py"),
                "--new",
                str(gate.NEW),
                "--old",
                str(gate.OLD),
            ]

            def run(*args):
                return subprocess.run(
                    cmd + list(args), check=False, capture_output=True, encoding="utf-8"
                )

            self.assertNotEqual(run().returncode, 0)
            result = run("--write")
            self.assertEqual(result.returncode, 0, result.stderr)
            for path in ("README.md", "orders.csv"):
                self.assertEqual((root / path).read_bytes(), (HERE / path).read_bytes())
            self.assertEqual(run().returncode, 0)
            (root / "orders.csv").write_bytes(b"stale")
            self.assertNotEqual(run().returncode, 0)
            self.assertEqual(run("--regen").returncode, 0)
            self.assertEqual(
                (root / "orders.csv").read_bytes(), (HERE / "orders.csv").read_bytes()
            )

    def test_orders(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(HERE / "check.py"), "--csv"],
            check=False,
            capture_output=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, (HERE / "orders.csv").read_text(encoding="utf-8"))
        orders = list(csv.DictReader(io.StringIO(proc.stdout)))
        self.assertEqual((len(orders), len({r["code"] for r in orders})), (32, 32))
        self.assertEqual(sum(int(r["qty5"]) for r in orders), 325)
        self.assertEqual(sum(r["library"] == "expand" for r in orders), 22)
        self.assertEqual(
            [r["refs"] for r in orders if int(r["preorder_shortfall"])], ["U4"]
        )
        by_code = {r["code"]: r for r in orders}
        self.assertIn("R18", by_code["C95204"]["refs"].split())
        self.assertNotIn("R18", by_code["C25803"]["refs"].split())
        self.assertEqual(
            [by_code[c]["pooled_n"] for c in ("C95204", "C25803")], ["45", "40"]
        )
        self.assertEqual(
            [r["refs"] for r in orders if r["process_screen"] != "listed SMT"], ["U4"]
        )
        self.assertTrue(
            all(r["footprint_hold"] and r["freeze"] == "HOLD" for r in orders)
        )
        j2 = next(r for r in orders if r["refs"] == "J2")
        self.assertEqual((j2["code"], j2["prior_code"]), ("C594377", "C587667"))


if __name__ == "__main__":
    unittest.main()
