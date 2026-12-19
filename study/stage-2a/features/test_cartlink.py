"""Wire contract: exactly one complete, checked record per sample."""

import unittest
from binascii import crc_hqx

import cartlink as wire


class CodecTests(unittest.TestCase):
    def test_commands(self):
        for op in (
            "status",
            "lock",
            "unlock",
            "low",
            "middle",
            "high",
            "preheat",
            "cancel",
        ):
            packet = wire.command(7, 1, op)
            self.assertEqual(len(packet), 17)
            self.assertEqual(wire.read_command(packet), (7, 1, op))
        for op in ("service", "fire", "draw", "game", "preheat 20", "unlock\x00"):
            with self.assertRaises(ValueError):
                wire.command(7, 1, op)

    def test_reply(self):
        s = wire.Status("draw", "middle", "none", "none", "busy", 2400, 2, 112)
        raw = wire.reply(1, 0xFFFFFFFF, s)
        self.assertEqual(wire.read_reply(raw), (1, 0xFFFFFFFF, s))
        self.assertEqual(
            (s.locked, s.request, s.observed_power), (False, "draw", "unknown")
        )
        with self.assertRaises(ValueError):
            wire.read_command(raw)
        with self.assertRaises(ValueError):
            wire.read_reply(raw[:-1])

    def test_bad_bounds_or_corruption(self):
        good = wire.command(7, 1, "unlock")
        for sid, slot in ((0, 1), (-1, 1), (2**64, 1), (7, 0), (7, 2**32)):
            with self.assertRaises(ValueError):
                wire.command(sid, slot, "lock")
        for packet in (None, "text", b"", good[:-1], good + good, b"x" * 10**5):
            with self.assertRaises(ValueError):
                wire.read_command(packet)
        for i in range(len(good)):
            bad = bytearray(good)
            bad[i] ^= 1
            with self.assertRaises(ValueError):
                wire.read_command(bytes(bad))

    def test_unknown_opcode_and_wrong_version_even_with_valid_check(self):
        body = wire.command(4, 1, "status")[:-2]
        for bad in (body[:-1] + b"\xff", b"Q2" + body[2:], b"S1" + body[2:]):
            with self.assertRaises(ValueError):
                wire.read_command(bad + crc_hqx(bad, 0xFFFF).to_bytes(2, "big"))

    def test_invalid_status_payload(self):
        s = wire.Status("idle", "low", "none", "none", "ok", 2287, 0, 0)
        for battery in (-2, 4096):
            with self.assertRaises(ValueError):
                wire.reply(1, 0, s._replace(battery=battery))
        body = wire.reply(1, 0, s)[:-2]
        for position in (14, 15, 16, 17, 18, -1):
            bad = bytearray(body)
            bad[position] = 255
            with self.assertRaises(ValueError):
                wire.read_reply(bytes(bad) + crc_hqx(bad, 0xFFFF).to_bytes(2, "big"))


if __name__ == "__main__":
    unittest.main()
