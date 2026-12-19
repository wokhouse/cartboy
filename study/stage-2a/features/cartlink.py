"""Two fixed-size records for the simulated peer. No transport or buffering."""

from binascii import crc_hqx
from struct import Struct
from typing import NamedTuple

LEVELS = ("low", "middle", "high")
OPS = ("status", "lock", "unlock", *LEVELS, "preheat", "cancel")
MODES = ("locked", "service", "wait", "idle", "select", "draw", "preheat")
CABLE = ("none", "present", "unknown")
CAUSES = (
    "none",
    "boot",
    "lock",
    "severe",
    "serviced",
    "hard",
    "cable",
    "quiet",
    "unsafe",
    "unknown",
    "battery",
    "release",
    "expired",
    "cancel",
    "link",
    "puff",
)
RESULTS = (
    "none",
    "ok",
    "unsupported",
    "locked",
    "busy",
    "unavailable",
    "veto",
    "service",
    "spent",
    "bad-frame",
    "stale",
    "no-link",
    "forbidden",
)
CODES = (MODES, LEVELS, CABLE, CAUSES, RESULTS)
QUERY = Struct(">2sQIB")
REPORT = Struct(">2sQI5BhIHB")
LAST = 0xFFFFFFFF


class Status(NamedTuple):
    mode: str
    level: str
    cable: str
    cause: str
    result: str
    battery: int
    draws: int
    left: int
    observed_power: str = "unknown"

    @property
    def locked(self):
        return self.mode in ("locked", "service")

    @property
    def selection(self):
        if self.mode in ("select", "draw"):
            return {"low": "11", "middle": "01", "high": "00"}[self.level]
        return None

    @property
    def request(self):
        return self.mode if self.mode in ("draw", "preheat") else "off"


def _seal(body):
    return body + crc_hqx(body, 0xFFFF).to_bytes(2, "big")


def _read(fmt, tag, frame):
    if type(frame) is not bytes or len(frame) != fmt.size + 2:
        raise ValueError("record length")
    if frame[:2] != tag or _seal(frame[:-2]) != frame:
        raise ValueError("record tag or check")
    return fmt.unpack(frame[:-2])[1:]


def _address(session, slot, first):
    if not (
        type(session) is int
        and 0 < session < 2**64
        and type(slot) is int
        and first <= slot <= LAST
    ):
        raise ValueError("session or slot")


def command(session, slot, op):
    _address(session, slot, 1)
    return _seal(QUERY.pack(b"Q1", session, slot, OPS.index(op)))


def read_command(frame):
    session, slot, code = _read(QUERY, b"Q1", frame)
    _address(session, slot, 1)
    if code >= len(OPS):
        raise ValueError("opcode")
    return session, slot, OPS[code]


def reply(session, slot, status):
    _address(session, slot, 0)
    if not (-1 <= status.battery <= 4095 and status.observed_power == "unknown"):
        raise ValueError("status")
    codes = [choices.index(value) for choices, value in zip(CODES, status)]
    return _seal(
        REPORT.pack(
            b"S1", session, slot, *codes, status.battery, status.draws, status.left, 0
        )
    )


def read_reply(frame):
    session, slot, *fields = _read(REPORT, b"S1", frame)
    _address(session, slot, 0)
    if not -1 <= fields[5] <= 4095 or fields[-1] != 0:
        raise ValueError("status")
    try:
        labels = [choices[n] for choices, n in zip(CODES, fields)]
    except IndexError as exc:
        raise ValueError("status code") from exc
    return session, slot, Status(*labels, *fields[5:8])
