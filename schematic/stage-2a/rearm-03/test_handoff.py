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
            set(outcomes) | {"START", "LINK", "AIR", "LOCAL", "TIMER", "RETRY"},
        )
        for key, x in items.items():
            self.assertEqual(x["decision"], "HOLD")
            self.assertTrue(all(x.values()))
            self.assertTrue((HERE / x["evidence"]).is_file(), key)
            for pin in x["model_pins"].split():
                ref, n = pin.split(".")
                net = pins[f"{NATIVE.get(ref, ref)}.{n}"]
                self.assertTrue(
                    net.startswith("unconnected-" if pin == "U4.1" else "/"), pin
                )
        for key, required in {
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
            {"base": 10, "expand": 25},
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
