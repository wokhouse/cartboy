"""Require a real start, two independent command observations and a fresh recovery."""

import unittest

from check import HERE, PRIOR, export, rows
from stop import Board, explore

PORTS = ("cc1", "cc2", "usb")


def started(pins, **options):
    b = Board(pins)
    assert b.step(0, 0, **options) == "00"
    assert b.step(1, 0, **options) == "00"
    assert b.step(1, 1, **options) == "11"
    assert b.triggers == 1
    return b


class Stops(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = export(HERE)

    def test_physical_pins(self):
        for demand in (*PORTS, ""):
            with self.subTest(stop=demand or "release"):
                b = started(self.p)
                self.assertEqual(b.step(bool(demand), 1, demand), "00")
                self.assertEqual(b.triggers, 1)
                self.assertTrue(b.v[self.p["U3.17"]])
                self.assertFalse(b.v[self.p["U1.1"]])

    def test_fail_only_the_inverted_output_during_run(self):
        for demand in (*PORTS, ""):
            for expired in (False, True):
                with self.subTest(stop=demand or "release", expired=expired):
                    b = started(self.p)
                    stuck = {"force_low": "U8.8"}
                    self.assertEqual(
                        b.step(1, 1, expire=expired, **stuck), "10" if expired else "11"
                    )
                    self.assertTrue(b.seen)
                    for hold in (True, False):
                        stop = b.step(
                            bool(demand), 1, demand, hold_memory=hold, **stuck
                        )
                        self.assertEqual((stop, b.triggers), ("10", 1))
                        self.assertFalse(b.q[1])
                        self.assertFalse(b.v[self.p["U9.3"]])
                        self.assertFalse(b.v[self.p["U9.2"]])
                        self.assertEqual(b.seen, hold or bool(demand))
                    self.assertEqual(b.step(1, 1, **stuck), "10")
                    self.assertEqual(b.step(1, 1), "00")
                    self.assert_no_retry(b)

    def assert_no_retry(self, b, **kwargs):
        for want in (0, 1):
            self.assertEqual((b.step(1, want, **kwargs), b.triggers), ("00", 1))
        b.step(0, 0, **kwargs)
        b.step(1, 0, **kwargs)
        self.assertEqual((b.step(1, 1, **kwargs), b.triggers), ("11", 2))

    def test_arbiter_without_air(self):
        b = Board(self.p)
        self.assertEqual(b.step(0, 1), "00")
        self.assertEqual(b.step(0, 1, force_low="U8.8"), "10")
        self.assertEqual(b.triggers, 0)
        self.assertEqual(b.step(1, 1, force_low="U8.8"), "10")
        self.assertEqual(b.triggers, 0)

    def test_individual_and_package_failures(self):
        from stop import packages

        for port in (*PORTS, ""):
            for pkg, forced in (
                ("U16", "1111"),
                ("U11", "1111"),
                ("U8", "1001"),
                ("U9", "1"),
            ):
                b = started(self.p)
                stuck = dict(zip(packages[pkg], map(int, forced), strict=True))
                self.assertEqual(b.step(1, 1, drive=stuck), "11")
                pair = b.step(bool(port), 1, port, drive=stuck)
                self.assertEqual(pair, "01" if pkg in ("U16", "U9") else "10")
                self.assertEqual(b.triggers, 1)
        for invalid in ({"U16.1": 1}, {"U11.10": 2}, {"U99.1": 0}, {"U8.13": 0}):
            with self.assertRaises(ValueError):
                started(self.p).step(1, 1, drive=invalid)

    def test_single_clear_and_retry(self):
        for pin in ("U11.13", "U8.13", "U10.13", "U16.11"):
            for expired in (False, True):
                b = started(self.p)
                if expired:
                    self.assertEqual(b.step(1, 1, expire=True), "10")
                # This is before any analog proof feedback. The U8.13 pulse
                # alone can leave the first grant and permit regulator-only retry.
                pulse = "10" if pin == "U16.11" else "00"
                recovered = "10" if pin in ("U11.13", "U16.11") else "00"
                self.assertEqual(b.step(1, 1, force_low=pin), pulse)
                self.assertEqual(b.step(1, 1), recovered)
                self.assertEqual(b.step(1, 0), "00")
                self.assertEqual(b.step(1, 1), "10" if pin == "U8.13" else "00")
                self.assertEqual(b.triggers, 1)
                b.step(0, 0)
                b.step(1, 0)
                self.assertEqual((b.step(1, 1), b.triggers), ("11", 2))

    def test_disable_then_captured_pulse(self):
        for expired in (False, True):
            b = started(self.p)
            if expired:
                self.assertEqual(b.step(1, 1, expire=True), "10")
            for pin in (None, "U10.13", None):
                self.assertEqual(b.step(1, 0, force_low=pin), "00")
                self.assertEqual(b.v[self.p["U10.13"]], pin is None)
            self.assert_no_retry(b)

    def test_replay_reachable_inputs(self):
        for opts in (
            {},
            {"open_clamp": True},
            {"open_backup": True},
            {"open_loss": True},
            {"force_low": "U11.10"},
        ):
            result = explore(self.p, **opts)
            self.assertEqual(result["miss"], 0, result)
            self.assertGreater(
                min(result[k] for k in ("fresh", "expiry", "overlap", "retry")), 0
            )

    def test_guard_is_not_a_new_grant(self):
        for opts in (
            {"open_clamp": True},
            {"open_backup": True},
            {"open_loss": True},
            {"force_low": "U11.10"},
        ):
            for key in PORTS:
                b = started(self.p, **opts)
                self.assertEqual(b.step(1, 1, key, **opts), "00")
                self.assertEqual(b.step(1, 1, **opts), "00")
                self.assert_no_retry(b, **opts)

    def test_no_early_history_credit(self):
        b = started(self.p, hold_memory=True)
        self.assertFalse(b.seen)
        b.step(1, 1)
        self.assertFalse(b.seen)
        b.step(1, 1, force_low="U16.11")
        self.assertEqual((b.step(1, 1), b.triggers), ("11", 2))

    def test_stale_history_after_expiry(self):
        b = started(self.p)
        self.assertEqual(b.step(1, 1, expire=True), "10")
        self.assertEqual((b.step(1, 1, force_low="U15.9"), b.triggers), ("11", 2))

    def test_prior_failures(self):
        cases = {(r["trial"], r["step"]): r for r in rows(PRIOR / "load.csv")}
        for demand in ("cc1", "cc2", "bus", "release"):
            old = cases[
                demand + "-spent-low", "release" if demand == "release" else "veto"
            ]
            self.assertEqual(old["pair"], "11")
            self.assertGreater(float(old["tip"]), 2)
            self.assertEqual(old["starts"], "2" if demand == "release" else "1")
