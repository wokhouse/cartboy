import unittest
from itertools import product
from pathlib import Path

from host import (
    ALLOW,
    CANCEL,
    DRAW,
    FIRE,
    HIGH,
    LOCKED,
    LOW,
    MID,
    OFF,
    PREHEAT,
    SELECT,
    SERVICE,
    UNLOCK,
    Policy,
)


class GuardTests(unittest.TestCase):
    def test_active_stop_with_processor_frozen(self):
        self.assertTrue(Path("replay.py").exists(), "no pressure/fault sweep")
        import replay as r

        for version, event in product(("select", "mcu"), r.EVENTS):
            with self.subTest(version=version, event=event):
                hw = r.Guard(version)
                self.assertEqual(hw.edge(False, ALLOW), "00")
                self.assertEqual(hw.edge(True, ALLOW), "00")
                self.assertEqual(hw.edge(True, FIRE), "11")
                self.assertEqual(hw.edge(event != "release", FIRE, event), "10")
                self.assertEqual(hw.edge(True, FIRE), "10")
                self.assertEqual(hw.edge(True, 2), "10")
                self.assertEqual(hw.edge(True, OFF), "00")
                self.assertEqual(hw.edge(True, ALLOW), "00")
                self.assertEqual(hw.edge(True, FIRE), "10")
                hw.edge(False, OFF)
                hw.edge(False, ALLOW)
                hw.edge(True, ALLOW)
                self.assertEqual(hw.edge(True, FIRE), "11")

    def test_transient_loss_and_wrong_shortcuts(self):
        import replay as r

        for v, t in [("select", "10"), ("mcu", "11")]:
            g = r.Guard(v)
            g.edge(False, ALLOW)
            g.edge(True, ALLOW)
            g.edge(True, FIRE)
            self.assertEqual(g.edge(True, ALLOW), "01" if v == "mcu" else "00")
            self.assertEqual(g.edge(True, FIRE), t)
            self.assertEqual(g.edge(True, 2), "10")
        for version, event, after in [
            ("cpu", "timeout", "11"),
            ("cpu", "overcurrent", "11"),
            ("level", "overcurrent", "10"),
        ]:
            g = r.Guard(version)
            g.edge(False, ALLOW)
            g.edge(True, ALLOW)
            self.assertEqual(g.edge(True, FIRE), "11")
            self.assertEqual(g.edge(True, FIRE, event), after)
            self.assertEqual(g.edge(True, FIRE), "11")

    def test_abort_before_first_request(self):
        import replay as r

        for v, fault in product(("select", "mcu"), r.EVENTS - {"release"}):
            g = r.Guard(v)
            g.edge(False, ALLOW)
            g.edge(True, ALLOW)
            g.edge(True, ALLOW, fault)
            self.assertEqual(g.edge(True, FIRE), "10")
        for v in ["select", "mcu"]:
            g = r.Guard(v)
            g.edge(False, ALLOW)
            g.edge(True, ALLOW)
            self.assertEqual(g.edge(False, FIRE), "10")
            self.assertEqual(g.edge(True, FIRE), "10")


