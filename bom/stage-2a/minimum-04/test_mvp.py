"""The checkpoint exercises normal operation on an inert electrical equivalent."""

import itertools
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Checkpoint(unittest.TestCase):
    def test_attachment_at_the_receiver_pins(self):
        import inventory as i

        trace = {r["name"]: r for r in i.rows(HERE / "trace.csv")}
        off, on = trace["attach-stop"], trace["attach-charge"]
        self.assertGreater(float(off["before_en_V"]), 3.0)
        self.assertLess(float(off["en_V"]), 0.1)
        self.assertGreater(float(off["ce_V"]), 3.0)
        self.assertGreater(float(off["cell_A"]), 0)
        self.assertLess(float(on["before_en_V"]), 0.1)
        self.assertGreater(float(on["before_ce_V"]), 3.0)
        self.assertLess(float(on["ce_V"]), 0.1)
        self.assertLess(float(on["cell_A"]), 0)
        self.assertGreater(float(trace["usb-lost-grant"]["ce_V"]), 3.0)
        self.assertEqual(trace["usb-finished-held"]["phase"], "done")
        self.assertGreater(float(trace["fresh-3"]["en_V"]), 3.0)
        for label, cc in [("cc-before-vbus", "cc2_V"), ("cc-after-vbus", "cc1_V")]:
            r = trace[label]
            self.assertAlmostEqual(float(r["bus_V"]), 0)
            self.assertGreater(float(r[cc]), 0.15)
            self.assertLess(float(r["en_V"]), 0.1)
            self.assertEqual(r["charge"], "0")
        for r in trace.values():
            if float(r["cell_A"]) < 0 or float(r["bus_V"]) >= 1:
                self.assertLess(float(r["en_V"]), 0.1, r["name"])
                self.assertLess(float(r["tip_V"]), 0.001, r["name"])
            self.assertFalse(r["charge"] == "1" and r["en"] == "1")
            self.assertAlmostEqual(float(r["usb_s_V"]), float(r["bus_V"]) / 2, places=5)

    def test_restore_trace(self):
        import inventory as i

        points = {r["name"]: r for r in i.rows(HERE / "trace.csv")}
        self.assertEqual(points["depleted"]["v33_V"], "0.0")
        self.assertEqual(points["usb-pre"]["v33_V"], "3.3")
        for stage in ["pre", "cc", "cv"]:
            self.assertLess(float(points["usb-" + stage]["cell_A"]), 0)
        for key in [
            "no-queue",
            "attach-stop",
            "attach-charge",
            "usb-lost-grant",
            "unplug-held",
            "release-port",
            "usb-default",
            "usb-flipped",
            "unplug",
        ]:
            self.assertEqual(points[key]["watts"], "0.0")
        self.assertAlmostEqual(float(points["repeat-3"]["watts"]), 5.9342, places=3)
        self.assertEqual(points["dead-plug"]["watts"], points["repeat-3"]["watts"])
        self.assertEqual(points["attach-stop"]["charge"], "0")
        self.assertEqual(points["attach-charge"]["charge"], "1")
        self.assertEqual(points["usb-lost-grant"]["charge"], "0")
        self.assertEqual(points["unplug-held"]["mode"], "wait")
        for x in points.values():
            if (
                float(x["bus_V"]) >= 1
                or max(float(x[k]) for k in ("cc1_V", "cc2_V")) >= 0.15
            ):
                self.assertEqual((x["en"], x["watts"]), ("0", "0.0"))
        self.assertEqual(points["recovered"]["mode"], "idle")
        for k in ("low", "middle", "high"):
            self.assertEqual(points[k + "-onset-2"]["mode"], "select")
            self.assertEqual(points[k + "-onset-2"]["watts"], "0.0")
            self.assertEqual(points[k + "-release"]["watts"], "0.0")
            self.assertEqual(points[k + "-draw"]["mode"], "draw")

    def test_connector_and_assembly_evidence(self):
        import inventory as i

        self.assertTrue(
            hasattr(i, "crosscheck"),
            "check archived prices and connection export against their exact sources",
        )
        parts = i.read_parts()
        src = (HERE / "system.cir").read_text()
        i.crosscheck(parts, src)
        for bad in [
            src.replace("XU1 en pg", "XU1 a pg"),
            src.replace("R12 iset 0 680", "R12 iset 0 6800"),
            src.replace("XU4 nc_tm gate", "XU4 gate nc_tm"),
        ]:
            with self.assertRaises(ValueError):
                i.crosscheck(parts, bad)

    def test_accounting_workbook(self):
        self.assertTrue(
            (HERE / "non-passive-bom.xlsx").exists(), "missing human cost review"
        )
        import json
        import xml.etree.ElementTree as ET
        from zipfile import ZipFile

        import inventory as i

        with ZipFile(HERE / "non-passive-bom.xlsx") as z:
            self.assertIsNone(z.testzip())
            xml = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
            total = xml.find('.//{*}c[@r="C11"]')
            self.assertEqual(total.find("{*}f").text, "SUM(C5:C10)")
            self.assertAlmostEqual(
                float(total.find("{*}v").text),
                float(
                    json.loads((HERE / "results.json").read_text())["cost_per_board"][
                        "consumed"
                    ]
                ),
            )
            self.assertEqual(
                len(
                    ET.fromstring(z.read("xl/worksheets/sheet3.xml")).findall(
                        ".//{*}row"
                    )
                ),
                len(i.read_parts()) + 2,
            )

    def test_button_is_not_queued(self):
        import control as c

        u = c.Controller()
        u.step(2480)
        u.step(2480, gate=True)
        u.step(2480, gate=True, button=True)
        u.step(2480, button=True)
        self.assertEqual(u.step(2480, button=True).level, "low")
        u.step(2480)
        for _ in range(4):
            x = u.step(2480, button=True)
        self.assertEqual((x.level, x.led), ("middle", "blue"))

    def test_full_delivery(self):
        import json

        import inventory as i
        import replay as r

        self.assertTrue(hasattr(r, "outputs"), "need reproducible reports")
        data = r.outputs()
        s = json.loads(data["results.json"])
        self.assertEqual(
            s["grid"]["draw"] + s["grid"]["unavailable"] + s["grid"]["depleted"], 810
        )
        self.assertEqual(s["placements"], 65)
        self.assertEqual(s["cost_per_board"]["consumed"], "10.2049")
        self.assertEqual(len(data["terminals.csv"].splitlines()), 279)
        self.assertEqual(len(data["grid.csv"].splitlines()), 811)
        self.assertTrue(
            "XU6 v33 lx2 0 lx1 sys sys force sys 0 v33 0 boost" in data["system.cir"]
        )
        self.assertEqual(len(data["non-passive-bom.csv"].splitlines()), 16)
        self.assertGreater(s["area_mm2"]["planning"], s["area_mm2"]["zones"])
        self.assertTrue(all(z["ref"] in data["system.cir"] for z in i.read_parts()))
        self.assertEqual(s["first_open_V"], {"low": 3.60, "middle": 3.70, "high": 3.95})
        self.assertGreater(s["cc_margin_mA"], 0)
        self.assertTrue(s["ngspice"]["pack_error_V"] < 0.001)

    def test_mixed_signal_grid(self):
        self.assertTrue(
            (HERE / "replay.py").is_file(),
            "need joint battery, button, gate, feedback and source sweep",
        )
        import control as c
        import replay as r

        grid = r.grid()
        self.assertEqual(
            len({(x["voc"], x["ohms"], x["level"], x["rs"]) for x in grid}), 810
        )
        for x in grid:
            if x["enable"]:
                self.assertEqual(x["bits"], c.stage.BITS[x["level"]])
                self.assertGreaterEqual(x["loaded"], c.FLOOR[x["level"]])
                self.assertAlmostEqual(
                    x["watts"],
                    c.stage.load(c.stage.bus(x["level"]), x["ohms"], 0.04).watts,
                )
                self.assertLess(x["battery_A"], 5)
            else:
                self.assertEqual(x["watts"], 0)
        self.assertTrue(all(x["enable"] for x in grid if x["voc"] >= 4.0))
        self.assertFalse(any(x["enable"] for x in grid if x["voc"] < 3.3))
        self.assertTrue(any(x["cause"] == "unavailable" for x in grid))
        self.assertTrue(any(x["cause"] == "depleted" for x in grid))

    def test_adc_conservative(self):
        import control as c

        # Divider at its high-ratio corner plus a 2 uA pin source at 5k effective.
        for mv in (3200, 3300, 3780, 4000):
            worst = c.adc(mv / 1000 * 0.5005 + 0.010, 3.267) + 24
            self.assertLessEqual(c.lower(worst), mv / 1000)

    def test_whole_deck(self):
        self.assertTrue((HERE / "board.py").is_file(), "no coupled SPICE circuit yet")
        import board as b

        report = b.execute()
        self.assertEqual(
            {r["mode"] for r in report if r["name"].startswith("usb")},
            {"usb", "usb-stop"},
        )
        self.assertTrue(any(r["phase"] == "pre" for r in report))
        self.assertTrue(any(r["phase"] == "cv" for r in report))
        self.assertEqual(
            {r["level"] for r in report if r["mode"] == "draw"},
            {"low", "middle", "high"},
        )
        for r in report:
            self.assertAlmostEqual(r["tip_V"], r["want_V"], delta=0.0002)
            self.assertAlmostEqual(r["pack_V"], r["want_pack_V"], delta=0.001)
            self.assertAlmostEqual(r["cell_A"], r["want_A"], delta=0.001)
            self.assertAlmostEqual(r["usb_A"], r["want_usb_A"], delta=0.001)
            self.assertAlmostEqual(r["v33_V"], r["want_rail_V"], delta=0.0002)
        self.assertEqual(sum(x["name"].endswith("draw") for x in report), 3)

    def test_standby_and_forced_mode(self):
        import control as c
        import supply as s

        q = c.Outputs("idle", "low")
        self.assertAlmostEqual(s.logic(q, False, False, True), 90e-6 + s.STOP_A)
        self.assertAlmostEqual(
            s.logic(q, False, False, False), 0.004215 + 3.3 / 10000 + s.STOP_A
        )

    def test_pooled_stock_cost_area(self):
        from decimal import Decimal as D

        import inventory as i

        self.assertTrue(hasattr(i, "quotes"), "inventory not yet priced or sized")
        parts = i.read_parts()
        quotes = i.quotes(parts)
        self.assertEqual(sum(row["qty5"] for row in quotes), len(parts) * 5)
        self.assertTrue(all(x["stock"] >= x["qty5"] for x in quotes))
        self.assertEqual([x["code"] for x in quotes if x["conditional"]], ["C49230424"])
        self.assertEqual(i.price([[1, 9, D(2)], [10, 49, D("1.5")]], 9, 9), D(18))
        self.assertEqual(i.price([[1, 9, D(2)], [10, 49, D("1.5")]], 10, 10), D(15))
        with self.assertRaises(ValueError):
            i.price([[1, 9, D(2)]], 6, 5)
        with self.assertRaises(ValueError):
            i.price([[1, 9, D(2)], [4, 6, D(1)]], 5, 7)
        area = i.budget(parts)
        self.assertEqual({x["ref"] for x in area}, {p["ref"] for p in parts})
        self.assertGreater(sum(x["mm2"] for x in area), 0)

    def test_package_roles(self):
        self.assertTrue((HERE / "parts.csv").is_file(), "one whole register needed")
        self.assertTrue(
            (HERE / "inventory.py").is_file(), "test parts vs numbered circuit ports"
        )
        import inventory as i

        parts = i.read_parts()
        by = {x["ref"]: x for x in parts}
        self.assertEqual(sum(x["block"] == "levels" for x in parts), 13)
        self.assertEqual(
            {x["block"] for x in parts},
            {"levels", "controls", "draw", "charge", "logic", "stop"},
        )
        self.assertEqual(by["U3"]["mpn"], "CH32X035G8R6")
        self.assertEqual(by["U4"]["mpn"], "YLLCGQ-01-2718-DA1")
        self.assertEqual(by["U4"]["pins_by_number"], "nc_tm gate v33 0")
        self.assertEqual(
            by["U5"]["pins_by_number"],
            "sys pack nc_stat2 ce_n 0 ts ilim iset nc_stat1 usb 0",
        )
        self.assertEqual(
            by["U6"]["pins_by_number"], "v33 lx2 0 lx1 sys sys force sys 0 v33 0"
        )
        self.assertEqual(by["U2"]["pins_by_number"].split()[-1], "v33")
        self.assertEqual(by["U3"]["pins_by_number"].split()[14:17], ["a", "b", "en"])
        self.assertEqual(by["SW1"]["pins_by_number"], "button button 0 0")
        self.assertEqual(by["J2"]["pins_by_number"], "pack ts 0")
        for bad in [
            parts + [parts[0]],
            parts[:-1],
            [{**x, "mpn": "generic"} if x["ref"] == "U3" else x for x in parts],
            [
                {**x, "pins_by_number": "pack 0"} if x["ref"] == "C5" else x
                for x in parts
            ],
        ]:
            with self.assertRaises(ValueError):
                i.validate(bad)

    def test_coulomb_trajectories(self):
        import supply as s

        self.assertTrue(hasattr(s, "cycle"), "missing charge and discharge time series")
        for rate in (s.ICC, 0.9 * s.ICC / 1.01, 1.1 * s.ICC / 0.99):
            curve = s.cycle(rate)
            self.assertEqual(curve[0]["phase"], "pre")
            self.assertEqual(curve[-1]["phase"], "done")
            self.assertEqual({x["phase"] for x in curve}, {"pre", "cc", "cv", "done"})
            self.assertLess(curve[-1]["minutes"], 360)
            self.assertTrue(
                all(b["fraction"] > a["fraction"] for a, b in itertools.pairwise(curve))
            )
        discharge = s.discharge()
        self.assertEqual(discharge[-1]["phase"], "reserve")
        self.assertLess(discharge[-1]["fraction"], discharge[0]["fraction"])
        self.assertGreater(discharge[0]["watts"], 3)

    def test_charge_regimes_and_cold_start(self):
        import control as c
        import supply as s

        q = c.Outputs("usb", "low", charge=True)
        for oc, phase in [(2.75, "pre"), (3.6, "cc"), (4.08, "cv"), (4.099, "done")]:
            pt = s.solve(oc, 0.1, 1.4, q, 5)
            self.assertEqual(pt.phase, phase)
            self.assertAlmostEqual(pt.pack, oc - 0.1 * pt.battery_A, places=6)
            self.assertAlmostEqual(pt.rail, 3.3)
            self.assertTrue(pt.usb_A < 0.995)
            if phase == "cc":
                self.assertAlmostEqual(pt.charge_A, 300 / 680)
            if phase == "pre":
                self.assertAlmostEqual(pt.charge_A, 0.2 * 300 / 680)
            if phase == "cv":
                self.assertAlmostEqual(pt.pack, 4.10, places=6)
            if phase == "done":
                self.assertEqual(pt.charge_A, 0)
            else:
                self.assertLess(pt.battery_A, 0)
        off = s.solve(3.6, 0.10, 1.4, c.Outputs("usb-stop", "low"), 5)
        self.assertEqual((off.phase, off.charge_A), ("inhibited", 0))

    def test_source_rail(self):
        self.assertTrue(
            (HERE / "supply.py").exists(), "integrate the real supply branches"
        )
        import control as c
        import supply as s

        idle = c.Outputs("idle", "low")
        self.assertFalse(s.solve(2.75, 0.1, 1.4, idle).rail)
        self.assertGreater(s.solve(2.75, 0.1, 1.4, idle, 5).rail, 3)
        q = c.Outputs("draw", "high", "00", True)
        for r in c.stage.LOADS:
            for rs in (0, 0.1, 0.2):
                a = s.solve(4.0, rs, r, q)
                self.assertAlmostEqual(a.pack, 4.0 - rs * a.battery_A, places=6)
                self.assertGreater(a.pack, 3.3)
                self.assertLess(a.sys_v, a.pack)
                self.assertAlmostEqual(
                    a.load_W, c.stage.load(c.stage.bus("high"), r, 0.040).watts
                )
                self.assertGreater(a.battery_A * a.pack, a.load_W)
                self.assertGreater(a.load_W, 0)
        self.assertLess(s.solve(3.7, 0.1, 1.4, idle, sleep=True).battery_A, 0.001)

    def test_selector_and_draw(self):
        import control as c

        self.assertTrue(
            hasattr(c, "Controller"),
            "need button, preset, pressure and enable sequence",
        )
        unit = c.Controller()

        def go(**kw):
            return unit.step(c.adc(2.0), **kw)

        self.assertEqual(go().level, "low")
        for target in ["middle", "high", "low"]:
            for _ in range(6):
                q = go(button=True)
            self.assertEqual(q.level, target)
            self.assertFalse(q.en)
            for _ in range(3):
                go()
            prime = go(gate=True)
            self.assertEqual(
                (prime.mode, prime.bits, prime.en),
                ("select", c.stage.BITS[target], False),
            )
            for _ in range(5):
                q = go(gate=True, button=True)
                self.assertEqual(
                    (q.en, q.level, q.bits), (True, target, c.stage.BITS[target])
                )
            self.assertFalse(go().en)
            self.assertEqual(go(gate=True).mode, "select")
            self.assertTrue(go(gate=True).en)
            self.assertFalse(go().en)
            self.assertEqual(go().level, target)

    def test_decline_and_attachment(self):
        import control as c

        self.assertTrue(hasattr(c, "Controller"), "no control model")
        u = c.Controller()
        u.step(2400)
        self.assertEqual(u.step(1950, gate=True).mode, "unavailable")
        self.assertFalse(u.step(2500, gate=True).en)
        u.step(2500)
        u.step(2500, gate=True)
        self.assertTrue(u.step(2500, gate=True).en)
        self.assertFalse(u.step(2500, gate=True, vbus=c.adc(2.5)).en)
        self.assertFalse(u.step(2500, gate=True).en)
        u.step(2500)
        for cc1, cc2, bus, grant in [
            (0, 0, 5, False),
            (0.4, 0, 5, False),
            (0.94, 0, 5, True),
            (0, 1.70, 5, True),
            (0.93, 0.93, 5, False),
        ]:
            q = u.step(
                2430,
                cc1=c.adc(cc1),
                cc2=c.adc(cc2),
                vbus=c.adc(bus / 2),
                gate=True,
            )
            self.assertEqual((q.en, q.charge), (False, grant))

    def test_levels_and_admission(self):
        import control as c

        self.assertTrue(
            hasattr(c, "allowed"),
            "replace phase 2 fixture permission with digitized pack readings",
        )
        for level in c.stage.BITS:
            self.assertTrue(c.allowed(level, c.adc(4.04 / 2)))
            self.assertFalse(c.allowed(level, c.adc(3.2 / 2)))
        self.assertTrue(c.allowed("low", c.adc(3.68 / 2)))
        self.assertFalse(c.allowed("high", c.adc(3.68 / 2)))
        self.assertFalse(c.allowed("high", c.adc(3.68 / 2), running=False))
        self.assertTrue(c.allowed("high", c.adc(3.68 / 2), running=True))
        for n in range(4096):
            for k in c.stage.BITS:
                if c.allowed(k, n):
                    # lower compensated pack bound must cover max power plus logic
                    lim = c.stage.conditions(k)
                    floor = max(3.20, c.stage.floor_voltage(k))
                    self.assertGreaterEqual(
                        c.lower(n),
                        floor
                        + 0.20
                        * (lim.max_v * (lim.max_a + 0.00025) / (0.85 * floor) + 0.015),
                    )

    def test_air_to_edge(self):
        self.assertTrue(
            (HERE / "control.py").is_file(),
            "need a pressure signal, not a scripted draw command",
        )
        import control as c

        sensor = c.Puff()
        for _ in range(10):
            self.assertFalse(sensor.sample(-60))
        self.assertFalse(sensor.sample(-170))
        self.assertFalse(sensor.sample(-170))
        self.assertTrue(sensor.sample(-170))
        self.assertTrue(sensor.sample(-170))
        self.assertFalse(sensor.sample(0))
        for _ in range(6):
            self.assertFalse(sensor.sample(-150, transfer=0.5))
