import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import inspect39 as a
from shapely import box, LineString, Point


class Test(unittest.TestCase):
    def test_gap(self):
        left = LineString([(0, 0), (4, 0)])
        right = LineString([(1, 0.15), (5, 0.15)])
        m = left.buffer(0.05) | right.buffer(0.05)
        self.assertAlmostEqual(a.gap(left, right, 0.1, 0.1, m)[0], 0.05, 5)
        self.assertIsNone(a.gap(left, right, 0.1, 0.1, box(-1, -1, 6, 2)))
        self.assertIsNone(a.gap(left, right, 0.2, 0.2, m))

    def test_slot(self):
        self.assertEqual(a.slot(0.6, 0.8), (1.4, True))
        self.assertEqual(a.slot(0.6, 0.4), (1.0, False))

    def test_mount(self):
        self.assertAlmostEqual(a.room(Point(0, 0), box(2.8, 0, 4, 1), 2.75, 0.2), -0.15)

    def test_edge(self):
        self.assertEqual(a.edge((1, 0.2), (2, 0.2)), "parallel")
        self.assertEqual(a.edge((1, 0.2), (1, 0.9)), "normal")

    def test_cover(self):
        t = LineString([(1, 0), (3, 0)])
        m = box(0, -1, 4, 1)
        v = box(1.9, -1, 2.1, 1)
        self.assertAlmostEqual(a.loss(t, m - v, []), 0.2)
        self.assertAlmostEqual(a.loss(t, m - v, [(2, 0)]), 0)

    def test_strip(self):
        self.assertTrue(
            a.parallel(LineString([(0, 0), (2, 0)]), LineString([(3, 0.2), (1, 0.2)]))
        )
        self.assertFalse(
            a.parallel(LineString([(0, 0), (2, 0)]), LineString([(3, 0.2), (2, 0.2)]))
        )


if __name__ == "__main__":
    unittest.main()
