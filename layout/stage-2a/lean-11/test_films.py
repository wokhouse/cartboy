"""Negative controls on text records. Does not touch a project or a machine."""

import unittest
from pathlib import Path


class Delivery(unittest.TestCase):
    def test_bores(self):
        self.assertTrue(
            Path(__file__).with_name("process.py").is_file(), "no Excellon readback"
        )
        from process import tools

        sample = "M48\nMETRIC\nT1C0.500\n%\nG90\nG05\nT1\nX162.1Y-94.71\nM30"
        self.assertEqual(tools(sample), [(32.1, 9.71, 0.50, 0.50)])
        for bad in [
            sample.replace("G90", "G91"),
            sample.replace("T1C", "T2C"),
            sample.replace("METRIC", "INCH"),
            sample.replace("M30", "X162.1Y-94.71\nM30"),
        ]:
            with self.assertRaises((AssertionError, ValueError)):
                tools(bad)

    def test_film_control(self):
        self.assertTrue(
            Path(__file__).with_name("process.py").is_file(), "no production film check"
        )
        from process import geometry

        self.assertNotEqual(geometry("X100Y100D03*"), geometry("X101Y100D03*"))
        self.assertEqual(geometry("%TF.CreationDate,2020*%\nG01*"), geometry("G01*"))

    def test_setback(self):
        from review import edge_clearance
        from contract import parts

        fixture = {key: {"body": [3, 4, 4, 6]} for key in parts}
        fixture["J1"] = {"body": [9, 38, 13, 44.5]}
        self.assertEqual(edge_clearance(fixture)["J1"], -0.5)
        for key in ["C37", "D1", "R22", "U7"]:
            moved = {**fixture, key: {"body": [1.5, 6, 3, 7]}}
            with self.assertRaises(AssertionError):
                edge_clearance(moved)

    def test_slot(self):
        from process import tools

        valid = "M48\nMETRIC\nT2C0.600\n%\nG90\nG05\nT2\nX137.275Y-122.16G85X137.275Y-123.26\nM30"
        self.assertEqual(tools(valid), [(7.275, 37.71, 0.6, 1.7)])
        with self.assertRaises(AssertionError):
            tools(valid.replace("G85X137.275", "G85X137.270"))
