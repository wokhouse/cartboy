"""The held 04 control must actually fail before crediting the new wiring."""

import re
import subprocess
import sys
import unittest

from check import HERE, PRIOR, export, index, land, rows, validate


class Capture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = export(HERE)

    def test_controls(self):
        previous = export(PRIOR)
        with self.assertRaisesRegex(AssertionError, "numbered terminal set"):
            validate(previous)
        with self.assertRaises(ValueError):
            land(HERE, "../../rearm-02/Trial65.pretty/Lead")
        samples = rows(HERE / "terminals.csv")
        board = next(x for x in samples if x["kind"] == "board")
        bare = next(x for x in samples if x["kind"] == "bare")
        board["kind"], bare["kind"] = bare["kind"], board["kind"]
        with self.assertRaisesRegex(ValueError, "kind"):
            index(samples)
        r = subprocess.run(
            [sys.executable, "-B", "-O", "-c", "import check"],
            cwd=HERE,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(b"enable assertions", r.stderr)

    def test_numbered_partition(self):
        validate(self.p)
        for pin, net in [
            ("U14.A2", "/vinchg"),
            ("U16.1", "/armed"),
            ("U16.11", "/en"),
            ("U1.1", "/want"),
            ("U9.3", "/en"),
            ("U12.13", "/feed"),
            ("R24.1", "/out"),
            ("U13.5", "/usb"),
        ]:
            with self.assertRaisesRegex(ValueError, "^" + re.escape(pin) + ":"):
                validate({**self.p, pin: net})

    def test_backup_sink(self):
        p = self.p
        self.assertEqual(
            {k for k, v in p.items() if v == p["U8.13"]},
            {"RN5.5", "Q2.3", "U8.13", "U12.2", "U16.13"},
        )
        self.assertEqual(p["U12.5"], p["U8.6"])
        self.assertEqual(p["U12.4"], p["U10.10"])

    def test_lead_not_enable(self):
        p = self.p
        self.assertIn("R24.1", {k for k, v in p.items() if v == p["P1.1"]})
        self.assertEqual(p["R25.1"], p["U8.8"])
        self.assertEqual(
            {p[i] for i in ("R24.2", "R25.2", "C23.1", "U12.7")}, {"/proof"}
        )
        self.assertEqual(p["U12.1"], p["U8.4"])
        self.assertEqual(p["U12.6"], p["RN6.3"])

    def test_feed_and_bootstrap(self):
        p = self.p
        self.assertNotEqual(p["J1.2"], p["U5.10"])
        self.assertEqual(p["U14.A1"], p["U5.10"])
        self.assertEqual(p["U14.A2"], p["J1.2"])
        self.assertEqual(p["U13.3"], p["J1.2"])
        self.assertEqual(p["U13.6"], p["U5.1"])
        self.assertEqual(
            {p[k] for k in ("U6.5", "U6.6", "U6.8", "U13.2", "U13.7")}, {"/aux"}
        )
        self.assertEqual(p["U13.4"], p["U13.1"])
        self.assertEqual(p["U13.5"], p["U13.1"])
        self.assertEqual(
            {p[k] for k in ("U5.6", "J2.2", "R27.2", "U12.8", "U12.11")}, {"/ts"}
        )
        self.assertEqual(p["R27.1"], p["U3.24"])
        self.assertNotEqual(p["U12.13"], p["U14.B2"])
        self.assertEqual(
            {p[k] for k in ("U12.13", "U12.14", "U15.1", "U13.8", "RN4.5", "R28.1")},
            {"/eligible"},
        )
        self.assertEqual(
            {p[k] for k in ("U15.5", "U3.4", "U14.B2", "R30.1")}, {"/feed"}
        )
        self.assertEqual(p["U3.23"], p["RN4.4"])
        self.assertNotEqual(p["U3.23"], p["Q1.1"])
        self.assertEqual(p["U3.27"], p["U15.3"])

    def test_raw_edge(self):
        p = self.p
        for pin in ("U8.2", "U8.11", "U15.11", "RN1.1", "U11.2", "U11.5", "R22.1"):
            self.assertEqual(p[pin], p["U3.17"], pin)
        self.assertEqual(p["U8.1"], "/v33")
        self.assertEqual(p["U9.1"], p["U11.13"])
        self.assertEqual(p["U9.2"], p["U16.6"])
        self.assertEqual(p["U9.3"], p["U15.13"])
        self.assertEqual(p["U9.3"], p["U16.11"])
        self.assertNotEqual(p["U15.13"], p["U8.13"])
        self.assertEqual(p["U9.5"], p["U7.3"])
        self.assertEqual(p["U1.1"], p["U8.9"])
        self.assertEqual(p["U1.1"], p["RN1.2"])
        self.assertFalse({"R31.1", "C28.1"} & p.keys())

    def test_loss_and_feedback(self):
        p = self.p
        for x, y in (
            ("U11.6", "U15.8"),
            ("U11.8", "U9.5"),
            ("Q2.1", "U11.4"),
            ("U11.9", "U11.13"),
            ("U11.11", "U11.1"),
            ("U11.3", "U4.2"),
            ("U11.12", "U11.10"),
            ("U16.13", "U8.13"),
            ("U16.1", "U10.14"),
            ("U16.2", "U4.2"),
            ("U16.4", "U8.9"),
            ("U16.5", "U15.9"),
            ("U16.9", "U16.3"),
            ("U16.10", "U8.6"),
            ("U16.12", "U16.8"),
            ("U15.12", "U8.6"),
            ("U8.12", "U8.6"),
        ):
            self.assertEqual(p[x], p[y], x)

    def test_width(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "test.csv"
            for raw in ("a,a\n1,2", "a,b\n1,2,3", "a,b\n1"):
                path.write_text(raw)
                with self.assertRaises(ValueError):
                    rows(path)
