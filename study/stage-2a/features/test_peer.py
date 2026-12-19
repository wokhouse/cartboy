"""Exercise the virtual peer only through checked records and sampled inputs."""

import unittest
from dataclasses import replace

import cartlink as wire
from product import Controller, Retained, Sample

REST = Sample(2482)
PUFF = replace(REST, gate=True)


class PeerTests(unittest.TestCase):
    def setUp(self):
        self.c = Controller(Retained(False), "virtual")
        self.c.step(REST)
        self.c.connect()

    def make(self, op):
        session, slot, _ = wire.read_reply(self.c.reply)
        return wire.command(session, slot + 1, op)

    def tick(self, op="status", sample=REST):
        frame = self.make(op)
        expected = wire.read_command(frame)[:2]
        state = self.c.step(sample, frame=frame)
        self.assertEqual(wire.read_reply(self.c.reply), (*expected, state))
        return state

    def ready(self):
        self.assertEqual(self.tick("unlock").mode, "wait")
        self.assertEqual(self.tick().mode, "idle")

    def test_no_board_session_or_virtual_button_bypass(self):
        board = Controller(Retained(False))
        with self.assertRaises(ValueError):
            board.connect()
        self.assertIsNone(board.reply)
        self.assertTrue(board.step(REST, frame=self.make("unlock")).locked)
        self.assertEqual(self.c.step(REST, local="unlock").result, "forbidden")
        self.assertTrue(self.c.status.locked)
        with self.assertRaises(ValueError):
            Controller(Retained(False), "invalid")

    def test_corrupt_stale_skipped_and_duplicate_records(self):
        frame = self.make("unlock")
        self.assertEqual(self.c.step(REST, frame=frame + frame).result, "bad-frame")
        self.assertEqual(self.c.step(REST, frame=frame).result, "stale")
        delayed = self.make("unlock")
        self.tick()
        self.assertEqual(self.c.step(REST, frame=delayed).result, "stale")
        saved = self.make("unlock")
        self.c.connect()
        self.assertEqual(self.c.step(REST, frame=saved).result, "stale")
        self.assertTrue(self.c.status.locked)
        self.ready()
        change = self.make("high")
        self.assertEqual(self.c.step(REST, frame=change).level, "high")
        self.assertEqual(self.tick("middle").level, "middle")
        self.assertEqual(self.c.step(REST, frame=change).level, "middle")
        self.assertEqual(self.c.status.result, "stale")

    def test_reboot_invalidates_session(self):
        frame = self.make("unlock")
        self.c.reboot()
        self.assertIsNone(self.c.reply)
        self.assertEqual(self.c.step(REST, frame=frame).result, "no-link")
        self.c.connect()
        self.assertEqual(self.c.step(REST, frame=frame).result, "stale")
        self.assertTrue(self.tick().locked)

    def test_lost_peer_does_not_clear_lock_or_change_draw_setting(self):
        self.c.disconnect()
        self.assertTrue(self.c.step(PUFF).locked)
        self.c.step(REST)
        self.c.connect()
        self.ready()
        self.assertEqual(self.tick("middle").result, "ok")
        self.c.disconnect()
        self.assertEqual(self.c.step(PUFF).mode, "select")
        self.assertEqual(self.c.step(PUFF).request, "draw")
        self.c.connect()
        self.assertEqual(self.tick("high", PUFF).result, "busy")
        self.c.disconnect()
        self.assertEqual(self.c.step(PUFF).request, "draw")
        self.c.step(REST)
        self.c.connect()
        self.assertEqual(self.tick().level, "middle")
        self.assertEqual(self.tick().draws, 1)

    def test_missing_and_invalid_heartbeats_expire_session(self):
        self.ready()
        old = self.make("lock")
        self.c.step(REST)
        for _ in range(23):
            self.c.step(REST, frame=old)
        self.assertIsNotNone(self.c.reply)
        self.c.step(REST, frame=b"bad")
        self.assertIsNone(self.c.reply)
        self.assertFalse(self.c.status.locked)
        self.assertEqual(self.c.step(REST, frame=old).result, "no-link")

    def test_severe_cannot_be_cleared_by_any_wire_op(self):
        self.tick(sample=replace(REST, severe=True))
        self.c.reboot()
        self.c.connect()
        for op in wire.OPS:
            self.assertEqual(self.tick(op).mode, "service")
        self.tick()
        self.assertEqual(self.tick(sample=replace(REST, service=True)).mode, "locked")
        self.assertTrue(self.tick().locked)

    def test_refusal_cannot_take_effect_after_release(self):
        refused = self.make("unlock")
        self.assertEqual(self.c.step(PUFF, frame=refused).result, "busy")
        self.tick()
        self.assertEqual(self.c.step(REST, frame=refused).result, "stale")
        self.assertTrue(self.tick().locked)

    def test_preheat_is_fixed_finite_single_use_not_an_adjustable_level(self):
        self.assertEqual(self.tick("preheat").result, "locked")
        self.assertEqual(self.tick().request, "off")  # observe released controls
        self.ready()
        self.assertEqual(self.tick("high").level, "high")
        start = self.make("preheat")
        s = self.c.step(REST, frame=start)
        self.assertEqual((s.request, s.result, s.left), ("preheat", "ok", 99))
        self.assertIsNone(s.selection)
        s = self.c.step(REST, frame=start)
        self.assertEqual((s.result, s.left), ("stale", 98))
        for left in reversed(range(98)):
            s = self.tick("preheat")
            self.assertEqual(
                (s.request, s.left, s.level, s.result),
                ("preheat", left, "high", "busy"),
            )
        self.assertEqual(self.tick("preheat").mode, "wait")
        self.assertEqual(self.tick().mode, "idle")
        self.assertEqual(self.tick("preheat").result, "spent")
        self.c.connect()
        self.assertEqual(self.tick("preheat").result, "spent")
        self.assertTrue(self.tick("lock").locked)
        self.tick()
        self.ready()
        self.assertEqual(self.tick("preheat").request, "preheat")

    def test_cancel_pressure_and_link_loss_need_another_idle(self):
        for event in ("cancel", "pressure", "disconnect", "reconnect", "timeout"):
            with self.subTest(event=event):
                self.c.reboot()
                self.c.connect()
                self.tick()
                self.ready()
                self.assertEqual(self.tick("preheat").request, "preheat")
                if event == "cancel":
                    self.assertEqual(self.tick("cancel").result, "ok")
                elif event == "pressure":
                    self.tick(sample=PUFF)
                elif event == "disconnect":
                    self.c.disconnect()
                elif event == "reconnect":
                    self.c.connect()
                else:
                    for _ in range(24):
                        self.assertEqual(self.c.step(REST).request, "preheat")
                    self.c.step(REST)
                    self.assertIsNone(self.c.reply)
                self.assertEqual(self.c.status.request, "off")
                self.assertEqual(self.c.status.mode, "wait")
                for _ in range(3):
                    self.assertEqual(self.c.step(PUFF).mode, "wait")
                self.assertEqual(self.c.step(REST).mode, "idle")
                self.assertEqual(self.c.step(PUFF).mode, "select")
                self.assertEqual(self.c.step(PUFF).request, "draw")

    def test_preheat_refusal_is_not_deferred(self):
        self.ready()
        self.assertEqual(self.tick("preheat", PUFF).result, "busy")
        self.assertEqual(self.tick(sample=PUFF).request, "off")
        self.tick()
        self.assertEqual(self.tick("preheat", Sample(2214)).result, "unavailable")
        self.assertEqual(self.tick().request, "off")
        self.assertEqual(self.tick("preheat").request, "preheat")

    def test_adverse_conditions_interrupt_preheat(self):
        for condition in (
            {"cc1": 186},
            {"cc2": 186},
            {"vbus": 620},
            {"vbus": None},
            {"healthy": False},
            {"gate": None},
            {"hard_timeout": True},
            {"pack": 2044},
            {"severe": True},
            {},
        ):
            with self.subTest(condition=condition):
                c = Controller(Retained(False), "virtual")
                self.c = c
                c.connect()
                self.tick()
                self.ready()
                self.assertEqual(self.tick("preheat").request, "preheat")
                s = self.tick(
                    "status" if condition else "lock", replace(REST, **condition)
                )
                self.assertTrue(s.locked)
                self.assertEqual(s.request, "off")
                self.assertTrue(self.tick().locked)

    def test_future_record_cannot_be_replayed_when_its_slot_arrives(self):
        sid, slot, _ = wire.read_reply(self.c.reply)
        future = wire.command(sid, slot + 2, "unlock")
        self.assertEqual(self.c.step(REST, frame=future).result, "stale")
        self.assertTrue(self.c.step(REST, frame=future).locked)

    def test_slot_exhaustion_does_not_wrap_or_extend_preheat(self):
        self.ready()
        self.c.slot = wire.LAST - 1
        self.assertEqual(self.tick("preheat").request, "preheat")
        state = self.c.step(REST)
        self.assertIsNone(self.c.reply)
        self.assertEqual((state.mode, state.request), ("wait", "off"))


if __name__ == "__main__":
    unittest.main()
