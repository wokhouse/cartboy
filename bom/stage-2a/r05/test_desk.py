"""r05 desk checks. These tests do not authorize hardware."""

import sys
import unittest
from dataclasses import replace
from itertools import product
from pathlib import Path

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent / "r04"))
import power as r04

sys.path.insert(0, str(P.parent / "r03"))
import study as r03

sys.path.insert(0, str(P))


class Supply(unittest.TestCase):
    def test_boot_before_permission(self):
        self.assertLess(r04.budget()["return_mV"]["3.6"], 0)
        self.assertTrue((P / "desk.py").is_file(), "missing isolated power model")
        import desk as d

        self.assertFalse(d.start(2.95, 0)["boots"])
        for v in (3.30, 3.60, 4.10):
            b = d.start(v, 0)
            self.assertEqual(b["route"], "SYS")
            self.assertGreater(b["start_V"], 0)
            self.assertGreater(b["release_mV"], 0)
            self.assertFalse(b["charge"] or b["load"])
        for v in (0, 2.95, 3.30, 3.60, 4.10):
            b = d.start(v, 4.75)
            self.assertEqual(b["route"], "bypass")
            self.assertGreater(b["start_V"], 0)
            self.assertLess(b["cold_mA"], 500)
            self.assertFalse(b["charge"] or b["load"])
        self.assertFalse(d.start(0, 0)["boots"])
        self.assertFalse(d.start(0, 4.75, through_feed=True)["boots"])
        self.assertFalse(d.start(3.60, 0, path_drop=1.7)["boots"])
        self.assertFalse(d.start(0, 4.75, cold_load=600)["boots"])
        self.assertFalse(d.start(3.6, 0, extra_droop=0.09)["boots"])


class Restart(unittest.TestCase):
    def test_clock_must_not_reopen_both_feeds(self):
        import desk as d

        self.assertEqual(r04.chain("A", "B", "clock_glitch")["back"], "11")
        self.assertTrue(hasattr(d, "challenge"), "missing split-strobe replay")
        for mode, lost, bad in product(
            ("charge", "draw", "preheat"), ("A", "B", "AB"), ("", "A", "B")
        ):
            t = d.challenge(mode, lost, bad)
            self.assertEqual(t["start"], "11")
            self.assertEqual(t["loss"], "00")
            self.assertEqual(t["return"], "00")
            self.assertEqual(t["pulse"], {"": "00", "A": "10", "B": "01"}[bad])
            self.assertEqual(t["fresh"], "11")
            self.assertFalse(t["restart"])
        for side in "AB":
            self.assertTrue(
                d.challenge("charge", side, "A", fault="coupled")["restart"]
            )
            self.assertTrue(d.challenge("charge", side, "AB")["restart"])
            self.assertFalse(
                d.challenge("charge", side, side, fault="miss" + side)["restart"]
            )
            self.assertFalse(
                d.challenge("charge", side, "", fault="weld" + side)["restart"]
            )
        self.assertTrue(d.challenge("charge", "A", "", fault="missBoth")["restart"])
        self.assertTrue(d.challenge("charge", "A", "", fault="wire")["restart"])

    def test_full_vetoes_and_held_clocks(self):
        import desk as d

        self.assertTrue(hasattr(d, "veto_cases"), "missing actual clear equations")
        rows = d.veto_cases()
        self.assertEqual({r["mode"] for r in rows}, {"charge", "draw", "preheat"})
        for r in rows:
            self.assertEqual(r["start"], "11")
            self.assertNotEqual(r["loss"], "11", r)
            self.assertEqual(r["return"], r["loss"], r)
            self.assertNotEqual(r["pulse"], "11", r)
            self.assertEqual(r["fresh"], "11", r)
        for cause in ("therm", "reset", "class_ok", "cc", "input_ok"):
            self.assertTrue(
                any(r["cause"] == cause and r["mode"] == "charge" for r in rows)
            )
        for cause in ("timer", "over", "vacant", "match", "current", "pg"):
            self.assertTrue(
                any(r["cause"] == cause and r["mode"] == "preheat" for r in rows)
            )

    def test_no_cross_start_and_no_wait_for_shared_watch(self):
        import desk as d

        self.assertTrue(hasattr(d, "Actuator"), "missing physical command state")
        for mode in ("charge", "draw", "preheat"):
            a = d.Actuator(spend=False)
            sources = d.Input(reg=mode != "charge")
            self.assertEqual(a.step(sources)[mode], "00")
            self.assertEqual(a.step(replace(sources, strobes="A"))[mode], "10")
            self.assertEqual(a.step(replace(sources, strobes="AB"))[mode], "11")
            new = replace(sources, reg=not sources.reg, strobes="AB")
            z = a.step(new)
            self.assertEqual((z["charge"], z["draw"]), ("00", "00"))
            self.assertEqual(a.step(sources)[mode], "00")
        for k in ("A", "B"):
            self.assertNotEqual(
                d.challenge("draw", "A", cause="timer", fault="miss" + k)["return"],
                "11",
            )
        self.assertEqual(
            d.challenge("draw", "A", cause="timer", fault="missBoth")["return"], "11"
        )


