import csv
import os
import unittest
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent


def inventory():
    with Path(os.environ.get("INVENTORY", HERE / "parts.csv")).open(newline="") as f:
        return list(csv.DictReader(f, strict=True))


class Features(unittest.TestCase):
    def setUp(self):
        rows = inventory()
        self.n = n = {v["ref"]: v["pins_by_number"].split() for v in rows}
        self.assertEqual(len(rows), len(n))
        self.assertTrue(all(v["qty"] == "1" and all(v.values()) for v in rows))

    def test_preheat_and_draw(self):
        n = self.n
        self.assertEqual(n["U3"][1], "pre")
        self.assertEqual(n["U9"], ["gate", "pre", "0", "event", "v33"])
        self.assertEqual(n["U4"][1], n["U3"][19])
        self.assertEqual(n["U8"][2], "event")
        self.assertEqual(n["U11"][7:9], ["event"] * 2)
        self.assertEqual(n["U8"][10], n["U3"][16])
        self.assertEqual(n["U7"][2], "window")
        self.assertEqual(n["U1"][5], n["U7"][6])
        self.assertEqual(n["U3"][24:26], ["tx", "rx"])
        self.assertEqual(n["U3"][4], n["SW1"][0])
        self.assertEqual(n["RN10"][2:6], ["pre", "chg_arm", "0", "0"])

    def test_charge_without_circular_startup(self):
        n = self.n
        self.assertEqual(n["U5"][9], "vinchg")
        self.assertEqual(n["U14"][0], "usb")
        self.assertEqual(n["U14"][5], n["U5"][9])
        self.assertEqual(n["U6"][4], n["U13"][1])
        self.assertEqual(n["U13"][2], n["U14"][0])
        self.assertEqual(n["U13"][5], n["U5"][0])
        self.assertEqual(n["U3"][13], n["U5"][5])
        self.assertEqual(n["J2"], ["pack", "ts", "0"])
        self.assertEqual(n["U3"][3], n["U16"][2])
        self.assertEqual(n["U3"][20], n["U16"][10])
        self.assertNotEqual(n["U3"][3], n["U3"][20])
        self.assertEqual(n["U3"][23], "chg_arm")
        self.assertEqual(n["U3"][26], "kill")
        self.assertFalse(
            set(n["U3"]) & {"pack", "usb", "bat_s", "usb_s", "cc1", "cc2", "ts"}
        )

    def test_shared_resistors(self):
        n = self.n
        self.assertEqual(
            n["RN1"], ["want", "window", "kill", "v33", "supply_ok", "v33", "0", "0"]
        )
        self.assertEqual(
            n["RN8"],
            ["want", "feed_q", "age", "bus_hw", "0", "bleed", "feed", "buck_en"],
        )
        self.assertEqual(
            n["RN9"], ["a", "b", "v33", "usb", "bus_hw", "trip", "fb", "fb"]
        )
        self.assertEqual(
            n["RN15"],
            ["armed", "v33", "ce_clk", "feed_clk", "0", "0", "floor_v", "age"],
        )
        self.assertEqual(n["U3"][21:23], ["b", "a"])
        self.assertEqual(n["U1"][0], "buck_en")
        self.assertTrue(
            {"R38", "R21", "R20", "R16", "R2", "R3", "C3", "U2", "C5"}.isdisjoint(n)
        )
        self.assertEqual(n["R22"], ["out", "lead"])
        self.assertEqual(n["R32"], ["rsock", "0"])
        self.assertTrue(
            all(
                n[x] == ["v33", "0"]
                for x in [
                    "C6",
                    "C9",
                    "C17",
                    "C18",
                    "C19",
                    "C22",
                    "C24",
                    "C33",
                    "C34",
                    "C35",
                    "C36",
                ]
            )
        )


class Behavior(unittest.TestCase):
    def review(self):
        self.assertTrue((HERE / "report.py").is_file(), "no electrical replay")
        import json

        import report

        return json.loads(report.produce()["results.json"])

    def test_accept_receiver_stuck(self):
        data = self.review()
        for mode in ("draw", "preheat"):
            traces = data["modes"][mode]
            self.assertEqual(
                traces.get("healthy_expiry"), ["11", "00", "00", "00", "00"]
            )
            self.assertEqual(traces.get("accept_high"), ["11", "11", "11", "10", "11"])
        self.assertEqual(data["modes"]["no_event"], ["00", "11"])
        self.assertFalse(data["release"])

    def test_real_starts_and_rest(self):
        data = self.review()
        for m in ("draw", "preheat"):
            self.assertEqual(data["modes"][m]["start"], ["00", "00", "11"])
            for stop in (
                "release",
                "overcurrent",
                "cc1",
                "cc2",
                "usb",
                "timer",
                "collapse",
                "kill",
            ):
                t = data["modes"][m][stop]
                self.assertEqual(t[:3], ["11", "00", "00"], (m, stop, t))
                self.assertEqual(t[-1], "11")
        self.assertEqual(data["modes"]["timer_reclock"], "00")
        self.assertEqual(data["modes"]["pressure_interrupt"], "00")
        self.assertEqual(data["modes"]["reference_open"][-1], "0")
        self.assertEqual(data["modes"]["frozen_latch"], "11")

    def test_signed_charge(self):
        data = self.review()
        for fault in ("none", "CE-ground", "U12.14", "U15.2", "feed-weld"):
            a = data["charge"][fault]
            self.assertLessEqual(max(a["denied_start_into_mA"]), 0)
            q = a["sequence"]
            self.assertGreater(q[2]["into_mA"], 300)
            self.assertLessEqual(max(p["into_mA"] for p in q[3:7]), 0)
            self.assertGreater(q[7]["into_mA"], 300)

    def test_bounds_and_codes(self):
        d = self.review()
        self.assertFalse(d["release"])
        self.assertTrue(all(x > 0 for x in d["thermal_margin_V"].values()))
        self.assertLess(d["limits"]["load_max_A"], d["limits"]["trip_min_A"])
        self.assertGreater(d["limits"]["R14_open_inhibit_V"], 0)
        self.assertEqual(d["budget"]["fitted"], 80)
        levels = d["ranges"]["drive_V"]
        self.assertEqual(len(levels), 3)
        self.assertTrue(all(a[1] < b[0] for a, b in pairwise(levels)))
        for i, case in enumerate(d["dc"]):
            self.assertTrue(levels[i][0] < case["out_V"] < levels[i][1])
        self.assertTrue(
            max(x["peak_A"] for x in d["pulses"]) > d["limits"]["trip_max_A"]
        )
