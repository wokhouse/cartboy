import unittest
from pathlib import Path

from host import (
    ALLOW,
    CANCEL,
    FIRE,
    HIGH,
    IDLE,
    LOCK,
    LOCKED,
    LOW,
    MID,
    NONE,
    OFF,
    PREHEAT,
    SERVICE,
    UNLOCK,
    WAIT,
    Policy,
)


class Control(unittest.TestCase):
    def test_default_denial_and_deliberate_draw(self):
        self.assertTrue(Path("policy.c").is_file(), "missing MCU policy")
        p = Policy()
        self.assertEqual(p.tick(gate=1, action=UNLOCK), OFF)
        self.assertEqual(p.tick(), OFF)
        self.assertEqual(p.tick(action=UNLOCK), OFF)
        self.assertEqual(p.tick(), ALLOW)
        self.assertEqual(p.tick(gate=1), ALLOW)
        self.assertEqual(p.tick(gate=1), FIRE)
        self.assertEqual(p.tick(gate=1, window_n=0), FIRE)
        self.assertEqual(p.tick(), OFF)
        self.assertEqual(p.state.mode, WAIT)
        self.assertEqual(p.tick(gate=1), OFF)
        self.assertEqual(p.tick(), ALLOW)
        self.assertEqual(p.tick(gate=1), ALLOW)
        self.assertEqual(p.tick(gate=1), FIRE)

    def test_inactive_selection_and_recheck(self):
        for op, mask, cut in [(LOW, 0, 2241), (MID, 1, 2309), (HIGH, 3, 2445)]:
            p = Policy()
            p.ready()
            self.assertEqual(p.tick(pack=cut - 1, action=op), ALLOW)
            self.assertEqual(p.state.mask, 0)
            self.assertEqual(p.tick(pack=cut, action=op), ALLOW)
            self.assertEqual(p.state.mask, mask)
            self.assertEqual(p.tick(pack=cut, gate=1), ALLOW)
            self.assertEqual(p.tick(pack=cut - 1, gate=1), OFF)
            self.assertEqual(p.state.mode, LOCKED)
            self.assertEqual(p.tick(pack=2482, gate=1), OFF)
        p = Policy()
        p.ready()
        p.tick(action=HIGH)
        self.assertEqual(p.tick(gate=1, action=HIGH), OFF)
        self.assertEqual(p.tick(gate=1), OFF)
        p.tick()
        p.tick(gate=1)
        self.assertEqual(p.tick(gate=1), FIRE)
        self.assertEqual(
            p.tick(gate=1, window_n=0, lead=1750, shunt=75, action=LOW), FIRE
        )
        self.assertEqual(p.state.mask, 3)
        self.assertEqual(
            p.tick(gate=1, window_n=0, lead=1750, shunt=75, pack=2126), OFF
        )

    def test_refusals_never_pause_clock(self):
        for op in (NONE, HIGH, PREHEAT, 999):
            p = Policy()
            self.assertEqual(p.draw(), FIRE)
            for _ in range(299):
                self.assertEqual(p.tick(gate=1, window_n=0, action=op), FIRE)
            self.assertEqual(p.tick(gate=1, window_n=0, action=op), OFF)
            self.assertEqual(p.state.mode, WAIT)
            for _ in range(5):
                self.assertEqual(p.tick(gate=1), OFF)

    def test_fault_withdrawals(self):
        for key, value in [
            ("cc1", 1150),
            ("cc2", 1150),
            ("bus", 3102),
            ("charging", 1),
            ("healthy", 0),
            ("action", LOCK),
            ("action", CANCEL),
            ("pack", 4096),
            ("cc1", 9999),
            ("bus", 4096),
            ("gate", 2),
        ]:
            with self.subTest(key=key):
                p = Policy()
                p.draw()
                self.assertEqual(
                    p.tick(**({"gate": 1, "window_n": 0} | {key: value})), OFF
                )
                for _ in range(4):
                    self.assertEqual(p.tick(gate=1), OFF)
                self.assertNotEqual(p.state.mode, IDLE)
        p = Policy()
        p.draw()
        p.tick(bus=3102, gate=1, window_n=0)
        for _ in range(24):
            p.tick()
        p.tick(healthy=0)
        for _ in range(24):
            p.tick()
        self.assertEqual(p.tick(action=UNLOCK), OFF)
        self.assertEqual(p.state.mode, LOCKED)
        for _ in range(26):
            p.tick()
        self.assertEqual(p.tick(action=UNLOCK), OFF)
        self.assertEqual(p.tick(), ALLOW)

    def test_severe_latches_and_requires_fresh_local_service(self):
        for error in (
            {"window_n": 1},
            {"lead": 1750},
            {"shunt": 0},
            {"window_n": 2},
            {"lead": 4095},
            {"severe": 1},
            {"shunt": 4095},
        ):
            with self.subTest(error=error):
                p = Policy()
                p.draw()
                self.assertEqual(p.tick(**({"gate": 1, "window_n": 0} | error)), OFF)
                self.assertEqual(p.state.mode, SERVICE)
                p.boot(p.state.severe)
                for _ in range(2):
                    self.assertEqual(p.tick(service=1), OFF)
                self.assertEqual(p.state.mode, SERVICE)
                p.tick()
                p.tick(service=1)
                self.assertEqual(p.state.mode, LOCKED)
                self.assertEqual(p.tick(gate=1, action=UNLOCK), OFF)
        self.assertEqual(Policy(255).state.mode, SERVICE)
        p = Policy()
        p.ready()
        p.tick(lead=600)
        self.assertEqual(p.state.mode, SERVICE)

    def test_no_button_or_stale_pressure_start(self):
        p = Policy()
        p.ready()
        for op in [NONE, HIGH, PREHEAT, LOW, UNLOCK, 999] * 4:
            self.assertNotEqual(p.tick(action=op), FIRE)
        self.assertEqual(p.tick(gate=1), ALLOW)
        self.assertEqual(p.tick(gate=1, action=CANCEL), OFF)
        self.assertEqual(p.tick(gate=1), OFF)
        p.boot(0)
        for _ in range(5):
            self.assertEqual(p.tick(action=UNLOCK, gate=1), OFF)

    def test_ordered_withdrawal_and_invalid_state(self):
        p = Policy()
        p.draw()
        old = p.state.drives
        after = p.tick(gate=1, window_n=0, action=CANCEL)
        self.assertTrue(hasattr(p.lib, "first_write"), "no ordered port arbitration")
        self.assertEqual(p.lib.first_write(old, after), 2)
        self.assertEqual(after, 0)
        self.assertEqual(p.lib.first_write(1, 3), 3)
        for invalid in [0, 1, 2, 4]:
            self.assertNotEqual(p.lib.first_write(invalid, 0), FIRE)
        p.boot(0)
        p.ready()
        p.tick(action=HIGH)
        p.tick(gate=1)
        p.tick(gate=1)
        self.assertEqual(p.tick(gate=1, window_n=1, bus=4096, severe=1), OFF)
        self.assertEqual(p.state.mode, SERVICE)

    def test_observed_live_output_cannot_hide_behind_port_veto(self):
        p = Policy()
        p.tick(bus=3102, lead=1000, window_n=0)
        self.assertEqual(p.state.mode, SERVICE)
        self.assertEqual(p.state.drives, OFF)

    def test_thermal_sequence_and_no_unplug_restart(self):
        import host

        self.assertTrue(hasattr(host, "Charge"), "missing charge arbitration")
        for cc in ("cc1", "cc2"):
            c = host.Charge()
            p = Policy()

            def read(ts=0, cc=cc, p=p, c=c, **kw):
                x = {cc: 1150, "bus": 3102} | kw
                p.tick(**x)
                return c.tick(p, x, ts)

            self.assertEqual(
                [read(x) for x in (0, 0, 372, 801, 472, 472)], [0, 1, 3, 2, 6, 6]
            )
            self.assertEqual(read(1080), 0)
            for _ in range(8):
                self.assertEqual(read(472), 0)
            self.assertEqual(read(0, **{cc: 0, "bus": 0, "gate": 1}), 0)
            for _ in range(5):
                self.assertEqual(read(472), 0)

    def test_charging_no_false_start(self):
        from host import Charge

        for bad in (
            {"gate": 1},
            {"cc2": 1150},
            {"bus": 0},
            {"healthy": 0},
            {"severe": 1},
            {"lead": 1200},
            {"cc1": 400},
            {"pack": 4096},
            {"service": 1},
        ):
            p = Policy()
            c = Charge()
            for ts in (0, 0, 372, 801, 472, 472):
                x = {"cc1": 1150, "bus": 3102} | bad
                p.tick(**x)
                self.assertEqual(c.tick(p, x, ts), 0)
        for seq in [
            (0, 0, 100, 800, 472),
            (0, 0, 372, 400, 472),
            (0, 0, 372, 801, 900),
        ]:
            p = Policy()
            c = Charge()
            x = {"cc1": 1150, "bus": 3102}
            for ts in seq:
                p.tick(**x)
                self.assertNotEqual(c.tick(p, x, ts), 6)
            self.assertEqual(c.tick(p, x, 472), 0)

    def test_usb_shutdown_precedes_charge(self):
        from host import Charge

        p = Policy()
        p.draw()
        c = Charge()
        x = {"cc1": 1150, "bus": 3102}
        for i, ts in enumerate((0, 0, 0, 372, 801, 472, 472)):
            s = x | ({"gate": 1, "window_n": 0} if not i else {})
            self.assertEqual(p.tick(**s), OFF)
            value = c.tick(p, s, ts)
            self.assertEqual(value, (0, 0, 1, 3, 2, 6, 6)[i])
        self.assertEqual(c.tick(p, x, 472, prime=1), 0)
        self.assertEqual(c.tick(p, x, 472), 0)

    def test_out_of_range_pack_readback_blocks_draw_and_charge(self):
        from host import Charge

        for bad_code in (2696, 4095, 4096):
            p = Policy()
            p.ready()
            self.assertEqual(p.tick(pack=bad_code, gate=1), OFF)
            self.assertEqual(p.tick(pack=bad_code, gate=1), OFF)
            x = {"pack": bad_code, "cc1": 1150, "bus": 3102}
            c = Charge()
            for ts in (0, 0, 372, 801, 472):
                p.tick(**x)
                self.assertEqual(c.tick(p, x, ts), 0)