class Spend(unittest.TestCase):
    def test_one_release_followed_by_both_clocks(self):
        import desk as d

        self.assertTrue(
            hasattr(d.Actuator, "spend"), "split alone fails when both clocks repeat"
        )
        for mode, lost in product(d.MODES, ("A", "B")):
            self.assertFalse(d.challenge(mode, lost, "AB", spend=True)["restart"])
            self.assertFalse(
                d.challenge(mode, lost, "A", fault="coupled", spend=True)["restart"]
            )
            self.assertTrue(d.challenge(mode, lost, "AB", spend=False)["restart"])
            self.assertTrue(
                d.challenge(mode, lost, "AB", fault="token", spend=True)["restart"]
            )
            self.assertEqual(d.challenge(mode, lost, "AB", spend=True)["fresh"], "11")
        self.assertFalse(d.challenge("charge", "AB", "AB", spend=True)["restart"])

    def test_loss_of_source_never_rearms_on_clock_noise(self):
        import desk as d

        self.assertTrue(hasattr(d.Actuator, "spend"))
        for mode in d.MODES:
            for cause in (
                ("reset", "therm", "input_ok", "cc")
                if mode == "charge"
                else ("reset", "therm", "timer", "over", "match")
            ):
                self.assertEqual(
                    d.challenge(mode, bad="AB", cause=cause, spend=True)["pulse"], "00"
                )

    def test_no_manufactured_powerup_credit(self):
        import desk as d

        self.assertTrue(hasattr(d.Actuator, "spend"))
        a = d.Actuator(spend=True)
        self.assertEqual(a.step(d.Input(requests="A"))["charge"], "00")
        self.assertEqual(a.step(d.Input(strobes="AB"))["charge"], "00")
        self.assertEqual(a.step(d.Input(requests=""))["charge"], "00")
        self.assertEqual(a.step(d.Input(strobes="AB"))["charge"], "00")
        a.step(d.Input(requests="", strobes="AB", probe=True))
        a.step(d.Input(requests="", probe=True))
        a.step(d.Input())
        self.assertEqual(a.step(d.Input(strobes="AB"))["charge"], "11")
        self.assertEqual(a.step(d.Input(strobes=""))["charge"], "11")
        self.assertEqual(a.step(d.Input(strobes="AB"))["charge"], "00")


