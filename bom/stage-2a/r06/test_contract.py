"""Counterexamples first. Offline desk contract, not powered-device tests."""

import unittest
from itertools import product

import trial as t


class Stop(unittest.TestCase):
    def test_physical_package_challenges(self):
        prior = [x for x in t.read(t.OLD / "packages.csv") if x["split"] == "True"]
        self.assertEqual((66, 6), (len(prior), sum(x["stop"] == "11" for x in prior)))
        rows = t.injections()
        self.assertEqual({x["demand"] for x in prior}, {x["demand"] for x in rows})
        self.assertTrue(
            rows
            and all(
                x["start"] == "11" and "11" not in (x["stop"], x["held"], x["edge"])
                for x in rows
            )
        )
        self.assertEqual({"00", "01", "10"}, {x["stop"] for x in rows})
        self.assertEqual(
            "11", t.inject("draw", "U1", "wrong class", common=True)["stop"]
        )
        self.assertEqual(
            "11", t.inject("preheat", "UfastA", "loss_of_current", common=True)["stop"]
        )
        self.assertEqual("11", t.inject("draw", "U1", "expiry", common=True)["stop"])

    def test_survivor_and_jammed_contact(self):
        for mode in ("draw", "preheat"):
            for stuck, expect in (("", "00"), ("A", "10"), ("B", "01"), ("AB", "11")):
                x = t.occupancy(mode, stuck)
                self.assertEqual(
                    (x["start"], x["stop"], x["held"], x["late"]),
                    ("11", expect, expect, expect),
                )
            for failed, expect in (("U17", "10"), ("U17B", "01")):
                x = t.occupancy(mode, weld=failed)
                self.assertEqual(x["stop"], "00")
                self.assertEqual(x["poles"], expect)

    def test_charge_release_timing(self):
        cases = t.feed_losses()
        self.assertEqual(len(cases), 192)
        self.assertTrue(
            all(
                x["start"] == "11"
                and x["old_edge"] == "11"
                and x["stop"] == x["held"] == x["late"] == "00"
                and x["fresh"] == "11"
                for x in cases
            )
        )
        self.assertTrue(all(x["late"] == "11" for x in t.feed_losses(shrink=501)))

    def test_no_new_clock_from_held_request(self):
        rows = t.withdrawals()
        self.assertEqual(len(rows), 192)
        self.assertTrue(
            all(
                x["old_edge"] == "11"
                and x["stop"] == x["held"] == x["edge"] == "00"
                and x["fresh"] == "11"
                for x in rows
            )
        )
        self.assertEqual("11", t.withdraw("A", 0.1)["stop"])
        self.assertEqual("11", t.withdraw("A", 1, autoreload=True)["held"])

    def test_charge_two_series_feeds(self):
        rows = t.charge_cases()
        self.assertTrue(
            rows
            and all(
                x["start"] == "11"
                and "11" not in (x["stop"], x["recovered"], x["extra"])
                for x in rows
            )
        )
        self.assertEqual({"01", "10", "00"}, {x["stop"] for x in rows})
        self.assertEqual("11", t.charge("temp", "none", clear_credit=False)["extra"])

    def test_both_clears_before_first_clock(self):
        for lane in t.SIDES:
            f = t.Feed(lane)
            f.pulse(ok=False, edge=False, reload_at_rest=True)
            f.pulse(ok=True, edge=False)
            f.pulse(ok=False, edge=False)
            self.assertFalse(
                f.pulse(ok=True, edge=True), "an unused permission survived its veto"
            )

    def test_clear_each_credit_not_just_command(self):
        for lane in t.SIDES:
            f = t.Feed(lane)
            self.assertFalse(f.pulse(ok=True, edge=False, reload_at_rest=True))
            self.assertFalse(f.pulse(ok=False, edge=False))
            self.assertFalse(f.pulse(ok=True, edge=True))
            f.pulse(ok=True, edge=False, reload_at_rest=True)
            self.assertTrue(f.pulse(ok=True, edge=True))
        for use, reason, mask in product((False, True), t.CAUSES, ("", "A", "B", "AB")):
            s = t.interrupted(reason, use, mask)
            self.assertEqual("11" if use else "00", s["before"])
            self.assertEqual(["00"] * 3, [s[k] for k in ("stop", "restored", "late")])
            self.assertEqual("11", s["fresh"])
            if not use:
                self.assertEqual(t.bits(k in mask for k in t.SIDES), s["original_late"])
            for lane in t.SIDES:
                self.assertNotEqual(
                    t.interrupted(reason, use, mask, miss=lane)["late"], "11"
                )
            self.assertEqual(t.interrupted(reason, use, "AB", miss="AB")["late"], "11")

    def test_history(self):
        self.assertTrue(t.journal()["cuts"] > 100)
        self.assertFalse(t.can_service([1, 1, 1]))
        self.assertFalse(t.can_service([0, 1], local=False))
        self.assertFalse(t.can_service([0, 1], rest=False))
        self.assertTrue(t.can_service([1, 0, 1]))
        self.assertTrue(t.journal()["one_writer_control"])
        self.assertFalse(t.journal()["unsafe_pair"])

    def test_request_owner(self):
        for args in product(
            ("draw", "preheat"),
            (
                "cancel",
                "expiry",
                "pressure",
                "lock",
                "reset",
                "cable",
                "thermal",
                "link",
                "service",
            ),
        ):
            x = t.sequence(*args)
            self.assertEqual(x["start"], "11")
            if args == ("draw", "link"):
                self.assertEqual(x["stop"], "11")
            else:
                self.assertEqual(
                    [x[k] for k in ("stop", "held", "no_rearm")], ["00"] * 3
                )
            self.assertEqual(x["fresh"], "11")
        self.assertFalse(t.admit("preheat", "01", "01", True, False, True))
        self.assertFalse(t.admit("draw", "10", "10", True, True, False))
        self.assertFalse(t.admit("preheat", "00", "00", True, False, False))
        self.assertFalse(t.admit("draw", "11", "00", True, True, False))
        self.assertFalse(t.admit("draw", "00", "00", False, True, False))
        self.assertFalse(t.admit("draw", "00", "00", True, False, False))


