"""Require scoped, nonempty evidence without transferring physical credit."""

import json
import unittest
from collections import Counter

from check import BASE, HERE, NATIVE, export, rows
from register import catalog, price


class Handoff(unittest.TestCase):
    def test_points(self):
        pins = export(HERE)
        plan = rows(HERE / "fixture.csv")
        items = {r["id"]: r for r in plan}
        self.assertEqual(len(plan), len(items))
        outcomes = json.loads((HERE / "outcomes.json").read_text())
        self.assertEqual(
            set(items),
            set(outcomes)
            | {"START", "LINK", "AIR", "LOCAL", "TIMER", "RETRY", "IDLE", "PACKAGE"},
        )
        for key, x in items.items():
            self.assertEqual(x["decision"], "HOLD")
            self.assertTrue(all(x.values()))
            self.assertEqual(
                len(x["model_pins"].split()), len(set(x["model_pins"].split()))
            )
            self.assertTrue((HERE / x["evidence"]).is_file(), key)
            for pin in x["model_pins"].split():
                ref, n = pin.split(".")
                net = pins[f"{NATIVE.get(ref, ref)}.{n}"]
                self.assertTrue(
                    net.startswith("unconnected-" if pin == "U4.1" else "/"), pin
                )
        for key, required in {
            "IDLE": "U3.17 U11.1 U11.4 U8.2 U8.3 U8.11 U8.9 U1.1 U7.3",
            "PACKAGE": "U8.5 U8.6 U8.8 U8.9 U16.11 U15.13 U12.7 U3.17 U7.3",
            "USB": "U16.1 U16.2 U16.11 U11.13 U1.1 U7.3",
            "CHARGE": "U14.A1 U14.A2 U14.B2 U5.4 U15.3 U15.5 U3.4",
            "LOCAL": "P+.1 U12.1 R24.1 C23.1",
            "TIMER": "U9.1 U9.2 U9.3 U15.9 U15.13",
            "TEMP": "U12.13 U12.14 U3.24 J2.2 C26.1",
        }.items():
            self.assertLessEqual(
                set(required.split()), set(items[key]["model_pins"].split())
            )
        self.assertFalse(rows(HERE / "blank-log.csv"))

    def test_coverage(self):
        unfitted = [
            r["role"]
            for r in rows(BASE.parent / "greenfield-01/bom.csv")
            if r["status"] == "open"
        ]
        mapping = rows(HERE / "coverage.csv")
        self.assertCountEqual(unfitted, [r["role"] for r in mapping])
        owners = {p["ref"] for p in rows(HERE / "parts.csv")}
        for r in mapping:
            self.assertEqual(r["status"], "HOLD")
            self.assertTrue(all(r.values()))
            self.assertLessEqual(set(r["related"].split()), owners)
        sites = rows(HERE / "sites.csv")
        source = rows(BASE.parent / "kutou04-reference/reference.csv")
        for items in (sites, source):
            self.assertEqual(len(items), 9)
        self.assertCountEqual(
            [(x["site"], x["photo_ref"]) for x in sites],
            [(x["site"], x["photo_ref"]) for x in source],
        )
        for r in sites:
            self.assertLessEqual(set(r["related"].split()), owners)
            self.assertIn(r["action"], {"substitute", "combine", "external"})

    def test_price_controls(self):
        offers = catalog()
        self.assertEqual(
            Counter(q["detail"]["componentLibraryType"] for q in offers.values()),
            {"base": 10, "expand": 26},
        )
        tiers = offers["C2680319"]["detail"]["tiers"]
        self.assertLess(price(tiers, 50, 59), price(tiers, 49, 59))
        with self.assertRaises(ValueError):
            price(tiers, 50, 49)
        with self.assertRaises(ValueError):
            price(tiers + tiers, 50, 59)

    def test_stale_is_not_a_hold(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        import integration

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for name in ("host.csv", "load.csv", "outcomes.json"):
                (path / name).write_bytes((HERE / name).read_bytes())
            (path / "outcomes.json").write_text("{}")
            with (
                patch.object(integration, "HERE", path),
                patch.object(
                    integration.sys, "argv", ["integration.py", "--require-release"]
                ),
                self.assertRaisesRegex(ValueError, "stale evidence: outcomes.json"),
            ):
                integration.main()

    def test_all_off(self):
        by_name = {r["event"]: r for r in rows(HERE / "host.csv")}
        for label in ("attach", "source", "return", "trip", "post-reset"):
            self.assertLess(float(by_name[label]["tip_V"]), 0.001)
            self.assertEqual(by_name[label]["pair"], "00")
            self.assertEqual(by_name[label]["feed"], "0")

    def test_new_device_source_and_aliases(self):
        src = rows(HERE / "sources.csv")
        parts = {r["ref"]: r["mpn"] for r in rows(HERE / "parts.csv")}
        for x in src:
            self.assertEqual(x["mpn"], parts[x["ref"]])
            self.assertRegex(x["sha256"], r"^[a-f0-9]{64}$")
            self.assertTrue(x["maker_pdf"].startswith("https://"))
        self.assertEqual(len([x for x in src if x["ref"] == "U16"]), 1)

    def test_signed_holds_and_corner_count(self):
        held = [
            (r["voc"], r["trial"], r["event"], float(r["cell_A"]))
            for r in rows(HERE / "charge.csv")
            if r["event"] in ("held", "restored")
        ]
        expected = [
            (v, kind, "held")
            for v in ("2.75", "3.6")
            for kind in ("cold-trip", "warm-trip")
        ]
        expected.append(("3.6", "status", "restored"))
        self.assertCountEqual([x[:3] for x in held], expected)
        self.assertTrue(all(x[3] > 0 for x in held))
        self.assertEqual(
            json.loads((HERE / "timing.json").read_text())["worst"]["cases"], 4096
        )

    def test_history_alone_is_insufficient(self):
        # Credit no loss of recorded history on release, even if pressure goes
        # low. That cannot block a first clock or replace a missed capture.
        from stop import Board

        pins = export(HERE)
        for used, early, expect, n in [
            (False, False, "11", 1),
            (True, False, "10", 1),
            (True, True, "11", 2),
        ]:
            b = Board(pins)
            b.step(0, 0)
            if used:
                b.step(1, 0, hold_memory=early)
            self.assertEqual(b.step(used, 1, hold_memory=early), "11" if used else "00")
            self.assertEqual(b.seen, used and not early)
            fault = {"U11.1": 1}
            b.step(used, 1, drive=fault)
            b.step(0, 1, drive=fault, hold_memory=True)
            b.step(1, 1, drive=fault)
            self.assertEqual((b.step(1, 1), b.triggers), (expect, n))

    def test_direct_clock_cannot_assume_an_order(self):
        # Hypothesis only: drive U8.11 directly from want. With want_n and
        # spent_n BOTH low, which stable outcomes could the NOR pair hold?
        from itertools import product

        p = export(HERE)
        self.assertEqual(p["U8.11"], p["U11.4"])  # real board uses ask
        for left, right in [
            ("U11.5", "U11.1"),
            ("U11.6", "U11.10"),
            ("U11.9", "U11.4"),
            ("U11.8", "U8.8"),
            ("U11.12", "U11.10"),
            ("U11.11", "U8.8"),
        ]:
            self.assertEqual(p[left], p[right])
        states = []
        for ask, blocked in product((0, 1), repeat=2):
            v = {p["U11.1"]: 0, p["U8.8"]: 0, p["U11.4"]: ask, p["U11.10"]: blocked}

            def nor(a, b, v=v):
                return int(not (v[p[a]] or v[p[b]]))

            if ask == nor("U11.5", "U11.6") and blocked == nor("U11.8", "U11.9"):
                states.append((ask, blocked, nor("U11.11", "U11.12")))
        self.assertEqual(states, [(0, 1, 0), (1, 0, 1)])