class Output(unittest.TestCase):
    def test_capacitor_and_sustained_feed(self):
        import desk as d

        self.assertTrue(hasattr(d, "short"), "unbounded r03 terminal discharge")
        base = r03.transients()
        self.assertEqual(len(base), 324)
        self.assertTrue(all(r["exceeds_linear_sense"] for r in base))
        # Compare every bank point against a stiff source held at its initial voltage.
        for row in base:
            t = d.short(row["v"], row["c_uF"])
            self.assertLess(t["peak_A"], 8)
            self.assertLess(t["sense_mV"], 250)
            self.assertTrue(t["bounded"])
            self.assertGreater(t["stored_uJ"], 0)
        self.assertFalse(d.short(delay=5)["bounded"])
        self.assertFalse(d.short(lx=0)["bounded"])
        self.assertFalse(d.short(lx=1.5)["bounded"])
        self.assertFalse(d.short(rgate=220)["gate_fits"])
        self.assertFalse(d.short(rgate=68)["resistor_fits"])
        self.assertGreater(d.short()["tail_uJ"], 0)
        self.assertGreater(d.short()["peak_A"], 6)
        self.assertLess(d.short()["tgate_us"], 2)
        self.assertLess(d.short()["release_bound_us"], 30)

    def test_level_code_and_headroom(self):
        import desk as d

        self.assertTrue(hasattr(d, "screen"), "missing independent delivered bands")
        rows = d.screen()
        self.assertEqual(len(rows), 36)
        self.assertEqual(sum(r["ok"] for r in rows), 18)
        for r in rows:
            self.assertEqual(
                r["ok"],
                r["code"] in ("00", "01", "11")
                and r["pack"]
                >= dict(zip(("00", "01", "11"), (3.3, 3.6, 4.1)))[r["code"]],
                r,
            )
            if r["ok"]:
                self.assertGreater(r["class_margin_mV"], 0)
                self.assertGreater(r["measurement_margin_mV"], 0)
                self.assertLess(r["current_max_A"], d.short()["trip_min_A"])
        for a, b in product(d.LEVELS, repeat=2):
            p = next(x for x in rows if x["code"] == b and x["pack"] == 4.1)
            for v in (p["positive_min"], p["positive_max"]):
                self.assertEqual(d.match(a, v), a == b)
                self.assertFalse(d.match("10", v))
        self.assertFalse(d.match("00", 0))
        self.assertFalse(d.match("11", 4.2))
        self.assertFalse(d.match("00", float("nan")))
        self.assertLess(min(x["class_margin_mV"] for x in d.screen(ref_error=0.02)), 0)
        self.assertLess(sum(x["ok"] for x in d.screen(down_hi=0.14)), 18)

    def test_thermal_and_source(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "analogue"), "missing continuous comparator thresholds"
        )
        x = d.analogue()
        self.assertGreater(x["cold_range"][0], 10)
        self.assertLess(x["hot_range"][1], 45)
        self.assertLess(x["cold_range"][1], 25)
        self.assertGreater(x["hot_range"][0], 25)
        self.assertGreater(x["cc_V"][0], 0.66)
        self.assertLess(x["cc_V"][1], 0.78)
        self.assertLess(x["uv_V"][1], 4.65)
        self.assertGreater(x["ov_V"][0], 5.05)
        self.assertLess(x["ov_V"][1], 5.5)
        self.assertLess(d.analogue(error=0.15)["cold_range"][0], 10)
        self.assertGreater(x["charge_headroom_mV"], 0)
        self.assertLess(x["active_mA"], 850)


