"""Do not confuse additional stable branches with additional fault inputs."""

import unittest
from collections import Counter, defaultdict

from check import HERE, export
from vectors import sweep


class Sweep(unittest.TestCase):
    def test_faults(self):
        for closed in (False, True):
            with self.subTest(closed=closed):
                self.cases(closed)

    def cases(self, closed):
        paths = defaultdict(list)
        points = sweep(export(HERE), closed=closed)
        self.assertEqual(
            {r["aperture"] for r in points}, {"closed" if closed else "open"}
        )
        for r in points:
            paths[r["pins"], r["value"], r["stop"]].append(r)
            self.assertNotIn("11", [r["cut"], r["held"]])
            self.assertTrue(
                all(r[k] == "00" for k in ("restored", "drop", "retry", "idle"))
            )
            self.assertTrue(
                all(
                    r[k + "_starts"] == r["failed_starts"]
                    for k in ("cut", "held", "restored", "drop", "retry", "idle")
                )
            )
            self.assertEqual(
                (r["fresh"], r["fresh_starts"]), ("11", r["failed_starts"] + 1)
            )
        self.assertEqual(Counter(len(v) for v in paths.values()), {1: 320, 2: 32})
        for branch in paths.values():
            self.assertCountEqual(
                [x["resolution"] for x in branch],
                ["settled"] if len(branch) == 1 else ["fresh", "seen"],
            )
            if len(branch) == 2:
                self.assertEqual(branch[0]["pins"], "U11.1 U11.4 U11.10 U11.13")
                for k in ("cut", "cut_starts", "held", "held_starts"):
                    self.assertEqual(branch[0][k], branch[1][k])
        cases = [v[0] for v in paths.values()]
        self.assertEqual(
            Counter(x["scope"] for x in cases), {"pin": 128, "package": 224}
        )
        self.assertEqual(Counter(x["failed_starts"] for x in cases), {1: 352})
        self.assertEqual(
            Counter(
                x["cut"]
                for x in cases
                if x["failed"] == "11" and x["failed_starts"] == 1
            ),
            {"00": 137, "10": 23, "01": 48},
        )
