"""Trace the public inputs and the resulting requests, never inferred output power."""

import unittest
from dataclasses import replace

from product import TICK_MS, Controller, Retained, Sample

REST = Sample(2482)
PUFF = replace(REST, gate=True)


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.memory = Retained(False)
        self.board = Controller(self.memory)
        self.tick = self.board.step

    def ready(self):
        self.assertTrue(self.tick(REST).locked)
        self.assertEqual(self.tick(REST, local="unlock").mode, "wait")
        self.assertEqual(self.tick(REST).mode, "idle")

    def drawing(self):
        self.ready()
        self.assertEqual(self.tick(PUFF).mode, "select")
        self.assertEqual(self.tick(PUFF).request, "draw")

    def test_locked_until_deliberate_unlock_at_rest(self):
        self.assertEqual(self.board.status.cause, "boot")
        self.assertTrue(self.tick(REST, local="unlock").locked)  # no prior rest
        self.assertTrue(self.tick(PUFF, local="unlock").locked)
        self.ready()
        for op in ("preheat", "fire", "draw", "service"):
            s = self.tick(REST, local=op)
            self.assertIn(s.result, ("unsupported", "forbidden"))
            self.assertEqual(s.request, "off")
        self.assertEqual(self.tick(REST, local="preheat").result, "unsupported")
        self.assertTrue(self.tick(PUFF, local="lock").locked)

    def test_unlock_cannot_feed_held_draw(self):
        self.tick(REST)
        self.assertFalse(self.tick(REST, local="unlock").locked)
        for _ in range(4):
            self.assertEqual(self.tick(PUFF).mode, "wait")
        self.assertEqual(self.tick(REST).mode, "idle")
        self.assertEqual(self.tick(PUFF).request, "off")
        self.assertEqual(self.tick(PUFF).request, "draw")
        self.assertEqual(self.tick(REST).mode, "wait")
        self.assertEqual(self.tick(PUFF).request, "off")

    def test_draw_limit_and_fresh_release(self):
        self.assertEqual(TICK_MS, 10)
        self.ready()
        self.assertEqual(self.tick(PUFF).mode, "select")
        for remaining in reversed(range(300)):
            s = self.tick(PUFF)
            self.assertEqual((s.request, s.left, s.draws), ("draw", remaining, 1))
            self.assertEqual(s.observed_power, "unknown")
        self.assertEqual(self.tick(PUFF).cause, "expired")
        for _ in range(300):
            self.assertEqual(self.tick(PUFF).mode, "wait")
        self.assertEqual(self.tick(REST).mode, "idle")
        self.assertEqual(self.tick(PUFF).mode, "select")
        self.assertEqual(self.tick(PUFF).draws, 2)

    def test_release_before_enable_and_cancel(self):
        self.ready()
        self.tick(PUFF)
        self.assertEqual(self.tick(REST).draws, 0)
        self.tick(REST)
        self.tick(PUFF)
        self.assertEqual(self.tick(PUFF).request, "draw")
        self.assertEqual(self.tick(PUFF, local="cancel").request, "off")
        self.assertEqual(self.tick(PUFF).mode, "wait")

    def test_presets_only_at_idle_and_no_silent_fallback(self):
        self.ready()
        self.assertEqual(self.tick(REST, local="middle").level, "middle")
        s = self.tick(Sample(2422), local="high")
        self.assertEqual((s.level, s.result), ("middle", "unavailable"))
        self.assertEqual(self.tick(Sample(2423), local="high").level, "high")
        s = self.tick(PUFF, local="low")
        self.assertEqual((s.request, s.level, s.result), ("off", "high", "busy"))
        self.assertEqual(self.tick(PUFF).request, "off")
        self.tick(REST)
        self.tick(PUFF)
        s = self.tick(PUFF, local="middle")
        self.assertEqual((s.level, s.result), ("high", "busy"))
        self.assertEqual(self.tick(replace(PUFF, pack=2108)).request, "draw")
        s = self.tick(replace(PUFF, pack=2107))
        self.assertEqual((s.mode, s.level, s.cause), ("locked", "high", "battery"))
        self.assertTrue(self.tick(PUFF).locked)

    def test_select_rechecks_start_margin(self):
        self.ready()
        self.tick(PUFF)
        self.assertTrue(self.tick(replace(PUFF, pack=2214)).locked)
        self.assertEqual(self.tick(PUFF).draws, 0)

    def test_reboot_strips_permission(self):
        self.drawing()
        self.board.reboot()
        self.assertTrue(self.board.status.locked)
        self.assertTrue(self.tick(PUFF).locked)
        self.ready()

    def test_refusals_never_freeze_the_timer_or_hide_release(self):
        self.drawing()
        for _ in range(300):
            last = self.tick(PUFF, local="preheat")
        self.assertEqual(last.mode, "wait")
        self.tick(REST)
        self.tick(PUFF)
        self.tick(PUFF)
        self.assertEqual(self.tick(REST, local="bogus").request, "off")

    def test_cable_thresholds_lock_and_discard_commands(self):
        clear = replace(REST, cc1=185, cc2=185, vbus=619)
        for name, code in (("cc1", 186), ("cc2", 186), ("vbus", 620), ("cc2", None)):
            with self.subTest(name=name, code=code):
                self.board.reboot()
                self.drawing()
                s = self.tick(replace(PUFF, **{name: code}), local="unlock")
                self.assertEqual((s.mode, s.request), ("locked", "off"))
                self.assertEqual(s.cable, "unknown" if code is None else "present")
                for _ in range(24):
                    self.assertTrue(self.tick(clear).locked)
                self.assertTrue(self.tick(PUFF).locked)  # interrupts the quiet interval
                for _ in range(24):
                    self.tick(clear)
                self.assertTrue(self.tick(clear, local="unlock").locked)
                for _ in range(25):
                    self.assertTrue(self.tick(clear).locked)
                self.assertEqual(self.tick(clear, local="unlock").mode, "wait")

    def test_adverse_or_unknown_input_locks(self):
        for name, value in (
            ("pack", True),
            ("pack", -1),
            ("pack", 4096),
            ("pack", None),
            ("cc1", False),
            ("cc2", -1),
            ("vbus", 4096),
            ("gate", None),
            ("hard_timeout", None),
            ("service", None),
            ("healthy", None),
            ("healthy", False),
            ("hard_timeout", True),
        ):
            with self.subTest(name=name, value=value):
                self.board.reboot()
                self.drawing()
                s = self.tick(replace(PUFF, **{name: value}), local="unlock")
                self.assertEqual((s.mode, s.request), ("locked", "off"))
                self.assertTrue(self.tick(REST).locked)
                self.assertTrue(self.tick(PUFF).locked)

    def test_hard_timeout_is_not_normal_expiry_or_service(self):
        self.drawing()
        s = self.tick(replace(PUFF, hard_timeout=True))
        self.assertEqual((s.mode, s.cause), ("locked", "hard"))
        self.ready()

    def test_severe_trip_persists_until_fresh_local_service(self):
        self.drawing()
        held = replace(REST, service=True)
        self.assertEqual(self.tick(replace(held, severe=True)).mode, "service")
        self.board.reboot()
        self.assertEqual(self.board.status.mode, "service")
        self.assertEqual(Controller(self.memory).status.mode, "service")
        for sample in (
            held,
            REST,
            replace(held, gate=True),
            held,
            REST,
            replace(held, healthy=False),
            held,
        ):
            self.assertEqual(self.tick(sample).mode, "service")
        self.assertEqual(self.tick(REST, local="unlock").mode, "service")
        self.assertEqual(self.tick(REST, local="service").mode, "service")
        self.assertEqual(self.tick(REST).mode, "service")
        s = self.tick(held, local="unlock")
        self.assertTrue(s.locked)
        self.assertNotEqual(s.result, "ok")
        self.tick(REST)
        self.assertEqual(self.tick(held).mode, "locked")
        self.assertEqual(Controller(self.memory).status.mode, "locked")
        self.ready()

    def test_unreadable_retention_or_severe_input_fails_closed(self):
        self.assertEqual(Controller(Retained()).status.mode, "service")
        self.assertEqual(Controller(Retained(0)).status.mode, "service")
        self.assertEqual(self.tick(replace(REST, severe=None)).mode, "service")
        self.board.reboot()
        self.assertEqual(self.tick(REST, local="unlock").mode, "service")

    def test_new_invalid_input_interrupts_post_cable_rest(self):
        self.tick(replace(REST, cc1=186))
        for _ in range(24):
            self.tick(REST)
        self.tick(replace(REST, gate=None))
        self.tick(REST)
        self.assertTrue(self.tick(REST, local="unlock").locked)

    def test_service_refuses_insufficient_pack_and_held_recovery(self):
        self.tick(replace(REST, severe=True))
        self.tick(REST)
        self.assertEqual(self.tick(Sample(0, service=True)).mode, "service")
        self.assertEqual(self.tick(replace(REST, service=True)).mode, "service")
        self.tick(REST)
        self.assertEqual(self.tick(replace(REST, service=True)).mode, "locked")

    def test_selection_maps_only_draw_phases_to_feedback_bits(self):
        for level, bits in (("low", "11"), ("middle", "01"), ("high", "00")):
            self.board.reboot()
            self.ready()
            self.assertIsNone(self.tick(REST, local=level).selection)
            self.assertEqual(self.tick(PUFF).selection, bits)
            self.assertEqual(self.tick(PUFF).selection, bits)
            self.assertIsNone(self.tick(REST).selection)


if __name__ == "__main__":
    unittest.main()
