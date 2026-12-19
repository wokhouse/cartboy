"""Check electrical attachment from actual sampled inputs, without a cable flag."""

import inspect
import itertools
import unittest

import control as c
import inventory

V = c.adc(4.1 / 2)
USB = c.adc(5 / 2)
CC = c.adc(0.94)


def running():
    u = c.Controller()
    u.step(V)
    u.step(V, gate=True)
    if not u.step(V, gate=True).en:
        raise AssertionError("the battery-only control must run first")
    return u


class ElectricalPort(unittest.TestCase):
    def test_nonmechanical_inputs(self):
        self.assertEqual(
            set(inspect.signature(c.Controller.step).parameters),
            {"self", "pack", "gate", "button", "vbus", "cc1", "cc2"},
        )

    def test_pins(self):
        parts = inventory.read_parts()
        self.assertEqual(len(parts), 65)
        pins = {(p["ref"], p["pin"]): p["net"] for p in inventory.terminals(parts)}
        self.assertEqual(
            [pins["U3", str(k)] for k in (4, 10, 11, 13, 23)],
            ["nc4", "cc1", "cc2", "usb_s", "nc23"],
        )
        self.assertEqual(pins["RN4", "4"], "nc_rn4")
        self.assertEqual(pins["RN4", "5"], "0")
        for n in ("nc4", "nc23", "nc_rn4"):
            self.assertEqual(list(pins.values()).count(n), 1)

    def test_charging_both_orientations(self):
        for a, b in [(CC, 0), (0, CC)]:
            with self.subTest(a=a, b=b):
                u = c.Controller()
                for gate in (False, True, True, False, True):
                    q = u.step(V, gate=gate, cc1=a, cc2=b, vbus=USB)
                    self.assertEqual((q.en, q.charge), (False, True))

    def test_single_indication_interrupts_and_clears(self):
        for line, code in [
            ("cc1", c.adc(0.15)),
            ("cc2", c.adc(0.15)),
            ("vbus", c.adc(0.5)),
            ("vbus", USB),
            ("cc1", CC),
            ("cc2", CC),
        ]:
            with self.subTest(line=line, code=code):
                u = running()
                for g in (True, False, True, True):
                    q = u.step(V, gate=g, **{line: code})
                    self.assertEqual((q.en, q.charge), (False, False))
                for _ in range(5):
                    self.assertFalse(u.step(V, gate=True).en)
                for _ in range(c.QUIET - 1):
                    self.assertEqual(u.step(V).mode, "wait")
                seq = [u.step(V, gate=g).mode for g in (False, True, True)]
                self.assertEqual(seq, ["idle", "select", "draw"])

    def test_break_before_charge(self):
        u = running()
        for a, bus, want in [
            (CC, USB, False),
            (CC, USB, True),
            (0, USB, False),
            (CC, USB, True),
            (CC, 0, False),
            (0, 0, False),
        ]:
            q = u.step(V, gate=True, cc1=a, vbus=bus)
            self.assertEqual((q.en, q.charge), (False, want))

    def test_out_of_range_sample(self):
        for line in ("cc1", "cc2", "vbus"):
            for n in (-1, 4096, None):
                u = running()
                inputs = dict.fromkeys(("cc1", "cc2", "vbus"), 0)
                inputs[line] = n
                q = u.step(V, gate=True, **inputs)
                self.assertFalse(q.en or q.charge)
                self.assertFalse(u.step(V, gate=True).en)

    def test_powered_or_advertised_never_heats(self):
        cc_values = [
            0,
            c.adc(0.15) - 1,
            c.adc(0.15),
            c.adc(0.4),
            c.adc(0.76) - 1,
            c.adc(0.76),
            CC,
            c.adc(1.97),
            c.adc(1.97) + 1,
            4095,
        ]
        bus_values = [
            0,
            c.adc(0.5) - 1,
            c.adc(0.5),
            c.adc(2.30) - 1,
            c.adc(2.30),
            USB,
            c.adc(5.35 / 2),
            c.adc(5.35 / 2) + 1,
            4095,
        ]
        for bus, a, b in itertools.product(bus_values, cc_values, cc_values):
            u = running()
            active = bus >= c.adc(0.5) or max(a, b) >= c.adc(0.15)
            valid = (
                c.adc(2.30) <= bus <= c.adc(5.35 / 2)
                and min(a, b) < c.adc(0.15)
                and c.adc(0.76) <= max(a, b) <= c.adc(1.97)
            )
            for tick in (0, 1):
                q = u.step(V, gate=True, cc1=a, cc2=b, vbus=bus)
                self.assertEqual(
                    (q.en, q.charge),
                    (not active, valid and tick == 1),
                    (bus, a, b, tick),
                )

    def test_passive_cable_is_indistinguishable(self):
        empty, floating = running(), running()
        for g in [True, False, True, True]:
            self.assertEqual(
                empty.step(V, gate=g), floating.step(V, gate=g, cc1=0, cc2=0, vbus=0)
            )
        self.assertEqual(floating.mode, "draw")
