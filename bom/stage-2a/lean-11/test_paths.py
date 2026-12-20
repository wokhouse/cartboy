"""Hardware intents. A missing path must not be mistaken for an inhibited one."""

import csv
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
with (HERE / "parts.csv").open(newline="") as f:
    parts = list(csv.DictReader(f, strict=True))
N = {row["ref"]: row["pins_by_number"].split() for row in parts}
M = {row["ref"]: row["mpn"] for row in parts}


def pin(ref, i):
    return N[ref][i - 1]


def pairs(ref):
    return list(zip(N[ref][:4], N[ref][7:3:-1], strict=True))


class TestPaths(unittest.TestCase):
    def test_powered_off(self):
        for adc, d in [(10, 3), (11, 6), (9, 8), (13, 11)]:
            self.assertNotIn(
                pin("U3", adc),
                ["cc1", "cc2", "bat_s", "usb_s"],
                "direct path to an unpowered pad",
            )
            self.assertEqual(pin("U3", adc), pin("U17", d))
            self.assertIn((pin("U3", adc), "0"), pairs("RN13"))
        self.assertEqual(M["U17"], "TMUX1511PWR")
        self.assertEqual(
            [pin("U17", i) for i in (2, 5, 9, 12)], ["cc1", "cc2", "bat_s", "usb_s"]
        )
        self.assertEqual([pin("U17", i) for i in (1, 4, 10, 13)], ["supply_ok"] * 4)
        self.assertEqual(N["U18"], ["supply_ok", "0", "v33", "nc_delay", "v33", "v33"])
        self.assertEqual(N["R16"], ["v33", "supply_ok"])
        for i, j in [(4, 4), (10, 6)]:
            self.assertEqual(pin("J1", i), pin("U10", j))
        self.assertEqual(
            pairs("RN11"), [("cc1", "0"), ("0", "0"), ("0", "0"), ("cc2", "0")]
        )

    def test_isolation_envelope(self):
        self.assertTrue((HERE / "screen.py").is_file(), "no loaded input calculation")
        import screen

        q = screen.inputs(N, M)
        self.assertLess(q["off_V"], 0.30)
        self.assertGreater(q["release_margin_V"], 0)
        self.assertGreaterEqual(q["effective_rd_ohm"][0], 4590)
        self.assertLessEqual(q["effective_rd_ohm"][1], 5610)
        self.assertGreater(q["cc_code"][0][0], 60)
        self.assertLess(q["cc_code"][0][1], 990)
        self.assertTrue(
            all(a <= 1150 <= z or a <= 1900 <= z for a, z in q["cc_code"][1:])
        )
        self.assertLess(q["on_R_ohm"], 6140)
        self.assertLess(q["adc_max_V"], 3.267)
        with self.assertRaises((AssertionError, ValueError)):
            screen.inputs(N, {**M, "RN13": M["RN1"]})

    def test_charge_cold(self):
        self.assertNotEqual(pin("U12", 14), pin("Q1", 1), "no retained rejection")
        import thermal

        for fault in (
            "none",
            "CE-ground",
            "U12.14",
            "U15.2",
            "feed-weld",
            "U12.13",
            "U10.13",
        ):
            for load in (22897, 18410, 4700, 4850, 1e9, 0.01):
                with self.subTest(fault=fault, ntc=load):
                    cold, run = thermal.trace(N, M, fault, load)
                    self.assertLessEqual(max(x["into_mA"] for x in cold), 0)
                    self.assertLessEqual(max(x["feed_stage_mA"] for x in cold), 0)
                    self.assertEqual(run[2]["grants"], "11")
                    self.assertEqual(run[2]["feed_stage_mA"] > 0, fault == "CE-ground")
                    self.assertEqual(run[4]["grants"], run[3]["grants"])
                    self.assertIn(run[3]["grants"], ("00", "10", "01"))
                    self.assertLessEqual(run[0]["into_mA"], 0)
                    self.assertGreater(run[2]["into_mA"], 400)
                    for j in (3, 4, 5):
                        self.assertLessEqual(run[j]["into_mA"], 0)
                    self.assertGreater(run[-1]["into_mA"], 400)
        with self.assertRaises(ValueError):
            thermal.trace(N, M, "U15.3", 22897)
        bad = {**N, "U15": N["U15"][:]}
        bad["U15"][1] = "ce_ok"
        with self.assertRaises((ValueError, AssertionError)):
            thermal.trace(bad, M, "CE-ground", 22897)

    def test_ntc_windows(self):
        self.assertIn("U15", N)
        import thermal

        for margin in thermal.corners(N, M).values():
            self.assertGreater(margin, 0)

    def test_compensation(self):
        self.assertEqual(
            [x for x in N if x.startswith("RN") and "fb" in N[x]],
            [],
            "selector changes the compensation pole",
        )
        import screen

        z = screen.levels(N, M)
        self.assertEqual(len(z), 4)
        for row in z:
            self.assertLess(row["error_pct"], 6)
            self.assertLess(row["peak_A"], 3.7)
            self.assertGreater(row["socket_min_V"], 2.0)
        self.assertTrue(z[3]["max_V"] < z[2]["min_V"] and z[2]["max_V"] < z[0]["min_V"])

    def test_reset(self):
        self.assertTrue("C8" in N, "missing filter")
        self.assertEqual(M["C8"], "CL05B104KO5NNNC")
        self.assertEqual(N["C8"], ["reset", "0"])
        self.assertEqual(pin("U3", 8), "reset")
        self.assertIn(("reset", "v33"), pairs("RN2"))
        self.assertIn(("want", "0"), pairs("RN1"))
        self.assertIn(("window", "0"), pairs("RN1"))
        self.assertIn(("kill", "v33"), pairs("RN8"))

    def test_energy_path(self):
        self.assertNotIn(
            pin("U7", 1), ["out", "lead"], "output bank discharges through the switch"
        )
        import power

        q = power.screen(N, M)
        self.assertLess(q["timeout_max_s"], 5.0)
        self.assertGreater(q["timeout_min_s"], 1.5)
        self.assertGreater(q["trip_min_A"], q["load_max_A"])
        self.assertLess(q["trip_max_A"], 3)
        self.assertLess(q["blank_max_ms"], 8)
        self.assertGreater(q["blank_min_ms"], 1.5)
        self.assertLess(q["off_V"], 0.04)
        self.assertLess(q["tail_to_50mV_ms"], 150)
        self.assertEqual(q["restarts"], 0)
        self.assertEqual(q["positive"], 7)
        for k, j, v in [
            ("U15", 1, "nc"),
            ("U7", 3, "want"),
            ("U1", 6, "pack"),
            ("U11", 6, "0"),
            ("U15", 14, "want"),
        ]:
            bad = {**N, k: N[k][:]}
            bad[k][j - 1] = v
            with self.assertRaises((AssertionError, ValueError)):
                power.screen(bad, M)

    def test_deadline_leakage(self):
        self.assertEqual(
            M["R38"], "0603WAF1003T5E", "270k cannot reach age trip at 5.1uA leakage"
        )
        import power

        z = power.screen(N, M)
        self.assertGreater(z["timing_headroom_V"], 0.4)
        self.assertLess(z["reset_to_50mV_s"], 1.5)
        self.assertEqual(z["credited_physical_interrupt"], False)

    def test_inert_pulse(self):
        import power

        self.assertTrue(hasattr(power, "bank"))
        for r in (0.03, 0.05, 0.1):
            coarse = power.bank(r, 2)
            fine = power.bank(r, 1)
            self.assertGreater(fine["peak_A"], 8)
            self.assertLess(abs(fine["peak_A"] - coarse["peak_A"]), 0.05)
            self.assertLess(abs(fine["Joule_uJ"] - fine["initial_uJ"]), 0.1)

    def test_damped_output(self):
        self.assertIn("R22", N, "no board-side damping for bank discharge")
        self.assertEqual(N["R22"], ["out", "lead"])
        self.assertEqual(M["R22"], M["R32"])
        self.assertEqual(pin("RN10", 1), "lead")
        import power

        for cap in [13, 24]:
            z = power.bank(0.0594, 1, cap, 3.10)
            self.assertGreater(z["min_V"], -0.30)

    def test_reference_open_and_pin_fault(self):
        self.assertNotEqual(
            pin("U15", 9), pin("U7", 3), "one output defeats both stops"
        )
        import power

        q = power.screen(N, M)
        self.assertGreater(q["R14_open_inhibit_V"], 0.1)
        self.assertGreater(q["Q_high_inhibit_V"], 0.1)
        self.assertGreater(q["normal_run_margin_V"], 0.1)
        self.assertGreater(q["cc_margin_V"], 0.1)

    def test_sensor_bridge(self):
        self.assertNotEqual(pin("U3", 14), "ts", "shunt input can load the only NTC")
        import thermal

        for rt in (18410, 22897, 30000, 1000000):
            denied, run = thermal.trace(N, M, "sense-bridge", rt)
            self.assertGreater(run[2]["into_mA"], 400)
            self.assertLessEqual(max(x["into_mA"] for x in run[3:6]), 0)
            self.assertLessEqual(max(x["into_mA"] for x in denied), 0)

    def test_purchase(self):
        self.assertTrue((HERE / "report.py").is_file(), "missing ledger check")
        from copy import deepcopy

        import report

        t = report.snapshot()
        a = report.price(parts, t)
        self.assertEqual(sum(i["demand"] for i in a), 5 * len(parts))
        self.assertEqual({q["code"] for q in a}, set(t))
        self.assertEqual(
            {q["refs"] for q in a if "Standard Only" in q["service"]}, {"U1"}
        )
        self.assertEqual({q["refs"] for q in a if q["process"] != "SMT"}, {"U4"})
        for who, field, value in [
            ("detail", "stockCount", 0),
            ("search", "componentCode", "other"),
            ("detail", "tiers", []),
            ("page", "model", False),
        ]:
            bad = deepcopy(t)
            bad["C19269772"][who][field] = value
            with self.assertRaises((AssertionError, ValueError)):
                report.price(parts, bad)
        with self.assertRaises((AssertionError, ValueError)):
            report.price(parts + parts[:1], t)

    def test_tiers(self):
        from copy import deepcopy
        from decimal import Decimal as D

        import report

        t = report.snapshot()
        for who, key, x in [
            ("page", "model", "false"),
            ("page", "url", "https://invalid.example/C2073319"),
            ("detail", "lossNumber", -1),
            ("detail", "leastNumber", 2.5),
            ("search", "minPurchaseNum", False),
        ]:
            case = deepcopy(t)
            case["C2073319"][who][key] = x
            with (
                self.subTest(field=key),
                self.assertRaises((ValueError, AssertionError)),
            ):
                report.price(parts, case)
        bad = deepcopy(t)
        for s in ["detail", "search"]:
            bad["C2073319"][s]["tiers"] = [[1, -1, D("Infinity")]]
        with self.assertRaises((ValueError, AssertionError)):
            report.price(parts, bad)
        with self.assertRaises((ValueError, AssertionError)):
            report.price([parts[1]] + parts[1:], t)
        one = t["C19269772"]
        one["detail"]["tiers"] = one["search"]["tiers"] = [
            [1, 15, D("1")],
            [16, 19, D(".60")],
            [20, -1, D(".55")],
        ]
        for minimum, expected, rate in [(5, 19, ".60"), (20, 20, ".55")]:
            one["detail"]["leastNumber"] = minimum
            item = next(i for i in report.price(parts, t) if i["code"] == "C19269772")
            self.assertEqual(
                (item["quantity"], D(item["usd"]), D(item["loaded_usd"])),
                (expected, expected * D(rate), D(15)),
            )

    def test_broken_open_tier(self):
        import report

        t = report.snapshot()
        for who in ("detail", "search"):
            t["C2073319"][who]["tiers"] = [[-2, -1, "0.55"]]
        with self.assertRaises((ValueError, AssertionError)):
            report.price(parts, t)