class Timing(unittest.TestCase):
    def test_incompatible_choke_and_grace(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "grace"), "need a timing intersection, not two separate checks"
        )
        self.assertLess(d.grace(6.8)["rise_margin_us"], 0)
        self.assertFalse(d.short(lx=4.7 * 0.8 * 0.8, ref=False)["bounded"])
        self.assertLess(d.grace(4.7, drive_lo=3.03)["abort_margin_us"], 0)
        g = d.grace(4.7)
        self.assertGreater(g["rise_margin_us"], 0)
        self.assertGreater(g["abort_margin_us"], 0)
        self.assertGreater(g["min_sense_margin_mV"], 0)
        self.assertGreater(
            d.short()["trip_min_A"], max(x["current_max_A"] for x in d.screen())
        )
        self.assertLess(d.short()["full_overdrive_A"], 4.8)
        self.assertGreater(d.short()["peak_A"], 7)
        self.assertFalse(d.short(delay=3)["bounded"])

    def test_no_clock_after_halt(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "history"), "require time-ordered raw inputs and actual clears"
        )
        for mode, cause in product(
            ("draw", "preheat"),
            (
                "done",
                "lost_contact",
                "wrong",
                "short",
                "timeout",
                "occupied",
                "hot",
                "cancel",
                "transfer",
                "clock",
                "brownout",
            ),
        ):
            r = d.history(mode, cause)
            self.assertEqual(r["probe"], "11", r)
            self.assertEqual(r["run"], "00" if cause == "lost_contact" else "11", r)
            self.assertEqual(r["joint_after_stop"], False, r)
            self.assertFalse(r["replayed"], r)
            self.assertEqual(r["fresh_after_clear"], "11", r)
            if cause == "timeout":
                self.assertEqual(r["reason"], "hard")
            if cause in ("short", "wrong", "hot", "brownout"):
                self.assertEqual(r["reboot"], "service")
                self.assertFalse(r["held"] or r["remote"])
        self.assertEqual(d.history("charge", "loss")["ce_on"], 0)
        self.assertEqual(d.history("charge", "loss")["ce_off"], 1)
        self.assertFalse(d.history("charge", "loss")["replayed"])
        self.assertTrue(
            d.history("draw", "timeout", timers_lost="AB")["joint_after_stop"]
        )
        for k in "AB":
            self.assertFalse(
                d.history("draw", "timeout", timers_lost=k)["joint_after_stop"]
            )
        self.assertTrue(
            d.history("draw", "wrong", mask_failed=True)["joint_after_stop"]
        )


class Ratio(unittest.TestCase):
    def test_grace_does_not_assume_a_full_swing_Q(self):
        import desk as d

        self.assertTrue(hasattr(d, "blank"), "missing ratiometric release")
        self.assertLess(d.grace(drive_lo=3.03)["abort_margin_us"], 0)
        g = d.blank()
        self.assertGreater(g["rise_margin_us"], 0)
        self.assertGreater(g["abort_margin_us"], 0)
        self.assertLess(g["start_V"], 0.50)
        self.assertLess(d.blank(initial=1)["rise_margin_us"], 0)
        self.assertLess(d.blank(lx=6.8)["rise_margin_us"], 0)
        self.assertLess(d.blank(cerr=0.20)["abort_margin_us"], 0)


class FaultEnergy(unittest.TestCase):
    def test_undriven_bank_and_hard_feed_are_distinct(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "discharge"),
            "need an actual energy balance with a nonzero initial current",
        )
        for v, c, l, r, i, f in product(
            (2.7, 3.42, 4.2),
            (10, 24),
            (3.008, 5.64),
            (0.0294, 0.0794),
            (0, 2.5),
            (0, 6.4, 10),
        ):
            a = d.discharge(v, c, l, r, i, f)
            self.assertGreaterEqual(a["peak_A"], i)
            self.assertLessEqual(a["peak_A"], d.short(v, c, lx=l)["peak_A"] + 1e-6)
            self.assertAlmostEqual(
                a["delivered_uJ"] + a["caught_uJ"] + a["remaining_uJ"],
                a["start_uJ"] + a["fed_uJ"],
                places=6,
            )
            self.assertGreaterEqual(a["delivered_uJ"], -1e-6)
            if f == 0:
                self.assertEqual(a["fed_uJ"], 0)
            else:
                self.assertTrue(a["detected"])
        self.assertFalse(d.discharge(2.7, 10, 5.64, 0.0794, 0, 0)["detected"])
        self.assertGreater(
            d.discharge(4.2, 24, 3.008, 0.0294, 0, 10, bypass=True)["peak_A"], 10
        )

    def test_unused_authorization_control(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "unused"), "need the old unused-token counterexample"
        )
        for mode in ("draw", "preheat", "charge"):
            self.assertEqual(d.unused(mode, True), "00")
            self.assertEqual(d.unused(mode, False), "11")


