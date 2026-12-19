"""The held 06 control must actually fail before crediting the new wiring."""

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
            ("U9.11", "/clear"),
            ("P2.1", "/0"),
            ("U17.10", "/third"),
            ("R39.1", "/prime"),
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
        self.assertEqual(p["R40.1"], p["U3.24"])
        self.assertEqual(p["R27.1"], p["U17.13"])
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

    def test_charge_credit(self):
        p = self.p
        for group in (
            "U18.1 U15.1 U12.13 U12.14",
            "U15.2 U18.8",
            "U18.11 U3.27 U15.3",
            "U18.2 U15.5 U14.B2 Q4.1",
            "U18.13 U3.23",
            "U18.3 U3.21 Q1.1",
            "U18.5 Q3.1 R43.1",
            "Q3.3 Q1.2",
            "Q4.3 U17.13 R40.2",
            "Q1.3 U5.4",
            "Q3.2 Q4.2 R43.2 C34.2 TP01.1",
            "U18.4 U18.10 U18.12 U18.14 C34.1 U3.6",
        ):
            self.assertEqual(len({p[x] for x in group.split()}), 1, group)
        self.assertNotEqual(p["Q1.2"], p["Q3.2"])
        self.assertNotEqual(p["U18.8"], p["U3.6"])
        for pin, net in [
            ("Q1.2", "/0"),
            ("U15.2", "/v33"),
            ("U18.3", "/grant"),
            ("U18.13", "/eligible"),
            ("Q4.1", "/request"),
        ]:
            with self.assertRaisesRegex(ValueError, "^" + re.escape(pin) + ":"):
                validate({**p, pin: net})

    def test_raw_edge(self):
        p = self.p
        for pin in ("U8.2", "U8.11", "U15.11", "RN1.1", "U11.2", "U11.5", "R22.1"):
            self.assertEqual(p[pin], p["U3.17"], pin)
        self.assertEqual(p["U8.1"], "/v33")
        self.assertEqual(p["U9.9"], p["U11.13"])
        self.assertEqual(p["U9.10"], p["U16.8"])
        self.assertEqual(p["U9.11"], p["U15.13"])
        self.assertEqual(p["U9.11"], p["U16.11"])
        self.assertNotEqual(p["U15.13"], p["U8.13"])
        self.assertEqual(p["U9.5"], p["U7.3"])
        self.assertEqual(p["U1.1"], p["U8.9"])
        self.assertEqual(p["U1.1"], p["RN1.2"])
        self.assertEqual(p["U9.2"], p["U3.17"])
        self.assertEqual((p["U9.1"], p["U9.3"]), ("/0", "/v33"))
        self.assertEqual(p["U9.13"], p["U16.9"])
        self.assertEqual(p["U9.15"], p["C31.1"])
        self.assertEqual(p["U9.14"], p["C31.2"])
        self.assertEqual(p["R31.2"], p["U9.15"])

    def test_current_and_backstop(self):
        p = self.p
        for names in (
            "P2.1 R32.1 R35.1 U17.6",
            "U17.1 U17.2 U17.14 U8.4 U16.1",
            "U17.8 R38.2 C32.1",
            "U17.9 RN5.8",
            "R38.1 U4.2",
            "U17.7 U10.5",
            "U17.5 R34.2 R35.2",
            "U17.4 R36.2 R37.1",
            "U17.10 R41.2 R42.1",
            "U17.13 R27.1 R39.1 R40.2",
            "U17.11 RN5.7",
            "R41.1 U5.10",
        ):
            self.assertEqual(len({p[x] for x in names.split()}), 1, names)
        self.assertNotEqual(p["P2.1"], p["TP01.1"])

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
            ("U16.9", "U9.13"),
            ("U16.10", "U16.6"),
            ("U16.12", "U16.3"),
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