class Integration(unittest.TestCase):
    def test_dc_uses_real_feedback_and_separate_switch(self):
        import replay as r

        self.assertTrue(hasattr(r, "socket"), "missing candidate circuit")
        for mask, load in product(range(4), [1.3, 1.4, 1.5]):
            q = r.socket("11", mask, load)
            v = 0.600 + 6650 * (0.600 / 2550 + mask.bit_count() * 0.600 / 10010)
            self.assertAlmostEqual(q["out"], v, places=4)
            self.assertAlmostEqual(q["load_V"], v * load / (load + 0.070), places=4)
            self.assertAlmostEqual(q["rsock"] / 0.030, q["load_V"] / load, places=5)
            off = r.socket("10", mask, load)
            self.assertGreater(off["out"], 2.0)
            self.assertLess(off["load_V"], 0.001)
            self.assertLess(r.socket("01", mask, load)["load_V"], 0.001)
            self.assertGreater(r.socket("10", mask, load, weld=True)["load_V"], 2)
        self.assertAlmostEqual(
            r.socket("11", 1)["load_V"], r.socket("11", 2)["load_V"], places=6
        )
        with self.assertRaises(ValueError):
            r.socket("11", 4)

    def test_controller_against_both_graphs(self):
        import replay as r

        for version, action in product(("select", "mcu"), (LOW, MID, HIGH)):
            sim = r.Driver(version)
            for op in (0, UNLOCK, 0, action, PREHEAT):
                self.assertEqual(sim.sample(op)["pair"], "00")
            self.assertEqual(sim.sample(gate=True)["pair"], "00")
            self.assertEqual(sim.sample(gate=True)["pair"], "11")
            self.assertEqual(sim.sample(gate=True)["pair"], "11")
            stopped = sim.sample(CANCEL, gate=True)
            self.assertEqual((stopped["first"], stopped["pair"]), ("10", "00"))
            self.assertEqual(sim.sample(gate=True)["pair"], "00")
            sim.sample()
            sim.sample(gate=True)
            self.assertEqual(sim.sample(gate=True)["pair"], "11")
            self.assertEqual(sim.sample(gate=True, event="bus")["before"], "10")
            self.assertEqual(sim.cpu.state.mode, LOCKED)
            self.assertEqual(sim.sample(gate=True)["pair"], "00")

    def test_diagnostic_after_pulse_and_hard_fault(self):
        import replay as r

        for v, kind in product(
            ("mcu", "select"), ("stuck", "timeout", "overcurrent", "open")
        ):
            sim = r.Driver(v)
            sim.sample()
            sim.sample(UNLOCK)
            sim.sample()
            sim.sample(gate=True)
            bad = 3 if kind == "stuck" else None
            result = sim.sample(gate=True, forced=bad)
            self.assertEqual(result["pair"], "11")
            if bad:
                self.assertGreater(result["load_V"], 2.7)
            result = sim.sample(
                gate=True,
                forced=bad,
                event=kind if kind in r.EVENTS else None,
                load=1e9 if kind == "open" else 1.4,
            )
            self.assertEqual((sim.cpu.state.mode, result["pair"]), (SERVICE, "00"))

    def test_controller_cannot_fix_open_clamp_while_frozen(self):
        import replay as r

        g = r.Guard("mcu")
        g.edge(0, ALLOW)
        g.edge(1, ALLOW)
        g.edge(1, FIRE)
        self.assertEqual(g.edge(1, FIRE, "timeout", clamp_open=True), "11")
        self.assertEqual(g.edge(0, FIRE, clamp_open=True), "10")


class Limits(unittest.TestCase):
    def test_converter_error_budget_is_not_assumed(self):
        import limits as lim

        self.assertTrue(hasattr(lim, "sensitivity"))
        rows = lim.sensitivity()
        self.assertEqual([r["error_codes"] for r in rows], list(range(25)))
        self.assertFalse(any(r["false_match"] for r in rows))
        self.assertEqual(rows[4]["nuisance"], 0)
        self.assertGreater(rows[6]["nuisance"], 0)
        self.assertEqual(rows[24]["nuisance"], 67)

    def test_analog_screen(self):
        self.assertTrue(Path("limits.py").is_file(), "missing physical corner screen")
        import limits as lim

        rows = lim.sweep()
        self.assertEqual(len(rows), 4)
        for rec in rows:
            self.assertLess(rec["min_V"], rec["typ_V"])
            self.assertGreater(rec["max_V"], rec["typ_V"])
            self.assertEqual(rec["false_match"], 0)
            self.assertEqual(rec["classified"], rec["correct"] + rec["nuisance"])
        self.assertLess(rows[0]["max_V"], rows[1]["min_V"])
        self.assertLess(rows[1]["max_V"], rows[3]["min_V"])
        self.assertEqual(rows[1]["typ_V"], rows[2]["typ_V"])
        self.assertTrue(any(r["nuisance"] for r in rows))
        self.assertEqual(
            lim.thresholds(rows), [(2241, 2063), (2309, 2063), (2445, 2127)]
        )

    def test_logic_power_and_boot(self):
        import design as d
        import limits as lim

        candidate = lim.linear()
        self.assertEqual(set(d.candidate("select")) - set(candidate), {"C14", "L2"})
        self.assertEqual(candidate["U6"]["pins_by_number"], "aux 0 aux nc_ldo v33")
        self.assertEqual(d.cost(candidate)[0]["placements"], 59)
        results = lim.supplies()
        self.assertGreater(results["dropout_code"], results["low_run_code"])
        self.assertLess(results["regulated_code"], results["low_run_code"])
        self.assertEqual(results["mux_boot"], True)
        self.assertEqual(results["sys_only_boot"], False)

    def test_real_sag_indications(self):
        import limits as lim

        data = lim.supplies()
        self.assertEqual(data.get("pack_V"), 3.18)
        self.assertEqual(data["dropout_request"], FIRE)
        self.assertEqual(data["regulated_request"], OFF)
        self.assertGreater(data["shunt_code"], 26)
        self.assertGreater(data["lead_code"], 1200)


