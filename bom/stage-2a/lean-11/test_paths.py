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
