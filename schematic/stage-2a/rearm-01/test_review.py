"""Replay the independent review on fresh exports. Pairs are U1.1/U7.3 commands."""

import unittest
from collections import deque
from copy import copy

from check import HERE, OLD, validate
from edges import Board, export


class StopReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins = export(HERE)
        cls.old = export(OLD)
        validate(cls.pins)

    def test_all_orders_of_port_indications(self):
        for pins, fault, expected in (
            (self.old, None, (56, 282, True)),
            (self.pins, None, (55, 276, False)),
            (self.pins, "U11.10", (55, 277, True)),
        ):
            with self.subTest(rearm="U11.10" in pins, fault=fault):
                self.assertEqual(self.search(pins, fault), expected)

    def search(self, pins, fault):
        """Count reachable state/phase pairs, transitions and any restart."""
        # One sink suffices for the settled clear level, even with overlap.
        sinks = ("U10.2", "U10.1", "U10.14")
        self.assertEqual({pins[s] for s in sinks}, {pins["U8.1"]})
        start = Board(pins)
        start.step(0, 0, force_low=fault)
        pending = deque([(start, (False,) * 5, "waiting")])
        seen = set()
        transitions = 0
        restart = False
        while pending:
            b, levels, phase = pending.popleft()
            key = (
                levels,
                phase,
                b.q,
                b.clock,
                tuple(b.logic.items()),
                b.timer_clear,
                b.window,
            )
            if key in seen:
                continue
            seen.add(key)
            # Toggle one of the five inputs. Only a live timer can expire.
            for i in range(6 if b.window else 5):
                new = tuple(not x if j == i else x for j, x in enumerate(levels))
                g, en, cc1, cc2, usb = new
                port = "cc1" if cc1 else "cc2" if cc2 else "usb" if usb else ""
                step = copy(b)  # Board.step replaces both state dictionaries.
                pair = step.step(g, en, port, expire=i == 5, force_low=fault)
                transitions += 1
                self.assertFalse(port and step.window)
                after = phase
                if not g:
                    after = "waiting"
                elif pair == "11":
                    restart |= phase == "stopped"
                    after = "active"
                elif phase == "active":
                    after = "stopped"
                if g and phase == "stopped":
                    self.assertEqual(step.triggers, b.triggers)
                pending.append((step, new, after))
        return len(seen), transitions, restart

    def test_reject_unknown_or_unfitted_fault(self):
        for pins, output in ((self.pins, "U11.1"), (self.old, "U11.10")):
            with self.subTest(output=output), self.assertRaises(ValueError):
                Board(pins).step(0, 0, force_low=output)

    def test_stuck_feedback_resumes_the_same_window(self):
        for fault, expected in ((None, ["00", "10"]), ("U11.10", ["01", "11"])):
            with self.subTest(fault=fault):
                b = Board(self.pins)
                trace = [
                    b.step(g, en, force_low=fault)
                    for g, en in ((0, 0), (1, 0), (1, 1), (1, 0), (1, 1))
                ]
                self.assertEqual(trace, ["00", "00", "11", *expected])
                self.assertEqual(b.step(1, 1, expire=True, force_low=fault), "10")
                self.assertEqual(b.step(1, 0, force_low=fault), "00")
                self.assertEqual(b.step(1, 1, force_low=fault), "10")
                self.assertEqual(b.triggers, 1)

    def test_false_release_allows_a_second_window(self):
        for expired in (False, True):
            for cause, arm, retry in (("usb", False, "10"), ("U10.13", True, "11")):
                with self.subTest(expired=expired, cause=cause):
                    b = Board(self.pins)
                    self.assertEqual(
                        [b.step(0, 0), b.step(1, 0), b.step(1, 1)], ["00", "00", "11"]
                    )
                    if expired:
                        self.assertEqual(b.step(1, 1, expire=True), "10")
                    self.assertEqual(b.step(1, 0), "00")
                    self.assertEqual(b.q, (True, True))
                    # Pressure never falls. Both pulses clear spent, but only
                    # a port veto clears the first flip-flop as well.
                    if cause == "usb":
                        self.assertEqual(b.step(1, 0, port="usb"), "00")
                    else:
                        self.assertEqual(b.step(1, 0, force_low=cause), "00")
                    self.assertEqual(b.q, (arm, False))
                    self.assertEqual(b.step(1, 0), "00")
                    self.assertEqual(b.triggers, 1)
                    self.assertEqual(b.step(1, 1), retry)
                    self.assertEqual(b.triggers, 2 if arm else 1)
