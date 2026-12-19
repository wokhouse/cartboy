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
            path = (HERE / x["evidence"]).resolve()
            self.assertTrue(path.is_relative_to(HERE.parents[2]), key)
            self.assertTrue(path.is_file() and path.stat().st_size > 0, key)
            for pin in x["model_pins"].split():
                ref, n = pin.split(".")
                net = pins[f"{NATIVE.get(ref, ref)}.{n}"]
                self.assertTrue(
                    net.startswith("unconnected-" if pin == "U4.1" else "/"), pin
                )
        for key, required in {
            "IDLE": "U3.17 U11.1 U11.4 U8.2 U8.3 U8.11 U8.9 U1.1 U7.3",
            "PACKAGE": "U8.4 U8.6 U8.8 U8.9 U16.11 U15.13 U12.7 U3.17 U7.3",
            "USB": "U16.1 U16.2 U16.11 U11.13 U1.1 U7.3",
            "CHARGE": "U14.A1 U14.A2 U14.B2 U5.4 U15.3 U15.5 U3.4 U15.2 U18.8 U18.1 U18.11 U18.13 U18.3 U18.5 Q1.2 Q3.3 Q4.1",
            "LOCAL": "P+.1 U12.1 R24.1 C23.1 P-.1 R32.1 R32.2 U17.1 U17.2 U17.5 U17.6",
            "TIMER": "U9.1 U9.2 U9.3 U9.9 U9.10 U9.11 U9.13 U15.9 U15.13 U11.1 U16.6 U17.14 R38.1 C32.1",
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
            {"base": 10, "expand": 27},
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
            for name in ("host.csv", "load.csv", "outcomes.json", "parts.csv"):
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
            and r["trial"] in ("warm-trip", "cold-trip", "status")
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
            json.loads((HERE / "timing.json").read_text())["worst"]["cases"], 32768
        )

    def test_guard_and_signed_feed(self):
        raw = rows(HERE / "guard.csv")
        cases = {(r["voc"], r["trial"], r["event"]): r for r in raw}
        self.assertEqual(len(cases), len(raw))
        for v in ("2.75", "3.6"):
            for trip in ("cold", "hot"):
                for tag in ("trip", "retry", "reboot"):
                    row = cases[v, trip, tag]
                    self.assertEqual(row["mode"], "service")
                    self.assertEqual(row["marker"], "dirty")
                    self.assertLess(float(row["feed_V"]), 0.1)
                    self.assertGreater(float(row["cell_A"]), 0)
        denied = [r for r in rows(HERE / "charge.csv") if r["event"] == "refused"]
        self.assertEqual(len(denied), 8)
        self.assertTrue(all(x["pre_ok"] == "0" for x in denied))

    def test_no_ambiguous_counts(self):
        seen = {}
        for r in rows(HERE / "vectors.csv"):
            key = (r["aperture"], r["pins"], r["value"], r["stop"])
            pre = tuple(r[x] for x in ("scope", "failed", "failed_starts"))
            self.assertEqual(pre, seen.setdefault(key, pre))
            for label in ("cut", "held"):
                self.assertIn(r[label], {"00", "10", "01"})
        self.assertEqual(len(seen), 704)

    def test_separate_insertion_from_repair(self):
        fault = json.loads((HERE / "outcomes.json").read_text())["FAULT"]
        self.assertEqual(fault["starts_before_false_rest"], 1)
        self.assertEqual(fault["extra_starts_on_false_rest"], 0)
        self.assertEqual(fault["timer_starts_during_false_rest"], 1)
        self.assertLess(fault["idle_recovery_V"], 0.001)

    def test_filter_result(self):
        data = json.loads((HERE / "timing.json").read_text())
        self.assertLess(
            data["passive"]["lost_9ms_mV"], data["current"]["min_floor_A"] * 30
        )
        self.assertGreater(
            data["passive"]["open_1ms_mV"], data["current"]["max_floor_A"] * 30
        )
        self.assertIsNone(data["limits"]["qualified_ms"])

    def test_cost_and_scope(self):
        self.assertEqual(len(rows(HERE / "load.csv")), 383)
        self.assertEqual(len({x["trial"] for x in rows(HERE / "load.csv")}), 56)
        self.assertTrue(
            all(x["decision"] == "HOLD" for x in rows(HERE / "fixture.csv"))
        )
        self.assertEqual(len(rows(HERE / "parts.csv")), 109)
        self.assertEqual(len(rows(HERE / "pricing.csv")), 37)
        self.assertFalse(any(HERE.glob("*.kicad_pcb")))
