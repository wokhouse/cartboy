"""Regression cases for a frozen CPU and the last active sample on unplug."""

import unittest

import control as c
import inventory as i

V = c.adc(2.05)


class Cutoff(unittest.TestCase):
    def test_separate_path(self):
        ts = {(x["ref"], x["pin"]): x["net"] for x in i.terminals(i.read_parts())}
        self.assertNotEqual(ts["P+", "1"], ts["L1", "2"])
        self.assertEqual(ts["U7", "8"], ts["P+", "1"])
        self.assertEqual(ts["U7", "1"], ts["L1", "2"])
        self.assertEqual(ts["U7", "3"], ts["U9", "5"])
        self.assertFalse(
            any(n == ts["U7", "3"] for (r, p), n in ts.items() if r == "U3")
        )

    def test_exact_bus(self):
        import board
        import supply

        active = c.Controller().step(V, vbus=c.adc(2.30), cc1=c.adc(0.94))
        self.assertTrue(active.charge)
        self.assertGreater(supply.solve(3.6, 0.1, 1.4, active, 4.6).charge_A, 0.4)
        spice = board.sp.Spice()
        a = board.read(
            spice, board.Stimulus(voc=3.6, usb=4.6, rp1=22000), active, False
        )
        self.assertLess(a["cell_A"], -0.4)

    def test_pressure_straddles_detach(self):
        for trigger in ("cc1", "cc2", "vbus"):
            for count in (1, 2, 3, 4):
                m, p = c.Controller(), c.Puff()
                for _ in range(count):
                    m.step(V, gate=p.sample(-170), **{trigger: c.adc(1.0)})
                for _ in range(60):
                    self.assertFalse(m.step(V, gate=p.sample(-170)).en)
                for _ in range(30):
                    m.step(V, gate=p.sample(0))
                self.assertTrue(
                    any(m.step(V, gate=p.sample(-170)).en for _ in range(6))
                )

    def test_finite_draw(self):
        m = c.Controller()
        m.step(V)
        m.step(V, gate=True)
        self.assertTrue(m.step(V, gate=True).en)
        for _ in range(2000):
            q = m.step(V, gate=True)
        self.assertFalse(q.en)
        self.assertFalse(m.step(V, gate=True).en)

    def test_pack_contract(self):
        p = i.read_parts()
        (j,) = [x for x in p if x["ref"] == "J2"]
        self.assertEqual(
            (j["maker"], j["mpn"], j["code"]),
            ("JST", "BM03B-AUHKS-GA-TB(LF)(SN)", "C594377"),
        )
        self.assertEqual(
            {x["pin"]: x["net"] for x in i.terminals(p) if x["ref"] == "J2"},
            {"1": "pack", "2": "ts", "3": "0"},
        )
        pins = i.rows(i.HERE / "harness.csv")
        self.assertEqual(
            [(x["contact"], x["net"], x["AWG"]) for x in pins],
            [
                ("SAUH-001G-M0.2", "pack", "22"),
                ("SACH-003G-P0.2", "ts", "28"),
                ("SAUH-001G-M0.2", "0", "22"),
            ],
        )
        self.assertEqual([x["pin"] for x in pins], ["1", "2", "3"])
        self.assertEqual({x["mate"] for x in pins}, {"AUHR-03V-H"})
        self.assertIn("AUHR-03V-H", i.rows(i.HERE / "external.csv")[0]["scope"])
        self.assertNotIn("C587667", i.catalog())
        wrong = [
            {**x, "pins_by_number": "0 ts pack"} if x["ref"] == "J2" else x for x in p
        ]
        with self.assertRaises(ValueError):
            i.validate(wrong)