class Extra(unittest.TestCase):
    def test_timing_release_and_overdrive(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "timing_grid"),
            "missing r04 replay with explicit clock separation",
        )
        trials = d.timing_grid(r04.elapsed())
        self.assertEqual(len(trials), 192)
        for row in trials:
            self.assertEqual(row["old_edge"], "11")
            self.assertNotEqual(row["new_edge"], "11")
            self.assertEqual(row["fresh"], "11")
        self.assertTrue(d.release(5)["received"])
        self.assertFalse(d.release(0.005)["received"])
        self.assertFalse(d.release(1, skew=1.1)["received"])
        self.assertTrue(d.pulse_at(0, 15, 30, 60))
        self.assertFalse(d.pulse_at(0, 15, 16, 60))

    def test_source_drop_with_one_observer_stuck(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "grant"), "missing actual CC observations and load contract"
        )
        self.assertTrue(d.grant(0.95, 0, 0, 1, 4.91))
        self.assertTrue(d.grant(0, 1.56, 0, 0, 4.91))
        self.assertFalse(d.grant(0.42, 0, 0, 1, 4.91))
        self.assertFalse(d.grant(0.95, 0, 1, 1, 4.91))
        self.assertFalse(d.grant(0.95, 0, 0, 0, 4.91))
        self.assertFalse(d.grant(0.95, 0.95, 0, 1, 4.91))
        self.assertFalse(d.grant(0.95, 0, 0, 1, 5.4))
        self.assertFalse(d.grant(0.95, 0, 0, 1, 4.91, fresh=False))


class Independence(unittest.TestCase):
    def test_current_disagreement_clears_both(self):
        import desk as d

        for lost in ("A", "B"):
            r = d.challenge("preheat", lost, cause="current", spend=True)
            self.assertEqual(r["loss"], "00")

    def test_claims_do_not_hide_common_driver_or_bypass(self):
        import desk as d

        self.assertTrue(hasattr(d, "counterexamples"), "missing control mutations")
        r = d.counterexamples()
        self.assertEqual(r["fault_before_first_clock"], "00")
        self.assertEqual(r["unused_survives_without_clear"], "11")
        self.assertEqual(r["mcu_replays_all_idle_and_drive_pins"], "11")
        self.assertEqual(r["masked_wrong_output"], "11")
        self.assertEqual(r["coupled_missed_release"], "11")
        self.assertEqual(r["single_timer_lost"], "00")
        self.assertEqual(r["both_timers_stuck"], "11")
        self.assertGreater(r["bypassed_choke_A"], 100)


class PackageCuts(unittest.TestCase):
    def test_two_half_timers_do_not_count_as_two_packages(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "package_cut"),
            "old arrangement lets one chip defeat both halves",
        )
        for mode in ("draw", "preheat"):
            for fault in ("Ut", "Uc", "Ublank", "Uor"):
                self.assertEqual(d.package_cut(mode, fault, split=False)["stop"], "11")
            for fault in ("Ut", "Utp", "Uc", "Uqual", "Ublank", "Ubus", "Uor", "Ustay"):
                row = d.package_cut(mode, fault, split=True)
                self.assertEqual(row["start"], "11")
                self.assertNotEqual(row["stop"], "11", row)
                self.assertNotEqual(row["held"], "11", row)
                self.assertEqual(row["new"], "11", row)
            self.assertEqual(d.package_cut(mode, "Uvalid", split=True)["stop"], "11")


class Vote(unittest.TestCase):
    def test_no_single_shared_valid_output_overrides_class(self):
        import desk as d

        self.assertTrue(
            hasattr(d, "check_package"),
            "require final pin comparison across all four outputs",
        )
        for mode in ("draw", "preheat"):
            for k in (
                "Ut",
                "Utp",
                "Uqual",
                "Uvalid",
                "Uor",
                "Ustay",
                "Ublank",
                "Ubus",
                "Uc",
            ):
                x = d.check_package(mode, k)
                self.assertNotEqual(x["stop"], "11", x)
                self.assertNotEqual(x["probe_idle"], "11", x)
                self.assertEqual(x["new"], "11")
            self.assertEqual(d.check_package(mode, "Umatch")["stop"], "11")
            self.assertEqual(
                d.check_package(mode, "Uvalid", cause="loss_of_current")["stop"], "11"
            )
