"""Drive the interface at scan boundaries. No physical peripherals or device code."""

import json
import unittest
from dataclasses import replace
from pathlib import Path

from link import Controller, Inputs, Service, packet

FIXTURE = json.loads(
    (
        Path(__file__).resolve().parents[3] / "bom/stage-2a/vape-14/results.json"
    ).read_text()
)["ngspice"]["paths"]


def electrical(key, **changes):
    data = FIXTURE[key]["adc_counts"]
    return replace(
        Inputs(
            allow_charge=True, **{k.removesuffix("_adc"): v for k, v in data.items()}
        ),
        **changes,
    )


class Link(unittest.TestCase):
    def setUp(self):
        self.d = Controller(42)
        self.rest = electrical("rest")
        self.draw = replace(self.rest, pressure=True)
        self.idle()

    def idle(self):
        for _ in range(22):
            self.d.tick(self.rest)

    def send(self, op, x=None):
        return self.d.tick(x or self.rest, packet(*self.d.challenge, op), menu=True)

    def armed(self):
        self.idle()
        self.assertTrue(self.send("unlock").accepted)
        self.idle()
        self.assertFalse(self.d.locked)

    def test_locked_no_pressure_start(self):
        self.assertFalse(self.d.tick(self.draw).request)
        self.assertFalse(self.send("unlock", self.draw).accepted)
        self.assertTrue(self.d.locked)

    def test_unplug_stays_locked(self):
        for v in [{"bus": 60}, {"cc1": 60}, {"cc2": 60}]:
            self.d.tick(self.rest)
            self.armed()
            self.d.tick(self.draw)
            self.assertEqual(self.d.tick(self.draw).request, "draw")
            self.assertFalse(self.d.tick(replace(self.draw, **v)).request)
            self.assertTrue(self.d.tick(self.draw).locked)
            self.assertFalse(self.d.tick(self.rest).request)

    def test_power_loss_and_reconnect(self):
        self.armed()
        self.send("high")
        self.idle()
        late = packet(*self.d.challenge, "low")
        self.d.tick(replace(self.draw, game=False))
        r = self.d.tick(replace(self.draw, game=False))
        self.assertEqual((r.request, r.level), ("draw", 2))
        self.assertFalse(self.d.tick(self.draw, late, menu=True).accepted)
        self.assertFalse(self.d.tick(self.rest).request)
        self.assertFalse(self.d.tick(replace(self.draw, control=False)).request)
        self.assertTrue(self.d.tick(self.draw).locked)
        self.assertFalse(self.d.tick(self.draw, late, menu=True).accepted)

    def test_menu_only(self):
        for unknown in ("fire", "draw", "power", "service", "fault_clear", "puff"):
            with self.assertRaises(ValueError):
                packet(*self.d.challenge, unknown)
        self.armed()
        self.assertFalse(self.send("unlock").accepted)
        self.assertTrue(self.send("middle").accepted)
        self.idle()
        self.d.tick(self.draw)
        r = self.send("high", self.draw)
        self.assertEqual((r.accepted, r.level, r.request), (False, 1, "draw"))
        self.assertFalse(self.send("lock", self.draw).request)
        self.assertTrue(self.d.locked)

    def test_cancel_rearm(self):
        self.armed()
        self.send("high")
        self.idle()
        self.assertTrue(self.send("preheat").accepted)
        r = self.send("poll")
        self.assertEqual((r.request, r.level, r.effective), ("preheat", 2, 0))
        self.assertFalse(self.send("cancel").request)
        self.assertFalse(self.d.tick(self.draw).request)
        self.assertFalse(self.d.tick(self.draw).request)
        self.idle()
        self.d.tick(self.draw)
        self.assertEqual(self.d.tick(self.draw).request, "draw")

    def test_preheat_stops_and_no_direct_handoff(self):
        self.armed()
        for cause in (
            "loss",
            "corrupt",
            "pressure",
            "usb",
            "reset",
            "battery",
            "service",
        ):
            with self.subTest(cause=cause):
                self.idle()
                if self.d.locked:
                    self.armed()
                self.assertTrue(self.send("preheat").accepted)
                self.assertEqual(self.send("poll").request, "preheat")
                x = {
                    "loss": self.rest,
                    "corrupt": self.rest,
                    "pressure": self.draw,
                    "usb": electrical("default"),
                    "reset": replace(self.rest, control=False),
                    "battery": replace(self.rest, pack=0),
                    "service": replace(self.rest, service=True),
                }[cause]
                if cause in ("loss", "corrupt"):
                    r = self.d.tick(
                        x, b"bad" if cause == "corrupt" else None, menu=True
                    )
                else:
                    r = self.send("poll", x)
                self.assertFalse(r.request)
                self.assertFalse(self.d.tick(self.draw).request)
                self.assertFalse(self.d.tick(self.draw).request)

    def test_deadlines_in_scans(self):
        self.armed()
        self.send("preheat")
        for i in range(100):
            self.assertEqual(self.send("preheat").request, "preheat", i)
        self.assertFalse(self.send("poll").request)
        self.idle()
        self.d.tick(self.draw)
        for i in range(200):
            self.assertEqual(self.d.tick(self.draw, b"x").request, "draw", i)
        for _ in range(220):
            self.assertFalse(self.d.tick(self.draw).request)

    def test_replay_and_future(self):
        session, slot = self.d.challenge
        future = packet(session, slot + 1, "unlock")
        self.assertFalse(self.d.tick(self.rest, future, menu=True).accepted)
        self.assertFalse(self.d.tick(self.rest, future, menu=True).accepted)
        frame = packet(*self.d.challenge, "unlock")
        self.assertTrue(self.d.tick(self.rest, frame, menu=True).accepted)
        self.assertFalse(self.d.tick(self.rest, frame, menu=True).accepted)
        self.assertFalse(self.d.tick(self.rest, frame[:-1], menu=True).accepted)
        stale = packet(*self.d.challenge, "preheat")
        self.d.tick(replace(self.rest, game=False))
        self.assertFalse(self.d.tick(self.rest, stale, menu=True).accepted)
        msg = packet(*self.d.challenge, "preheat")
        for i in range(len(msg)):
            raw = bytearray(packet(*self.d.challenge, "preheat"))
            raw[i] ^= 1
            self.assertFalse(self.d.tick(self.rest, bytes(raw), menu=True).accepted)
        self.idle()
        self.assertTrue(self.send("preheat").accepted)

    def test_charge_not_equal_to_presence(self):
        for key in ("cc1", "cc2"):
            for game in [False, True]:
                for _ in range(24):
                    r = self.d.tick(electrical(key, game=game))
                self.assertTrue(r.charge)
                self.assertTrue(r.locked)
                self.assertFalse(r.request)
                self.assertFalse(self.d.tick(electrical("default")).charge)
                self.assertFalse(self.d.tick(electrical(key, ts=0)).charge)
                self.assertFalse(self.d.tick(electrical(key, suspend=True)).charge)
                self.assertFalse(
                    self.d.tick(electrical(key, cc1=1084, cc2=1987)).charge
                )
                self.assertFalse(self.d.tick(electrical(key, valid=False)).charge)

    def test_pressure_event_when_locked(self):
        first = self.d.tick(self.draw)
        self.assertTrue(first.puff)
        self.assertFalse(first.request)
        self.assertFalse(self.d.tick(self.draw).puff)
        self.assertIsNone(first.observed_power)
        self.d.tick(self.rest)
        self.assertFalse(self.d.tick(replace(self.draw, game=False)).puff)
        self.assertFalse(self.d.tick(self.draw).puff)

    def test_storage_ownership_and_dirty_unplug(self):
        s = Service()
        self.assertFalse(s.enter("files", usb=True, quiescent=False))
        self.assertTrue(s.enter("files", usb=True, quiescent=True))
        self.assertEqual(s.card, "host")
        self.assertFalse(s.enter("game", usb=True, quiescent=True))
        s.leave("eject")
        self.assertEqual(s.card, "local")
        self.assertTrue(s.enter("files", usb=True, quiescent=True))
        s.leave("unplug")
        self.assertEqual(s.card, "check")
        self.assertFalse(s.enter("files", usb=True, quiescent=True))

    def test_updates_fail_closed(self):
        for mode in ("game", "controller"):
            for event in (
                "unplug",
                "reset",
                "control_loss",
                "game_loss",
                "wrong_image",
                "complete",
            ):
                s = Service()
                self.assertFalse(s.enter(mode, usb=True, quiescent=True))
                self.assertFalse(
                    s.enter(mode, usb=False, quiescent=True, isolated=True)
                )
                self.assertTrue(s.enter(mode, usb=True, quiescent=True, isolated=True))
                self.assertFalse(s.enter("files", usb=True, quiescent=True))
                if event == "complete":
                    import hashlib

                    data = Path(__file__).read_bytes()
                    s.verify(mode, data, len(data), hashlib.sha256(data).digest())
                else:
                    s.leave(event)
                self.assertEqual(
                    s.state, "locked" if event == "complete" else "recovery"
                )
                self.assertEqual(s.card, "local")
                self.assertTrue(s.locked)

    def test_dead_boot_held_and_drop_between_selection_and_request(self):
        self.armed()
        self.send("high")
        self.idle()
        self.assertFalse(self.d.tick(self.draw).request)
        self.assertFalse(self.d.tick(replace(self.draw, pack=1000)).request)
        self.assertTrue(self.d.locked)
        for _ in range(25):
            self.assertFalse(self.send("unlock", self.draw).accepted)
        self.armed()
        self.d.tick(self.draw)
        self.assertTrue(self.d.tick(self.draw).request)
        self.assertFalse(self.d.tick(replace(self.draw, valid=False), b"bad").request)

    def test_interval_after_cable(self):
        self.armed()
        self.d.tick(electrical("default"))
        for _ in range(19):
            self.assertFalse(self.send("unlock").accepted)
        self.d.tick(replace(self.rest, valid=False))
        self.assertFalse(self.send("unlock").accepted)
        self.idle()
        self.assertTrue(self.send("unlock").accepted)

    def test_refused_action_not_saved_for_later(self):
        self.armed()
        self.d.tick(self.draw)
        busy = packet(*self.d.challenge, "high")
        self.assertFalse(self.d.tick(self.draw, busy, menu=True).accepted)
        self.idle()
        self.assertFalse(self.d.tick(self.rest, busy, menu=True).accepted)
        self.assertEqual(self.d.level, 0)
        self.assertTrue(self.send("high").accepted)

    def test_update_image_acceptance(self):
        import hashlib

        payload = Path(__file__).read_bytes()
        digest = hashlib.sha256(payload).digest()
        for tag, buf in [
            ("game", payload),
            ("controller", payload[:-1]),
            ("controller", payload),
        ]:
            s = Service()
            s.enter("controller", usb=True, quiescent=True, isolated=True)
            s.verify(tag, buf, len(payload), digest)
            self.assertEqual(
                s.state,
                "locked" if tag == "controller" and buf == payload else "recovery",
            )

    def test_wire_reply(self):
        from link import sample_report

        self.armed()
        token = self.d.challenge
        request = packet(*token, "poll")
        reply = self.d.tick(self.draw, request, menu=True)
        self.assertTrue(hasattr(reply, "wire"))
        data = reply.wire()
        self.assertEqual(sample_report(data, token), reply)
        self.assertIsNone(sample_report(data, self.d.challenge))
        self.assertTrue(reply.puff)
        self.assertEqual(reply.battery, self.draw.pack)
        self.assertFalse(reply.cable)
        self.assertFalse(reply.fault)
        self.assertGreater(5, (len(request) + len(data)) * 10 * 1000 / 115200)
        for i in range(len(data)):
            bad = bytearray(data)
            bad[i] ^= 1
            self.assertIsNone(sample_report(bytes(bad), token))
        for stimulus in [
            electrical("cc2"),
            electrical("rest", valid=False),
            electrical("rest", fault=True),
        ]:
            r = self.d.tick(stimulus)
            self.assertEqual(sample_report(r.wire(), r.token), r)
        self.assertTrue(r.fault)
        self.assertTrue(r.locked)

    def test_charge_may_be_paused(self):
        for _ in range(25):
            r = self.d.tick(electrical("cc1"))
        self.assertTrue(r.charge)
        self.assertIn("allow_charge", Inputs.__annotations__)
        self.assertFalse(self.d.tick(electrical("cc1", allow_charge=False)).charge)
        self.assertFalse(self.d.tick(electrical("cc1")).charge)

    def test_bad_boolean_cannot_cause_pressure(self):
        self.armed()
        self.assertTrue(self.d.tick(replace(self.rest, pressure=2)).locked)

    def test_session_reset_never_replays_unlock(self):
        old = packet(*self.d.challenge, "unlock")
        self.d = Controller(43)
        self.idle()
        self.assertFalse(self.d.tick(self.rest, old, menu=True).accepted)
        self.assertTrue(self.d.locked)

    def test_untrusted_raw_commands_are_not_menu_actions(self):
        raw = packet(*self.d.challenge, "unlock")
        self.assertFalse(self.d.tick(self.rest, raw).accepted)
        self.assertTrue(self.d.locked)

    def test_rejected_next_epoch_cannot_become_valid(self):
        self.armed()
        stale = packet(self.d.epoch + 1, 0, "preheat")
        self.assertFalse(self.d.tick(self.rest, stale, menu=True).accepted)
        self.assertNotEqual(self.d.challenge, (43, 0))
        self.assertFalse(self.d.tick(self.rest, stale, menu=True).accepted)
        self.assertFalse(self.send("poll").request)

    def test_malformed_input_cannot_consume_another_boot_id(self):
        self.d = Controller(7)
        self.d.tick(self.rest, b"!")
        self.assertEqual(self.d.epoch, 7)
        self.idle()
        self.assertFalse(
            self.d.tick(self.rest, packet(8, self.d.slot, "unlock"), menu=True).accepted
        )

    def test_last_boot_id_and_slot(self):
        self.d = Controller((1 << 64) - 1)
        self.d.tick(replace(self.rest, game=False))
        self.assertEqual(len(self.d.tick(self.rest).wire()), 24)
        self.d.slot = (1 << 32) - 1
        for _ in range(3):
            r = self.send("unlock")
            self.assertEqual(len(r.wire()), 24)
            self.assertTrue(r.locked)
            self.assertFalse(r.accepted)

    def test_local_recovery_requires_isolation(self):
        import hashlib

        s = Service()
        s.enter("controller", usb=True, quiescent=True, isolated=True)
        s.leave("unplug")
        self.assertTrue(hasattr(s, "recover"))
        blob = Path(__file__).read_bytes()
        digest = hashlib.sha256(blob).digest()
        for local, off in [(False, True), (True, False)]:
            self.assertFalse(
                s.recover(
                    "controller", blob, len(blob), digest, local=local, isolated=off
                )
            )
        self.assertFalse(
            s.recover("game", blob, len(blob), digest, local=True, isolated=True)
        )
        self.assertFalse(
            s.recover(
                "controller", blob[:-1], len(blob), digest, local=True, isolated=True
            )
        )
        self.assertTrue(
            s.recover("controller", blob, len(blob), digest, local=True, isolated=True)
        )
        self.assertEqual(s.state, "locked")
        self.assertTrue(s.locked)

    def test_future_frame_and_rollover(self):
        self.armed()
        future = packet(42, self.d.slot + 500, "preheat")
        r = self.d.tick(self.rest, future, menu=True)
        self.assertFalse(r.accepted)
        for _ in range(502):
            self.assertFalse(self.d.tick(self.rest, future, menu=True).request)
        self.assertTrue(self.send("preheat").accepted)
        self.assertTrue(self.send("poll").request)
        self.d.slot = 0xFFFFFFFF
        self.assertFalse(self.send("poll").request)
        self.assertTrue(self.d.locked)
        for bad in (-1, True, 1 << 64):
            with self.assertRaises(ValueError):
                Controller(bad)

    def test_card_repair(self):
        s = Service()
        s.enter("files", usb=True, quiescent=True)
        s.leave("lost")
        self.assertFalse(s.media_check(clean=False))
        self.assertEqual(s.card, "check")
        self.assertTrue(s.media_check(clean=True))
        self.assertEqual(s.card, "local")

    def test_nonmenu_bytes_cannot_exhaust_slots_or_cancel_a_draw(self):
        self.armed()
        self.d.tick(self.draw)
        original = self.d.slot
        bogus = packet(self.d.epoch, 0xFFFFFFFF, "lock")
        r = self.d.tick(self.draw, bogus)
        self.assertFalse(r.accepted)
        self.assertEqual(r.request, "draw")
        self.assertEqual(self.d.slot, original + 1)
