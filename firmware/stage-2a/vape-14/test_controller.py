"""Drive the actual C decision step with U3 inputs and the new settled divider values."""

import csv
import ctypes as c
import json
import os
import unittest
from pathlib import Path

BOM = Path(__file__).resolve().parents[3] / "bom/stage-2a/vape-14"
FIXTURES = json.loads((BOM / "results.json").read_text())["ngspice"]["paths"]
SAMPLES = ("pack_adc", "cc1_adc", "cc2_adc", "bus_adc", "ts_adc")


def bit(n):
    return 1 << (n - 1)


A, B, HEAT, CE, SENSE = map(bit, [23, 22, 24, 21, 27])
RGB = bit(12) | bit(18) | bit(19)


class Controller(unittest.TestCase):
    def setUp(self):
        self.assertTrue(
            Path(__file__).with_name("controller.c").is_file(), "missing 36-site logic"
        )
        self.lib = c.CDLL(os.environ["POLICY"])
        self.lib.tick.argtypes = [c.POINTER(c.c_uint16)]
        self.lib.tick.restype = self.lib.boot.restype = c.c_uint32
        self.assertEqual(self.lib.boot(), SENSE)
        self.last = SENSE

    def run_frames(self, n=1, source="rest", gate=0, button=0, **changes):
        data = (
            FIXTURES[source]["adc_counts"]
            | {
                "gate": gate,
                "button": button,
                "pg": 1,
                "stat1": 1,
                "stat2": 1,
                "valid": 1,
            }
            | changes
        )
        z = (c.c_uint16 * 11)(
            *(
                data[k]
                for k in SAMPLES + ("gate", "button", "pg", "stat1", "stat2", "valid")
            )
        )
        for _ in range(n):
            val = self.lib.tick(z)
            self.assertNotEqual(val & SENSE, 0)
            self.assertFalse(val & CE and val & HEAT)
            self.assertFalse(val & ~(SENSE | RGB | CE | HEAT | A | B))
            if (self.last | val) & HEAT:
                self.assertEqual(self.last & (A | B), val & (A | B))
            self.last = val
        return self.last

    def press(self, n):
        self.assertFalse(self.run_frames(n, button=1) & HEAT)
        return self.run_frames()

    def unlock(self):
        self.run_frames(25)
        self.press(165)
        self.run_frames(30)

    def preheat(self):
        self.press(9)
        self.run_frames(10)
        self.press(9)
        self.run_frames(3)
        self.assertEqual(self.last & (A | B | HEAT), A | B | HEAT)

    def test_map(self):
        with (BOM / "terminals.csv").open() as f:
            m = {int(q["pin"]): q["net"] for q in csv.DictReader(f) if q["ref"] == "U3"}
        self.assertEqual(
            [m[i] for i in (9, 10, 11, 13, 15)], [f"/{n}" for n in SAMPLES]
        )
        self.assertEqual(
            [m[i] for i in (23, 22, 24, 21, 27, 12, 18, 19)],
            ["/a", "/b", "/pulse", "/ce_gate", "/sample", "/red", "/green", "/blue"],
        )

    def test_release_and_levels(self):
        self.assertFalse(self.run_frames(10, gate=1) & HEAT)
        self.unlock()
        for preset in (A | B, A, 0):
            self.assertEqual(self.run_frames(gate=1) & (A | B | HEAT), preset)
            self.assertEqual(self.run_frames(4, gate=1) & (A | B | HEAT), preset | HEAT)
            self.assertFalse(self.run_frames() & HEAT)
            self.run_frames(25)
            self.press(9)
            self.run_frames(100)

    def test_lock_and_expiry(self):
        self.unlock()
        frames = [self.run_frames(gate=1) for _ in range(400)]
        self.assertEqual(
            [i for i, x in enumerate(frames) if x & HEAT], list(range(1, 201))
        )
        self.run_frames(25)
        self.press(165)
        self.run_frames(25)
        self.assertFalse(self.run_frames(4, gate=1) & HEAT)

    def test_preheat_and_cancel(self):
        self.unlock()
        self.press(9)
        self.run_frames(100)
        self.preheat()
        self.assertFalse(self.run_frames(button=1) & HEAT)
        self.run_frames(25)
        self.preheat()
        self.assertFalse(self.run_frames(gate=1) & HEAT)
        self.assertFalse(self.run_frames(10, gate=1) & HEAT)
        self.run_frames(25)
        self.preheat()
        self.assertFalse(self.run_frames(100) & HEAT)

    def test_usb_both_ways(self):
        for src in ("cc1", "cc2", "default"):
            self.unlock()
            self.assertTrue(self.run_frames(5, gate=1) & HEAT)
            self.assertFalse(self.run_frames(source=src, gate=1) & (HEAT | CE))
            self.assertEqual(bool(self.run_frames(23, src) & CE), src != "default")
            self.assertFalse(self.run_frames(2, src, ts_adc=219) & (HEAT | CE))
            self.run_frames(32)
            self.assertFalse(self.run_frames(4, gate=1) & HEAT)

    def test_inputs_separate(self):
        for field in ("cc1_adc", "cc2_adc", "bus_adc"):
            self.unlock()
            self.preheat()
            self.assertFalse(self.run_frames(**{field: 301}) & (HEAT | CE))
            self.run_frames(30)

    def test_decline(self):
        self.unlock()
        self.assertFalse(self.run_frames(3, gate=1, pack_adc=865) & HEAT)
        # Recovery alone must not unlock the board.
        self.run_frames(25)
        self.assertFalse(self.run_frames(4, gate=1) & HEAT)
        self.unlock()
        self.assertTrue(self.run_frames(4, gate=1) & HEAT)
        self.assertFalse(self.run_frames(gate=1, pg=0) & HEAT)
        self.assertFalse(self.run_frames(30, "cc1", valid=0) & CE)
