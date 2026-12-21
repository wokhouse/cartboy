"""Independent controls; run in a regenerated 2c.08 workspace, never in the board tree."""

import json
import unittest
from pathlib import Path

from preflight import (
    aperture,
    contact,
    get_parts,
    identity,
    permission,
    referenced,
    stock,
)
from shapely import LineString, Point, box


class Gate(unittest.TestCase):
    def test_original_stencil_rejected(self):
        with self.assertRaises(ValueError):
            aperture(0.30, 1.30)
        aperture(0.25, 1.30)
        with self.assertRaises(ValueError):
            aperture(0.25, 1.25)

    def test_broken_ground(self):
        via = Point(1, 0)
        path = LineString([(1, 0), (10, 0)])
        plane = box(0, -2, 11, 2).difference(via.buffer(0.465))
        referenced(plane, path, via)
        for cut in (box(2, -1, 2.001, 1), box(5, 0.05, 6, 1)):
            with self.assertRaises(ValueError):
                referenced(plane.difference(cut), path, via)

    def test_no_replacement_or_addition(self):
        parts = get_parts("parts.csv")
        identity(parts, parts)
        for edit in [
            dict(parts, X1=parts["U1"]),
            dict(parts, U1=parts["U2"]),
            dict(parts, R10=parts["R9"]),
        ]:
            with self.assertRaises(ValueError):
                identity(parts, edit)

    def test_catalog_fail_closed(self):
        parts = get_parts("parts.csv")
        lib = [
            json.loads(a)
            for a in (Path(__file__).parent / "evidence/01-parts.jsonl")
            .read_text()
            .splitlines()
        ]
        for k, v in [
            ("stock_search", 0),
            ("mpn", "unknown"),
            ("tiers", []),
            ("stock_floor", 0),
            ("refs", []),
        ]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                stock([dict(lib[0], **{k: v}), *lib[1:]], parts)

    def test_charge_ambiguity(self):
        # No certainty of powered-off status from a high idle sample, even after 20 scans.
        self.assertEqual(contact("isolated"), contact("powered_idle"))
        self.assertNotEqual(contact("low"), contact("isolated"))
        for state in ("isolated", "powered_idle", "low"):
            self.assertFalse(permission([contact(state)] * 20))


if __name__ == "__main__":
    unittest.main()
