"""Acceptance: physical sites and normal signal paths, before interpreting behavior."""

import csv
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Board(unittest.TestCase):
    def setUp(self):
        f = HERE / "parts.csv"
        self.assertTrue(f.is_file(), "missing the functional inventory")
        with f.open(newline="") as fp:
            self.rows = list(csv.DictReader(fp, strict=True))
        self.parts = {a["ref"]: a for a in self.rows}
        self.n = {k: v["pins_by_number"].split() for k, v in self.parts.items()}

    def test_population(self):
        expected = [
            "U1",
            "U3",
            "U4",
            "U5",
            "U6",
            "U17",
            "Q1",
            "D1",
            "SW1",
            "J1",
            "J2",
            "L1",
            "L2",
            "C1",
            "C2",
            "C4",
            "C6",
            "C7",
            "C8",
            "C9",
            "C10",
            "C11",
            "C12",
            "C13",
            "C14",
            "C15",
            "R1",
            "R4",
            "R11",
            "R12",
            "RN2",
            "RN3",
            "RN4",
            "RN9",
            "RN11",
            "RN13",
        ]
        self.assertEqual(len(self.rows), 36)
        self.assertEqual(set(self.parts), set(expected))
        self.assertTrue(all(x["qty"] == "1" and all(x.values()) for x in self.rows))

    def test_power_and_output(self):
        n = self.n
        self.assertEqual(n["J2"], ["pack", "ts", "0"])
        self.assertEqual(n["U1"], ["buck_en", "pg", "fb", "0", "sw", "pack"])
        self.assertEqual(n["L1"], ["sw", "out"])
        self.assertEqual(n["R1"], n["C4"])
        self.assertEqual(n["R1"], ["out", "fb"])
        self.assertEqual(n["R4"], ["fb", "0"])
        self.assertEqual(
            n["U6"],
            ["v33", "lx2", "0", "lx1", "sys", "sys", "sys", "sys", "0", "v33", "0"],
        )
        self.assertEqual(n["L2"], ["lx1", "lx2"])
        for rail, refs in [
            ("pack", "C1 C12"),
            ("out", "C2"),
            ("reset", "C8"),
            ("sys", "C11 C13 C14"),
            ("v33", "C6 C7 C9"),
            ("usb", "C10"),
        ]:
            for k in refs.split():
                self.assertEqual(n[k], [rail, "0"])

    def test_gate_and_cable(self):
        n = self.n
        self.assertEqual(self.parts["Q1"]["mpn"], "AO6800")
        self.assertEqual(n["Q1"], ["ce_gate", "0", "usb", "buck_en", "0", "ce_n"])
        self.assertEqual(
            n["U5"],
            [
                "sys",
                "pack",
                "stat2",
                "ce_n",
                "0",
                "ts",
                "ilim",
                "iset",
                "stat1",
                "usb",
                "0",
            ],
        )
        self.assertEqual(n["R11"], ["ilim", "0"])
        self.assertEqual(n["R12"], ["iset", "0"])
        self.assertEqual(
            n["J1"],
            [
                "0",
                "usb",
                "nc_s2",
                "cc1",
                "nc_dm2",
                "nc_dp1",
                "nc_dm1",
                "nc_dp2",
                "nc_s1",
                "cc2",
                "usb",
                "0",
                "0",
                "0",
                "0",
                "0",
            ],
        )
        self.assertEqual(
            n["U17"],
            [
                "sample",
                "cc1",
                "cc1_adc",
                "sample",
                "cc2",
                "cc2_adc",
                "0",
                "pack_adc",
                "bat_s",
                "sample",
                "ts_adc",
                "ts",
                "sample",
                "v33",
            ],
        )
        self.assertEqual(n["U4"], ["nc_tm", "gate", "v33", "0"])
        self.assertEqual(
            n["U3"],
            [
                "clk",
                "nc_c16",
                "boot",
                "nc_a12",
                "button",
                "v33",
                "0",
                "reset",
                "pack_adc",
                "cc1_adc",
                "cc2_adc",
                "red",
                "bus_adc",
                "stat1",
                "ts_adc",
                "pg",
                "stat2",
                "green",
                "blue",
                "gate",
                "ce_gate",
                "b",
                "a",
                "pulse",
                "tx",
                "rx",
                "sample",
                "dio",
            ],
        )
        self.assertEqual(n["SW1"], ["button", "button", "0", "0"])
        self.assertEqual(n["D1"], ["0", "0", "0", "blue_a", "red_a", "green_a"])

    def test_array_elements(self):
        # Opposite pins, not adjacent: independent from the generator and native land readback.
        for ref, val, legs in [
            ("RN2", "C874126", "boot:0 stat1:v33 sample:0 stat2:v33"),
            ("RN3", "C425239", "red:red_a green:green_a blue:blue_a pulse:buck_en"),
            ("RN4", "C874126", "ce_n:sys ce_gate:0 pack:bat_s bat_s:0"),
            ("RN9", "C173315", "a:fb b:fb buck_en:0 gate:0"),
            ("RN11", "C711414", "cc1:0 bus_adc:0 pack_adc:0 cc2:0"),
            ("RN13", "C173315", "cc1_adc:0 cc2_adc:0 ts_adc:0 usb:bus_adc"),
        ]:
            v = self.n[ref]
            self.assertEqual(self.parts[ref]["code"], val)
            self.assertEqual(len(v), 8)
            self.assertEqual([v[i] + ":" + v[7 - i] for i in range(4)], legs.split())

    def test_inert_profile(self):
        self.assertTrue((HERE / "bench.py").exists(), "missing load circuit")
        import bench

        self.assertEqual(self.n["U1"][4], "sw")
        triplets = bench.levels(self.n)
        self.assertEqual(len(triplets), 12)
        for r in (1.3, 1.4, 1.5):
            nodes = {row["ab"]: row for row in triplets if row["load_ohm"] == r}
            for key, rail in [
                ("11", 2.341),
                ("10", 2.678),
                ("00", 3.015),
                ("01", 2.678),
            ]:
                a = nodes[key]
                self.assertAlmostEqual(a["out_V"], rail, delta=0.001)
                self.assertAlmostEqual(
                    a["terminal_V"], rail * r / (r + 0.02), delta=0.001
                )
                self.assertAlmostEqual(a["current_A"], a["terminal_V"] / r, delta=1e-5)
                self.assertLess(a["current_A"], 3)
                self.assertAlmostEqual(a["fb_V"], 0.6, delta=0.00001)

    def test_attach_and_qualification(self):
        self.assertTrue((HERE / "bench.py").exists(), "no analog checks")
        import bench

        for source in (0, 1, 2):
            for charge in (0, 1):
                x = bench.nodes(self.n, source, 180 if source else 0, charge, 1)
                self.assertLess(abs(x["pack_adc"] - 0.934), 0.002)
                self.assertLess(abs(x["bus_adc"] - (0.2426 if source else 0)), 0.001)
                self.assertEqual(x["ce_n"] < 0.4, bool(charge))
                self.assertEqual(x["buck_en"] >= 1.0, not source)
                self.assertAlmostEqual(
                    x["ts_adc"], 0.34545 if source else 0, delta=0.001
                )
                for port in (1, 2):
                    self.assertAlmostEqual(
                        x[f"cc{port}_adc"],
                        0.87345 if port == source else 0,
                        delta=0.001,
                    )
        self.assertLess(bench.nodes(self.n, 0, 0, 0, 0)["buck_en"], 0.4)

    def test_catalog(self):
        self.assertTrue((HERE / "report.py").is_file(), "missing pooled count")
        import report

        snap = report.snapshot()
        self.assertEqual(len(report.price(self.rows, snap)), 26)
        for field, bad in [
            ("componentModelEn", "wrong"),
            ("stockCount", 0),
            ("tiers", []),
        ]:
            with self.subTest(field=field):
                q = snap["C112133"]
                q = {**q, "detail": {**q["detail"], field: bad}}
                with self.assertRaises(AssertionError):
                    report.price(self.rows, {**snap, "C112133": q})


if __name__ == "__main__":
    unittest.main()
