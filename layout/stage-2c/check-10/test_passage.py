"""Negative controls are analytic test strips, not measurements of the display."""

import unittest

from passage import check_strip, chord, clearance


class Profile(unittest.TestCase):
    def test_actual_chord(self):
        l, r = chord(37.75)
        self.assertAlmostEqual(l, 7.65)
        self.assertAlmostEqual(r, 29.10)
        self.assertEqual(chord(38.65), (8.55, 28.2))
        self.assertIsNone(chord(38.6501))

    def test_tip_is_not_the_shoulder(self):
        self.assertTrue(check_strip(7.75, 7.75, 37.75, 0.175))
        self.assertFalse(check_strip(9.5, 10, 37.75, 0.9))
        self.assertFalse(check_strip(7.75, 12, 37.75, 0.175))
        self.assertFalse(check_strip(11, 11, 37.75, 0.01))
        self.assertFalse(check_strip(7.75, 7.75, 38.6, 0.175))
        self.assertFalse(check_strip(7.75, 7.75, 37.75, 0.175, allowance=2))

    def test_negative_or_nonnumeric_measurements(self):
        for v in (-1, 0, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                check_strip(v, 8, 37.75, 0.15)
        with self.assertRaises(ValueError):
            clearance(8, 9, 37.75, 0.2, -0.1)

    def test_lateral_edges_independent(self):
        self.assertTrue(check_strip(8, 11, 37.75, 0.175))
        self.assertFalse(check_strip(11, 8, 37.75, 0.175))


if __name__ == "__main__":
    unittest.main()