class Analogue(unittest.TestCase):
    def test_voltage_selector(self):
        orig = t.levels(old=True)
        self.assertLess(min(x["class_mV"] for x in orig), 0)
        rows = t.levels()
        self.assertEqual(len(rows), 36)
        self.assertEqual({x["code"] for x in rows if x["admit"]}, {"00", "01", "11"})
        self.assertTrue(
            all(
                x["class_mV"] > 0 and x["adc_mV"] > 0 and x["wrong_trip"]
                for x in rows
                if x["code"] != "10"
            )
        )
        self.assertFalse(any(x["admit"] for x in rows if x["pack"] <= 3.3))
        self.assertFalse(
            any(x["admit"] for x in rows if x["pack"] == 3.6 and x["code"] == "11")
        )
        self.assertFalse(any(x["admit"] for x in t.levels(error=0.090)))

    def test_limited_fault_and_weak_bank(self):
        s = t.limits()
        self.assertLess(s["peak_bound_A"], 8)
        self.assertGreater(s["trip_min_A"], s["load_max_A"])
        self.assertLess(s["open_max_mV"], s["min_current_low_mV"])
        self.assertGreater(s["min_sense_mV"], s["min_current_high_mV"])
        self.assertGreater(t.limits(delay=3)["peak_bound_A"], 8)
        self.assertGreater(s["rise_reserve_us"], 0)
        self.assertGreater(s["abort_reserve_us"], 0)
        self.assertLess(t.limits(skew=25)["rise_reserve_us"], 0)
        rows = t.bank()
        self.assertTrue(any(not x["detected"] for x in rows))
        self.assertTrue(all(x["cut"] for x in rows if x["feed_limit_A"] > 0))
        self.assertEqual(len(rows), 216)

    def test_power(self):
        self.assertFalse(t.boot(2.95, 0)["qualified"])
        self.assertTrue(t.boot(2.95, 4.75)["qualified"])
        self.assertFalse(t.boot(2.95, 4.75, behind=True)["qualified"])
        self.assertTrue(t.boot(3.6, 0)["qualified"])
        self.assertFalse(t.boot(3.6, 0, droop=0.2)["qualified"])
        self.assertGreaterEqual(t.VLO, 3.0)
        self.assertLess(t.power()["cc_threshold_mV"][1], 780)
        p = t.power()
        self.assertGreater(p["port_reserve_mA"], 0)
        self.assertGreater(p["charge_reserve_mV"], 0)
        self.assertLess(t.power(iset=680)["port_reserve_mA"], 0)
        self.assertLess(t.power(vset=4.2)["cv_reserve_mV"], 0)
        for a, b in ((0.85, 0.02), (0.01, 1.58)):
            self.assertTrue(t.grant(a, b, 4.9))
        for a, b in ((0, 0), (0.4, 0.01), (0.98, 0.88), (2.4, 0.0)):
            self.assertFalse(t.grant(a, b, 4.9))
        self.assertFalse(t.grant(0.85, 0.02, 5.6))
        self.assertFalse(t.grant(0.85, 0.02, 4.9, fresh=False))

    def test_thermal_and_probe(self):
        x = t.temperature()
        self.assertTrue(
            10
            < x["cold_min_C"]
            < x["cold_max_C"]
            < x["hot_min_C"]
            < x["hot_max_C"]
            < 45
        )
        self.assertFalse(t.therm([0, 10000, 10000, 10000]))
        self.assertFalse(t.therm([10000, 10000, 1e8, 10000]))
        self.assertFalse(t.therm([10000] * 4, bond=False))
        self.assertTrue(t.therm([10000] * 4))
        self.assertLess(t.probe()["max_dead_V"], 3.6)
        self.assertGreater(t.probe()["gap_mV"], 0)
        self.assertLess(t.probe(error=5)["gap_mV"], 0)


