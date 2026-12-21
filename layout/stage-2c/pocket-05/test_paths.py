import copy
import csv
import json
import unittest
from pathlib import Path


def load(name):
    return json.loads(Path(name).read_text())


def rows(name):
    return list(csv.DictReader(Path(name).read_text().splitlines()))


class Paths(unittest.TestCase):
    def test_crossing(self):
        from margins import assess

        raw = load("windows.json")
        checks = assess(raw)
        self.assertEqual(len(checks), 4)
        for r in checks[:2]:
            self.assertGreaterEqual(r["width_mm"], 1.8)
        for case in ["oversize", "in_pad", "wrong_length"]:
            changed = copy.deepcopy(raw)
            if case == "oversize":
                changed["out"]["width"] = 4.2
            if case == "in_pad":
                changed["out"]["window"] = [4.6, 15.7, 5.2, 17.1]
            if case == "wrong_length":
                changed["out"]["surface"] = 0.1
            with self.assertRaises(AssertionError):
                assess(changed)

    def test_transfer(self):
        from corridor import validate

        data = load("inner.json")
        self.assertEqual(len(data), 2)
        validate(data)
        self.assertEqual([row["layer"] for row in data], ["In2.Cu", "In1.Cu"])
        together = copy.deepcopy(data)
        together[0]["layer"] = together[1]["layer"]
        with self.assertRaises(AssertionError):
            validate(together)
        for lane in data:
            self.assertGreaterEqual(lane["inner_width"], 1.6)
            bad = copy.deepcopy(data)
            bad[0]["end"] = bad[1]["end"]
            with self.assertRaises(AssertionError):
                validate(bad)

    def test_before_after(self):
        links = rows("links.csv")
        nets = rows("changes.csv")
        self.assertEqual(len(nets), 106)
        self.assertGreater(len(links), 15)
        self.assertEqual(len(rows("moves.csv")), 135)
        checks = {j["from"] + " " + j["to"]: j for j in links}
        for a in ["J102.1 U2.10", "J102.3 C18.2", "U104.2 U103.20", "J102.1 U105.2"]:
            self.assertGreater(float(checks[a]["old_mm"]), float(checks[a]["new_mm"]))
        self.assertGreater(
            float(checks["J102.3 C101.2"]["new_mm"]),
            float(checks["J102.3 C101.2"]["old_mm"]),
        )
