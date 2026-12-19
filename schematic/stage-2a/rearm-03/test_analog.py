"""Qualify actual observability, not a fictitious ideal failure signal."""

import unittest

from check import PRIOR, rows


class Analog(unittest.TestCase):
    def test_power_loss_control(self):
        control = {(v["trial"], v["case"]): v for v in rows(PRIOR / "power.csv")}
        self.assertGreater(float(control["buck-supply", "restored"]["tip_V"]), 2)
        self.assertGreater(float(control["cc1-open", "veto"]["tip_V"]), 2)
        self.assertLess(float(control["normal", "enable-short"]["cell_A"]), -0.4)
        self.assertLess(float(control["low", "upstream-only"]["ts_V"]), 0.01)

    def test_collapse(self):
        from analog import Rig

        f = Rig()
        for fail in ("vin", "receiver", "switch-open"):
            f.start()
            low = f.event(1, 1, fault=fail)
            back = f.event(1, 1)
            self.assertEqual(low["trip"], 1, fail)
            self.assertGreater(back["out"], 2)
            self.assertLess(back["tip"], 0.001)
            self.assertEqual(back["pair"], "10")
            self.assertEqual(back["starts"], 1)
            f.fresh()

    def test_ports(self):
        from analog import Rig

        f = Rig()
        for cause in ("cc1", "cc2", "bus"):
            for fail in ("", "clamp", "backup", "bridge"):
                f.start(fail if fail != "bridge" else "")
                veto = f.event(1, 1, port=cause, fault=fail)
                self.assertEqual(veto["pair"], "10")
                self.assertEqual(veto["tip"] > 2, fail == "bridge")
                self.assertLess(veto["clear"], 0.1)
                self.assertLess(veto["accept"], 0.1)
                if fail != "bridge":
                    self.assertLess(f.event(1, 1, fault=fail)["tip"], 0.001)
                    f.fresh(fail)

    def test_enable_withdrawal_still_stops_stuck_spent(self):
        from analog import Rig

        f = Rig()
        for port in ("cc1", "cc2", "bus", ""):
            gate = int(bool(port))  # release pressure only with no port
            f.start()
            f.event(1, 1, fault="spent-low")
            live = f.event(gate, 1, port=port, fault="spent-low")
            self.assertEqual(live["pair"], "11")
            self.assertGreater(live["tip"], 2)
            off = f.event(gate, 0, port=port, fault="spent-low")
            retry = f.event(gate, 1, fault="spent-low")
            for row, expected in ((off, "00"), (retry, "10")):
                self.assertEqual(row["pair"], expected)
                self.assertEqual(row["starts"], live["starts"])
                self.assertLess(row["tip"], 0.001)

    def test_unseen(self):
        from analog import Rig

        f = Rig()
        f.start()
        drop = f.event(1, 1, fault="blink")
        self.assertLess(drop["tip"], 0.001)
        self.assertGreater(drop["proof"], drop["cold"])
        self.assertGreater(drop["clear"], 3)
        self.assertGreater(f.event(1, 1)["tip"], 2)
        f.start()
        self.assertGreater(f.event(1, 1, fault="wire")["lead"], 2)
        self.assertEqual(f.event(1, 1)["pair"], "11")
        with self.assertRaises(ValueError):
            f.event(1, 1, fault="other")

    def test_deadline_revokes_after_collapse(self):
        from analog import Rig

        f = Rig()
        f.start()
        expired = f.event(1, 1, expire=True)
        self.assertEqual((expired["trip"], expired["pair"]), (1, "10"))
        self.assertLess(f.event(1, 1)["tip"], 0.001)
        self.assertEqual(f.fresh()["starts"], 2)
