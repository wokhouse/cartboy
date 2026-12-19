"""Normal operation only. No hardware or real cartridge."""

import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Minimum(unittest.TestCase):
    def test_tables(self):
        import reports as report

        self.assertTrue(hasattr(report, "outputs"), "need reproducible report outputs")
        import json

        d = report.outputs()
        s = json.loads(d["results.json"])
        self.assertEqual(s["enabled"] + s["declined"], 270)
        self.assertEqual(s["enabled"], 231)
        self.assertEqual(s["placements"], 13)
        self.assertEqual(s["parts_per_board_USD"], "2.3003")
        self.assertLess(s["nominal_max_error_V"], 0.0002)
        self.assertTrue(s["rejected_trial_min_V"] > 3.30)
        self.assertEqual(len(d["power.csv"].splitlines()), 271)
        self.assertEqual(len(d["cartridge.csv"].splitlines()), 64)
        self.assertEqual(len(d["source.csv"].splitlines()), 811)

    def test_input_sag(self):
        import study as m

        self.assertTrue(
            hasattr(m, "source_grid"), "open pack voltage is not loaded pack voltage"
        )
        q = m.source_grid()
        self.assertEqual(len(q), len(m.PACK) * len(m.LOADS) * len(m.BITS) * 3)
        for x in q:
            self.assertAlmostEqual(
                x["open_V"] - x["input_A"] * x["source_ohms"], x["loaded_V"]
            )
            self.assertAlmostEqual(x["input_A"] * x["loaded_V"] * 0.90, x["output_W"])
            self.assertEqual(
                bool(x["admit"]), m.choose(x["loaded_V"], x["level"]) is not None
            )
        choice = {
            (p["source_ohms"], p["open_V"]): p["admit"]
            for p in q
            if p["level"] == "high" and p["ohms"] == 1.4
        }
        self.assertEqual(choice[0, 3.4], 1)
        self.assertEqual(choice[0.1, 3.4], 0)
        self.assertEqual(choice[0.1, 3.7], 1)

    def test_placements(self):
        self.assertTrue(
            (ROOT / "parts.csv").exists(),
            "need exact simulated parts and catalog evidence",
        )
        import reports as r

        inv, quotes = r.parts()
        self.assertEqual(len(inv), 13)
        self.assertEqual(len(quotes), 10)
        self.assertEqual(sum(int(x["qty5"]) for x in quotes), 65)
        self.assertTrue(all(int(x["stock"]) >= int(x["qty5"]) for x in quotes))
        swapped = {x["ref"]: x for x in inv}
        a, b = swapped["R1"], swapped["R4"]
        for field in ("code", "mpn", "rating"):
            a[field], b[field] = b[field], a[field]
        with self.assertRaises(ValueError, msg="wrong-but-stocked feedback set"):
            r.check_parts(inv)
        inv, _ = r.parts()
        for bad in (
            inv[:-1],
            inv + [inv[-1]],
            [{**x, "mpn": "generic"} if x["ref"] == "R3" else x for x in inv],
        ):
            with self.assertRaises(ValueError):
                r.check_parts(bad)
        self.assertLess(sum(x["consumed_USD"] for x in quotes) / 5, 3)

    def test_extremes(self):
        import simulate as sim
        import study as m

        self.assertTrue(
            hasattr(sim, "extremes"), "check both margin edges with ngspice"
        )
        rows = sim.execute()["corners"]
        self.assertEqual(len(rows), 18)
        for row in rows:
            k = row["level"]
            b = m.conditions(k)
            self.assertTrue(b.min_w - 0.001 <= row["watts"] <= b.max_w + 0.001)
            self.assertAlmostEqual(row["volts"], row["expected"], delta=0.00025)
            self.assertAlmostEqual(row["volts"] ** 2 / row["ohms"], row["watts"])
        for k in m.BITS:
            pw = [row["watts"] for row in rows if row["level"] == k]
            self.assertAlmostEqual(min(pw), m.conditions(k).min_w, delta=0.001)
            self.assertAlmostEqual(max(pw), m.conditions(k).max_w, delta=0.001)

    def test_executable_circuit(self):
        import study as m

        self.assertTrue((ROOT / "power.cir").exists(), "missing simulated circuit")
        import simulate as sim

        # exercise the real shared library in a separate interpreter
        report = sim.execute()
        self.assertEqual(len(report["dc"]), len(m.sweep()))
        for actual, row in zip(report["dc"], m.sweep(), strict=True):
            self.assertAlmostEqual(actual, row["load_V"], delta=0.0002)
        for trace in report["transient"]:
            self.assertLess(trace["before"], 0.001)
            self.assertGreater(trace["on"], 2)
            self.assertAlmostEqual(
                trace["on"],
                m.load(m.bus(trace["level"]), 1.4, 0.020).volts,
                delta=0.004,
            )
            self.assertLess(trace["after"], 0.001)
        self.assertEqual({v["level"] for v in report["transient"]}, set(m.BITS))
        self.assertTrue(
            0 < report["clipped_V"] < m.load(m.bus("high"), 1.4, 0.02).volts - 0.1
        )

    def test_supported_grid(self):
        import study as m

        self.assertTrue(
            hasattr(m, "sweep"), "need a complete battery by level by load sweep"
        )
        rows = m.sweep()
        self.assertEqual(len({(x["pack_V"], x["ohms"], x["level"]) for x in rows}), 270)
        levels = {}
        for x in rows:
            k = x["level"]
            v = x["pack_V"]
            r = x["ohms"]
            expected = v >= {"low": 2.75, "middle": 2.85, "high": 3.30}[k]
            self.assertEqual(x["enable"], int(expected))
            self.assertAlmostEqual(x["load_W"], x["load_A"] ** 2 * r)
            if expected:
                first = levels.setdefault((k, r), x["load_W"])
                self.assertEqual(x["load_W"], first)
                self.assertTrue(x["reserve_V"] > 0)
            else:
                self.assertEqual(x["load_W"], 0)
                self.assertGreater(x["if_forced_V"], 0)
        self.assertEqual(m.choose(3.30, "high"), "00")
        for level, v in [
            ("unused", 4.0),
            ("high", 3.25),
            ("middle", 2.8),
            ("low", 2.74),
            ("low", 4.21),
        ]:
            self.assertIsNone(m.choose(v, level))

    def test_all_three_at_loaded_floor(self):
        import study as m

        self.assertLessEqual(
            m.conditions("high").min_pack, 3.30, "first trial loses high at 3.30 V"
        )
        self.assertGreaterEqual(m.conditions("low").min_v, 2.0)
        for level in m.BITS:
            bounds = m.conditions(level)
            nominal = m.load(m.bus(level), 1.4, m.NOM_PATH)
            self.assertTrue(
                bounds.min_v >= nominal.volts * 0.95
                and bounds.max_v <= nominal.volts * 1.05
            )
            self.assertLess(bounds.peak_a * 1.3, 5.1)

    def test_selected_voltage(self):
        import study as m

        self.assertTrue(hasattr(m, "bus"), "need the actual feedback chain")
        parallel = 1 / (1 / 2000 + 1 / 12)
        for n, level in enumerate(("low", "middle", "high")):
            self.assertAlmostEqual(
                m.bus(level, parts=m.FIRST),
                0.6 * (1 + (6810 + 2000 * n + (2 - n) * parallel) / 2550),
            )
            self.assertAlmostEqual(
                m.bus(level),
                0.6 * (1 + (6490 + 1780 * n + (2 - n) * 1780 * 12 / 1792) / 2550),
            )
        self.assertEqual(m.BITS, {"low": "11", "middle": "01", "high": "00"})
        with self.assertRaises(ValueError):
            m.bus("unknown")
        self.assertAlmostEqual(
            m.conditions("high").min_pack,
            m.bus("high", "max") + 0.09 * (m.bus("high", "max") / 1.3 + 0.00025) + 0.03,
        )
        self.assertLessEqual(m.conditions("low").min_pack, 2.75)
        self.assertLessEqual(m.conditions("middle").min_pack, 3.30)
        self.assertTrue(3.3 < m.conditions("high", parts=m.FIRST).min_pack < 3.6)
        self.assertGreater(m.conditions("middle").min_w, m.conditions("low").max_w)
        self.assertGreater(m.conditions("high").min_w, m.conditions("middle").max_w)
        self.assertLess(m.conditions("high", 0.10).min_w, m.conditions("middle").max_w)

    def test_reference(self):
        self.assertTrue(
            (ROOT / "study.py").exists(), "the executable load model is missing"
        )
        import study as m

        self.assertEqual(m.LOADS, (1.3, 1.4, 1.5))
        self.assertEqual(m.RANGE, (2, 4))
        self.assertEqual(len(m.envelope()), 63)
        self.assertAlmostEqual(m.load(2.8, 1.4).amps, 2)
        self.assertAlmostEqual(m.load(2.8, 1.4).watts, 5.6)
        self.assertAlmostEqual(m.load(2.8, 1.4, 0.1).watts, (2.8 / 1.5) ** 2 * 1.4)
        self.assertEqual(m.load(0, 1.4).watts, 0)
        for v in m.envelope():
            self.assertAlmostEqual(v["watts"], v["amps"] * v["volts"])
        self.assertAlmostEqual(min(v["watts"] for v in m.envelope()), 4 / 1.5)
        self.assertAlmostEqual(max(v["watts"] for v in m.envelope()), 16 / 1.3)
        for r in (0, -0.1, float("nan"), math.inf):
            with self.assertRaises(ValueError):
                m.load(3, r)
