import csv
import unittest
from pathlib import Path


class Scope(unittest.TestCase):
    def setUp(self):
        with Path(__file__).with_name("parts.csv").open(newline="") as f:
            items = list(csv.DictReader(f, strict=True))
        self.b = {r["ref"]: r for r in items}
        self.assertEqual(len(items), len(self.b))
        self.w = {r: t["pins_by_number"].split() for r, t in self.b.items()}

    def test_one_standalone_population(self):
        self.assertLessEqual(len(self.b), 65)
        self.assertTrue(
            {
                "J1",
                "J2",
                "SW1",
                "D1",
                "U1",
                "U3",
                "U4",
                "U5",
                "U6",
                "U7",
                "U8",
                "U10",
                "U12",
                "U17",
                "U18",
            }
            <= set(self.b)
        )
        self.assertLessEqual(sum(r.startswith(("U", "Q")) for r in self.b), 15)
        self.assertTrue(
            all(i["qty"] == "1" and i["code"] and i["mpn"] for i in self.b.values())
        )

    def test_cold_start_topology(self):
        n = self.w
        self.assertEqual(n["U5"][9], "usb")
        self.assertEqual(n["U5"][0], n["U6"][4])
        self.assertEqual(n["U5"][5], n["J2"][1])
        self.assertEqual(n["U1"][5], n["U7"][6])
        self.assertNotEqual(n["U7"][6], n["U7"][0])
        self.assertEqual(self.b["R11"]["mpn"], "0603WAF1303T5E")
        self.assertEqual(self.b["R12"]["mpn"], "0603WAF8200T5E")

    def test_no_raw_live_sources_on_controller(self):
        self.assertFalse(
            set(self.w["U3"])
            & {"ts", "cc1", "cc2", "usb", "pack", "bat_s", "usb_s", "sys"}
        )
        self.assertEqual(self.w["U3"][24:26], ["tx", "rx"])
        self.assertEqual(self.w["U3"][7], "reset")

    def test_dual_latch(self):
        self.assertEqual(
            self.w["U8"],
            [
                "ce_ok",
                "v33",
                "ce_clk",
                "v33",
                "ce_q",
                "charge_n",
                "0",
                "spent_n",
                "window",
                "v33",
                "fire_clk",
                "gate",
                "clear",
                "v33",
            ],
        )
        self.assertEqual(
            self.w["U10"],
            [
                "clear",
                "clear",
                "v33",
                "cc1",
                "trip",
                "cc2",
                "trip",
                "rsock",
                "trip",
                "third",
                "gate",
                "0",
                "clear",
                "clear",
            ],
        )
        self.assertEqual(
            self.w["U12"],
            [
                "clear",
                "clear",
                "v33",
                "age",
                "two",
                "usb_s",
                "trip",
                "ts",
                "cold",
                "hot",
                "ts",
                "0",
                "ce_ok",
                "ce_ok",
            ],
        )

    def test_injection(self):
        self.assertEqual(self.w["R1"], ["out", "fb"])
        self.assertEqual(self.w["R4"], ["fb", "0"])
        self.assertEqual(
            self.w["RN9"], ["a", "b", "v33", "window", "age", "trip", "fb", "fb"]
        )
        self.assertEqual(self.b["R1"]["code"], "C515735")
        self.assertEqual(self.b["R4"]["code"], "C861303")

    def test_sequencing(self):
        import model

        p = model.State()
        self.assertEqual(p.edge(), "00")
        self.assertEqual(p.edge(gate=True, permit=True, want=True), "00")
        self.assertEqual(p.edge(gate=True, permit=True, fire=True), "10")
        self.assertEqual(p.edge(gate=True, permit=True, fire=True, want=True), "11")
        self.assertEqual(
            p.edge(gate=True, permit=True, fire=True, want=True, cc1=True), "00"
        )
        self.assertEqual(p.edge(gate=True, permit=True, fire=True, want=True), "00")
        self.assertFalse(p.charge)
        p.edge(usb=True, temp=True, arm=True, ce=True)
        self.assertTrue(p.charge)
        p.edge(usb=True, temp=False, arm=True, ce=True)
        self.assertFalse(p.charge)
        p.edge(usb=True, temp=True, arm=True, ce=True)
        self.assertFalse(p.charge)

    def test_signal_chain(self):
        import model

        model.check(self.w)
        for ref, pin in [
            ("RN6", 5),
            ("RN8", 1),
            ("Q3", 1),
            ("U10", 13),
            ("U3", 4),
            ("RN4", 4),
            ("R32", 1),
        ]:
            x = {k: list(v) for k, v in self.w.items()}
            x[ref][pin - 1] = "cut"
            with self.assertRaises(AssertionError):
                model.check(x)

    def test_corners(self):
        import model

        z = model.screen()
        lo, mid, hi = z["drive_V"]
        self.assertLess(lo[1], mid[0])
        self.assertLess(mid[1], hi[0])
        self.assertGreater(z["minimum_DPM_reserve_mA_at_50mA"], 0)
        self.assertGreater(min(z["thermal_model_margins_V"].values()), 0)
        self.assertGreater(z["shunt_trip_A"][0], z["max_resistive_A"])
        self.assertLess(z["timeout_s"][1], 5)
        self.assertLess(z["default_source_margin_mA"], 2)

    def test_expose_shared_edges(self):
        import model

        z = model.challenge()
        self.assertEqual(z["no_pressure"], "00")
        self.assertEqual(z["reclock_with_held_pressure"], "11")
        self.assertEqual(z["package_freeze_after_release"], "11")
        self.assertTrue(z["ce_short_at_cold"])
        self.assertEqual(len(z["interrupt"]), 8)
        for trial in z["interrupt"].values():
            self.assertEqual(trial, ["11", "00", "00", "11"])

    def test_nominal_nodes_and_residual(self):
        import bench

        z = bench.compute(self.w)
        self.assertTrue(all(x["load_V"] < x["out_V"] for x in z["levels"]))
        self.assertTrue(
            all(z["levels"][j]["load_V"] < z["levels"][j + 1]["load_V"] for j in (0, 1))
        )
        self.assertEqual([v["command"] for v in z["charging"]], [False, True, False])
        self.assertEqual(
            [v["charge_possible"] for v in z["charging"]], [False, True, False]
        )
        self.assertTrue(z["shorted_CE_cold"]["charge_possible"])
        self.assertGreater(z["bank"]["peak_A"], 10)
        self.assertLess(abs(z["bank"]["fraction"] - 1), 0.001)

    def test_cost_controls(self):
        import copy

        import report

        rows = list(self.b.values())
        quotes = report.snapshot()
        a = report.price(rows, quotes)
        self.assertEqual(sum(i["demand"] for i in a), 310)
        for key in ["stockCount", "componentModelEn", "tiers"]:
            x = copy.deepcopy(quotes)
            x[self.b["R1"]["code"]]["detail"][key] = 0
            with self.assertRaises(AssertionError):
                report.price(rows, x)
        for wrong in (rows[:-1], rows[:-1] + [rows[0]]):
            with self.assertRaises(AssertionError):
                report.price(wrong, quotes)

    def test_adapter_has_no_draw_mode(self):
        import bench

        trials = bench.compute(self.w)["port"]
        self.assertEqual([t["draw_command"] for t in trials], ["11", "00", "00", "11"])
        self.assertGreater(trials[1]["usb_s_V"], trials[2]["usb_s_V"])
        self.assertGreater(trials[3]["trip_V"], trials[3]["usb_s_V"])

    def test_comparison(self):
        here = Path(__file__).parent
        with (here / "delta.csv").open(newline="") as f:
            changes = list(csv.DictReader(f))
        with (here.parent / "lean-11" / "parts.csv").open(newline="") as f:
            old = list(csv.DictReader(f))
        self.assertEqual(len(old), 86)
        before = {q["ref"]: q for q in old}
        self.assertEqual(len(changes), len(set(before) | set(self.b)))
        self.assertEqual({j["ref"] for j in changes}, set(before) | set(self.b))
        for j in changes:
            k = j["ref"]
            a = before.get(k, {})
            b = self.b.get(k, {})
            self.assertEqual(
                (int(j["prior_fit"]), int(j["core_fit"])), (int(bool(a)), int(bool(b)))
            )
            self.assertEqual(
                (j["prior_mpn"], j["core_mpn"]), (a.get("mpn", ""), b.get("mpn", ""))
            )
            decision = (
                "omit"
                if not b
                else "add"
                if not a
                else "change part"
                if a["mpn"] != b["mpn"]
                else "rewire"
                if a["pins_by_number"] != b["pins_by_number"]
                else "keep"
            )
            self.assertEqual(j["decision"], decision)