class FailureCases(unittest.TestCase):
    def test_frozen_and_sampled_cold_paths(self):
        import replay as r

        self.assertTrue(hasattr(r, "charging"), "no charge replay on the remapped U14")
        for fault in ("none", "CE-ground", "U12.14"):
            tr = r.charging(fault)
            self.assertEqual(tr["active"]["commands"], 6)
            self.assertLess(tr["active"]["cell_A"], -0.4)
            self.assertGreaterEqual(tr["sample"]["cell_A"], 0)
            self.assertGreaterEqual(tr["restore"]["cell_A"], 0)
            self.assertEqual(tr["restore"]["commands"], 0)
            if fault == "none":
                self.assertGreaterEqual(tr["cold"]["cell_A"], 0)
            else:
                self.assertLess(tr["cold"]["cell_A"], -0.4)
        self.assertLess(r.charging("CE-ground", early=True)["overlap"]["cell_A"], -0.4)
        self.assertEqual(r.charging("none", cold_start=True)["overlap"]["commands"], 0)
        for f in ("U12.13", "U10.13"):
            self.assertGreaterEqual(r.charging(f, trip=4700)["cold"]["cell_A"], 0)

    def test_want_gap_restarts_only_when_missed(self):
        import replay as r

        self.assertTrue(hasattr(r, "gap"))
        for v in ("select", "mcu"):
            for observed in (True, False):
                case = r.gap(v, observed)
                self.assertEqual(case["start"], "11")
                self.assertEqual(case["restored_V"] > 2, not observed and v == "mcu")
                if observed:
                    self.assertEqual(case["mode"], SERVICE)

    def test_competing_requests_cannot_extend_draw(self):
        import replay as r

        for version in ("select", "mcu"):
            sim = r.Driver(version)
            sim.sample()
            sim.sample(UNLOCK)
            sim.sample()
            sim.sample(gate=True)
            for i in range(300):
                self.assertEqual(sim.sample(999, gate=True)["pair"], "11")
            self.assertEqual(sim.sample(999, gate=True)["pair"], "00")
            self.assertEqual(sim.sample(0, gate=True)["pair"], "00")

    def test_same_corner_grid_on_predecessor(self):
        import limits as l

        self.assertTrue(hasattr(l, "legacy"), "missing comparable selector control")
        from design import old

        baseline = l.legacy()
        self.assertEqual(len(baseline), 4)
        for mask, r in enumerate(baseline):
            level = ("low", "middle", "middle", "high")[mask]
            self.assertEqual(r["classified"], l.sweep()[mask]["classified"])
            self.assertEqual(r["typ_V"], round(old.socket("11", level)["load_V"], 6))
            self.assertEqual(r["false_match"], 0)
        self.assertLess(baseline[0]["min_V"], 2.0)

    def test_all_raw_pack_codes_and_modes(self):
        import limits

        rows = limits.sweep()
        for key, (start, run) in enumerate(limits.thresholds(rows)):
            p = Policy()
            p.ready()
            p.tick(action=LOW + key)
            ceiling = max(i for i in range(4096) if limits.old.limits(i)[0] <= 4.20)
            for v in range(4096):
                p.state.mode = SELECT
                p.state.drives = ALLOW
                self.assertEqual(p.tick(pack=v, gate=1) == FIRE, start <= v <= ceiling)
                p.state.mode = DRAW
                p.state.remaining = 1
                p.state.drives = FIRE
                self.assertEqual(
                    p.tick(
                        pack=v,
                        gate=1,
                        window_n=0,
                        lead=[1280, 1570, 1750][key],
                        shunt=[55, 65, 75][key],
                    )
                    == FIRE,
                    run <= v <= ceiling,
                )
