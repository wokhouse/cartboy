"""Exercise the same pin logic that the RISC-V build compiles, without devices."""

import ctypes as c
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STUDY = ROOT / "bom/stage-2a/feature-13"
sys.path.insert(0, str(STUDY))
from logic import Store

NAMES = ["pack", "cc1", "cc2", "bus", "ts", "shunt", "lead", "gate", "button", "valid"]
OUT = ["kill", "want", "pre", "arm", "feed", "ce", "a", "b", "red", "green", "blue"]


class Controls(unittest.TestCase):
    def setUp(self):
        p = Path(os.environ["POLICY"])
        self.assertTrue(p.is_file(), "missing controller")
        self.cpu = c.CDLL(str(p))
        self.cpu.restart(0)
        self.obs = dict.fromkeys(NAMES, 0)
        self.obs.update(pack=2240, ts=298, valid=1)
        self.e = Store()
        self.fits = json.loads((STUDY / "results.json").read_text())["dc"]
        self.tick(300)

    def tick(self, n=1, **kw):
        self.obs.update(kw)
        for _ in range(n):
            data = (c.c_uint16 * 10)(*(self.obs[k] for k in NAMES))
            out = self.cpu.step(data)
            b = {k: bool(out & (1 << i)) for i, k in enumerate(OUT)}
            self.assertFalse(
                (b["feed"] or b["ce"] or b["arm"]) and (b["want"] or not b["kill"])
            )
            self.assertFalse(b["ce"] and not b["feed"])
            self.assertFalse(b["want"] and b["kill"])
            self.assertEqual(out, self.cpu.writes(1))
            for phase in (0, 1):
                word = self.cpu.writes(phase)
                self.commands = self.e.tick(
                    gate=bool(self.obs["gate"]),
                    pre=bool(word & 4),
                    want=bool(word & 2),
                    kill=bool(word & 1),
                )
            self.w = b
        return self.commands

    def press(self, n):
        self.tick(n, button=1)
        self.tick(6, button=0)

    def unlock(self):
        self.press(190)
        self.tick(300)
        self.assertFalse(self.w["kill"])

    def output(self, k):
        q = self.fits[k]
        self.assertEqual(str(int(self.w["a"])) + str(int(self.w["b"])), q["code"])
        shunt = q["shunt_V"]
        lead = q["load_V"] + shunt * (1 + 0.020 / 0.030)
        self.tick(4, shunt=round(shunt * 4095 / 3.3), lead=round(lead * 4095 / 6.6))
        self.assertEqual(self.commands, "11")

    def test_levels(self):
        self.unlock()
        for i in range(3):
            if i:
                self.press(10)
                self.tick(330)
            self.assertEqual(self.tick(2, gate=1), "11")
            self.output(i)
            self.assertEqual(self.tick(gate=0), "00")
            self.tick(320, shunt=0, lead=0)

    def preheat(self):
        self.unlock()
        self.press(10)
        self.tick(10, button=1)
        self.tick(button=0)
        for _ in range(14):
            if self.w["want"]:
                break
            self.tick()
        self.assertTrue(self.w["pre"])
        self.output(0)

    def test_cancel(self):
        self.preheat()
        self.assertEqual(self.tick(button=1), "00")
        self.assertEqual(self.tick(320, shunt=0, lead=0), "00")

    def test_no_handoff(self):
        self.preheat()
        self.assertEqual(self.tick(gate=1), "00")
        self.assertEqual(self.tick(320, lead=0, shunt=0), "00")

    def test_expiry(self):
        self.preheat()
        self.assertEqual(self.tick(102), "00")
        self.assertEqual(self.tick(400, lead=0, shunt=0), "00")

    def test_boot_lock(self):
        self.assertEqual(self.tick(100, gate=1), "00")
        self.assertTrue(self.w["kill"])
        self.press(190)
        self.tick(350)
        self.assertTrue(self.w["kill"])

    def test_vetoes(self):
        for field, level in [("cc1", 320), ("cc2", 1200), ("bus", 2955), ("valid", 0)]:
            self.setUp()
            self.unlock()
            self.tick(2, gate=1)
            self.output(0)
            self.assertEqual(self.tick(**{field: level}), "00")
            self.tick(350, shunt=0, lead=0, **{field: int(field == "valid")})
            self.assertTrue(self.w["kill"])

    def test_fault_and_reboot(self):
        self.unlock()
        self.tick(2, gate=1)
        self.output(0)
        self.assertEqual(self.tick(3, lead=1840), "00")
        self.assertTrue(self.cpu.retained())
        self.cpu.restart(self.cpu.retained())
        self.tick(400, gate=0, lead=0, shunt=0)
        self.press(190)
        self.tick(350)
        self.assertTrue(self.w["kill"])
        self.assertEqual(self.tick(100, gate=1), "00")

    def test_reject_bad_source(self):
        for a, b in [(320, 0), (2000, 1050), (0, 0)]:
            self.setUp()
            self.tick(360, cc1=a, cc2=b, bus=2955)
            self.assertFalse(self.w["feed"] or self.w["ce"])

    def test_charge_both_ways(self):
        for a, b in [(1100, 0), (0, 2100)]:
            self.setUp()
            self.tick(cc1=a, cc2=b, bus=2955)
            for _ in range(320):
                self.tick()
                if self.w["feed"]:
                    break
            self.assertTrue(self.w["feed"])
            self.assertFalse(self.w["ce"])
            self.tick(10, ts=400)
            self.assertTrue(self.w["ce"])
            self.tick(ts=458)
            self.assertFalse(self.w["feed"] or self.w["arm"])
            self.tick(350, ts=298)
            self.assertFalse(self.w["feed"])

    def test_timeout_and_hold(self):
        self.unlock()
        self.tick(2, gate=1)
        self.output(0)
        self.assertEqual(self.tick(240), "00")
        self.tick(400, shunt=0, lead=0)
        self.assertEqual(self.commands, "00")

    def test_stale_time(self):
        self.unlock()
        self.tick(2, gate=1)
        self.output(0)
        self.cpu.late()
        self.tick()
        self.assertEqual(self.commands, "00")
        self.assertTrue(self.cpu.retained())

    def test_held_preheat_key_cannot_cross_an_interruption(self):
        self.unlock()
        self.press(10)
        self.tick(22, button=1)
        self.tick(1, gate=1)
        self.tick(20, button=0, gate=0)
        self.assertEqual(self.tick(300), "00")
        self.assertFalse(self.w["pre"])

    def test_reject_level_during_selection(self):
        self.unlock()
        self.assertEqual(self.tick(gate=1), "00")
        self.assertEqual(self.tick(gate=1, pack=1800), "00")
        self.assertEqual(self.tick(400, pack=2240), "00")
        self.tick(330, gate=0)
        self.assertEqual(self.tick(2, gate=1), "11")

    def test_single_press_across_lock_is_not_a_preheat(self):
        self.unlock()
        self.tick(12, button=1)
        self.tick(5, button=0)
        self.tick(200, button=1)
        self.tick(350, button=0)
        self.assertTrue(self.w["kill"])
        self.assertEqual(self.tick(3, gate=1), "00")

    def test_no_late_charge_after_source_ambiguity(self):
        self.tick(23, cc1=1100, bus=2955)
        self.assertTrue(self.w["feed"])
        self.tick(cc2=1100, ts=400)
        self.tick(100, cc2=0, ts=298)
        self.assertFalse(self.w["arm"] or self.w["feed"] or self.w["ce"])

    def test_disarm_precedes_falling_request_on_cancel(self):
        self.preheat()
        prior = self.w.copy()
        self.tick(button=1)
        self.assertTrue(self.w["kill"])
        self.assertFalse(self.w["want"])
        self.assertTrue(
            hasattr(self.cpu, "writes"), "no ordering for the two port updates"
        )
        self.assertEqual(
            self.cpu.writes(0),
            sum((1 << i) for i, k in enumerate(OUT) if prior[k] or k == "kill"),
        )
        self.assertEqual(
            self.cpu.writes(1), sum((1 << i) for i, k in enumerate(OUT) if self.w[k])
        )