class Evidence(unittest.TestCase):
    def test_probe_includes_socket_return_and_taps(self):
        q = t.probe()
        self.assertGreater(
            q["short_mV"], 1.5
        )  # 100 mOhm socket fault plus return shunt
        self.assertLess(
            q["load_min_mV"], 3.994
        )  # two local taps and Rtail remain present
        self.assertGreater(q["open_input_min_mV"], 400)

    def test_correlated_probe_error(self):
        q = t.probe_codes()
        self.assertLess(q["prior_gap_codes"], 0)
        self.assertTrue(
            q["short_high"]
            < q["lower"]
            <= q["load_low"]
            <= q["load_high"]
            <= q["upper"]
            < q["open_low"]
        )
        self.assertTrue(
            q["all_healthy_pass"] and q["short_rejected"] and q["open_rejected"]
        )
        self.assertFalse(t.probe_codes(shift=128)["short_rejected"])
        self.assertFalse(t.probe_codes(restored=False)["all_healthy_pass"])
        self.assertFalse(t.probe_codes(sampled_comp=True)["all_healthy_pass"])
        self.assertFalse(t.probe_codes(stable=False)["all_healthy_pass"])

    def test_sampled_fault(self):
        q = t.contact_challenges()
        self.assertLess(q["direct_gap_mV"], 0)
        self.assertGreater(q["amplified_gap_mV"], 0)
        self.assertLess(q["amplified_high_mV"], 300)
        self.assertTrue(q["false_accept_single"])
        self.assertGreater(q["jump_mV"], q["amplified_gap_mV"])
        self.assertEqual(q["single_jump_escapes"], 0)
        self.assertEqual(q["single_jump_refused"], q["single_jump_total"])
        self.assertTrue(q["coherent_jump_control"])
        self.assertTrue(q["valid_probe"])

    def test_both_edges_of_fresh_permission(self):
        self.assertFalse(t.valid_start(reset_ok=True, ready_flag=True, wait_us=0))
        self.assertFalse(t.valid_start(comp_ready=False))
        self.assertFalse(t.valid_start(fault=True))
        self.assertFalse(t.valid_start(power=False))
        self.assertFalse(t.valid_start(raw_low=False))
        self.assertTrue(t.valid_start())
        f = t.Feed("B")
        f.pulse(ok=False, edge=False, reload_at_rest=True)
        self.assertFalse(f.pulse(ok=False, edge=True))
        self.assertFalse(f.pulse(ok=True, edge=True))
        p = t.Pole("B")
        p.prepare(True, True, True)
        p.observe(live=False)
        p.launch(True)
        self.assertFalse(p.active)

    def test_tap_fault_and_boot_floor(self):
        x = t.temperature(inject=True)
        self.assertGreater(x["cold_min_C"], 10)
        self.assertLess(x["hot_max_C"], 45)
        self.assertLess(t.temperature(inject=True, series=100000)["unallocated_C"], 0)
        self.assertTrue(
            t.therm([10000] * 4)
        )  # detached plausible sensor is not diagnosed
        self.assertLess(t.boot(2.95, 0)["input_V"], t.boot(3.6, 0)["input_V"])

    def test_static_no_shared_success(self):
        checks = t.extra_demands()
        self.assertTrue(
            checks
            and all(
                r["start"] == "11" and "11" not in (r["stop"], r["retry"])
                for r in checks
            )
        )
        self.assertTrue(all(r["series_off"] for r in t.dual_charge()))
        self.assertTrue(all(r["class_cut"] for r in t.substitutions()))
        self.assertTrue(all(r["stale"] == "00" for r in t.substitutions()))

    def test_cost_replay(self):
        from csv import DictReader
        from decimal import Decimal
        from io import StringIO

        import audit

        docs = audit.outputs()
        lines = list(DictReader(StringIO(docs["totals.csv"])))
        now = [x for x in lines if x["scope"] == "r06"]
        self.assertEqual(len(now), 4)
        self.assertEqual([x["short"] for x in now], ["", "", "", "C2877858"])
        self.assertEqual(
            [(x["placements"], x["semis"], x["nonpassive"], x["codes"]) for x in now],
            [("161", "36", "45", "72")] * 4,
        )
        self.assertEqual(Decimal(now[0]["parts_USD"]), Decimal("27.0393"))
        self.assertEqual(Decimal(now[0]["non_USD"]), Decimal("24.0016"))
        self.assertEqual(len(list(DictReader(StringIO(docs["prices.csv"])))), 288)
        trade = {x["case"]: x for x in DictReader(StringIO(docs["alternatives.csv"]))}
        self.assertEqual(trade["serial buck"]["positions"], "156")
        self.assertTrue(
            all(
                x["status"] == "not equivalent" and int(x["positions"]) > 65
                for x in trade.values()
            )
        )

    def test_pricing_boundaries(self):
        from copy import deepcopy

        import audit

        inv, cat = audit.inputs()
        cpu = [x for x in inv if x["id"] in ("U1", "Uv")]
        self.assertEqual(str(audit.quote(cpu, cat, "consumed")[0]["rate"]), "1.4474")
        self.assertEqual(
            str(audit.quote(cpu[:1], cat, "consumed")[0]["rate"]), "1.7112"
        )
        constrained = dict(cat)
        code = "C22362630"
        constrained[code] = deepcopy(cat[code])
        constrained[code]["detail"]["stockCount"] = 9
        self.assertFalse(audit.quote(cpu, constrained, "pooled")[0]["enough"])
        for key, value in [
            ("componentModelEn", "MSPM0G3507"),
            ("tiers", [[1, -1, 1]]),
            ("assemblyProcess", "THT"),
        ]:
            bad = dict(cat)
            bad[code] = deepcopy(cat[code])
            bad[code]["detail"][key] = value
            with self.assertRaises(AssertionError):
                audit.validate(inv, bad)
        for key, value in [
            ("quantity", "?"),
            ("quantity", "0"),
            ("id", "ghost"),
            ("decision", "approved"),
        ]:
            with self.assertRaises(AssertionError):
                audit.validate(
                    [{**x, key: value} if x["id"] == "C_UwA" else x for x in inv], cat
                )

    def test_ledger_and_pins(self):
        import audit

        inv, prices = audit.inputs()
        self.assertTrue(prices)
        for fn in (
            lambda: audit.validate(inv[:-1], prices),
            lambda: audit.validate(inv + [inv[0]], prices),
            lambda: audit.validate(
                [dict(x, code="C15195") if x["id"] == "R35" else x for x in inv], prices
            ),
        ):
            with self.assertRaises(AssertionError):
                fn()
        pin = t.read(t.HERE / "pins.csv")
        audit.pins(pin)
        for j in (2, 8, 15, 29, 46):
            bad = [r.copy() for r in pin]
            bad[j]["function"] = "GPIO"
            with self.assertRaises(AssertionError):
                audit.pins(bad)


if __name__ == "__main__":
    unittest.main()
