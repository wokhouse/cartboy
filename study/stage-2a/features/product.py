"""A call advances one policy sample. No GPIO, wall clock, or transport."""

from dataclasses import dataclass
from secrets import randbelow

import cartlink as wire

TICK_MS = 10
MAX_RUN = 300
PREHEAT = 100  # Virtual trace length only.
QUIET = 25
LINK_TICKS = 25
START = {"low": 2215, "middle": 2287, "high": 2423}
RUN = {"low": 2045, "middle": 2045, "high": 2108}


@dataclass(frozen=True)
class Sample:
    pack: int
    gate: bool = False
    cc1: int = 0
    cc2: int = 0
    vbus: int = 0
    healthy: bool = True
    hard_timeout: bool = False
    severe: bool = False
    service: bool = False


@dataclass
class Retained:
    """One record per simulated unit. Only explicit False is a clean record."""

    severe: bool | None = None


def _adc(code):
    return type(code) is int and 0 <= code <= 4095


def _cable(s):
    if not all(map(_adc, (s.cc1, s.cc2, s.vbus))):
        return "unknown"
    return "present" if max(s.cc1, s.cc2) >= 186 or s.vbus >= 620 else "none"


class Controller:
    def __init__(self, memory: Retained, profile="validation"):
        if profile not in ("validation", "virtual"):
            raise ValueError("unknown profile")
        self.profile = profile
        self.memory = memory
        self.reboot()

    def reboot(self):
        self.session = None
        self.mode, self.cause = "locked", "boot"
        if self.memory.severe is not False:
            self.mode, self.cause = "service", "severe"
        self.level = "low"
        self.spent = True
        self.quiet = 0
        self.left = self.draws = 0
        self.rest = False
        self.battery, self.cable, self.result = -1, "unknown", "none"

    @property
    def status(self):
        return wire.Status(
            self.mode,
            self.level,
            self.cable,
            self.cause,
            self.result,
            self.battery,
            self.draws,
            self.left,
        )

    def _stop(self, mode, cause):
        self.mode, self.cause, self.left = mode, cause, 0

    def disconnect(self):
        self.session = None
        if self.mode == "preheat":
            self._stop("wait", "link")

    def connect(self):
        if self.profile != "virtual":
            raise ValueError("no peer interface")
        self.disconnect()
        self.session = randbelow(2**64 - 1) + 1
        self.slot = self.missed = 0
        self.result = "none"
        return self.reply

    @property
    def reply(self):
        if self.session is not None:
            return wire.reply(self.session, self.slot, self.status)
        return None

    def _receive(self, local, frame):
        if self.profile == "validation":
            if frame is not None:
                return None, "no-link"
            if local == "preheat":
                return None, "unsupported"
            if local is not None and local not in wire.OPS:
                return None, "forbidden"
            return local, None
        if local is not None:
            return None, "forbidden"
        if frame is None:
            return None, None
        if self.session is None:
            return None, "no-link"
        try:
            session, slot, op = wire.read_command(frame)
        except ValueError:
            return None, "bad-frame"
        if session == self.session and slot > self.slot:
            # A future slot must never become usable after this refusal.
            self.session = None
        if (session, slot) != (self.session, self.slot):
            return None, "stale"
        self.missed = 0
        return op, None

    def step(self, sample: Sample, *, local=None, frame=None):
        # Use each slot once, including on silence, refusal and corruption.
        if self.session is not None:
            if self.slot == wire.LAST:
                self.session = None
            else:
                self.slot += 1
                self.missed += 1
        op, report = self._receive(local, frame)
        if self.session is not None and self.missed >= LINK_TICKS:
            self.session = None
        # A status poll is not a button press. No traffic can pause the clock.
        if op == "status":
            op, report = None, "ok"
        result = self._policy(sample, op)
        self.result = result if op else report or "none"
        return self.status

    def _veto(self, s, op):
        if self.cable != "none":
            self.quiet = QUIET
            return "cable"
        flags = s.gate, s.service, s.healthy, s.hard_timeout, s.severe
        invalid = self.battery < 0 or any(type(x) is not bool for x in flags)
        if self.quiet:
            interrupted = invalid or any(
                (s.gate, s.service, s.hard_timeout, s.severe, not s.healthy, op)
            )
            self.quiet = QUIET if interrupted else self.quiet - 1
        if invalid:
            return "unknown"
        if s.hard_timeout:
            return "hard"
        if not s.healthy:
            return "unsafe"
        return "quiet" if self.quiet else None

    def _policy(self, s, op):
        self.battery = s.pack if _adc(s.pack) else -1
        self.cable = _cable(s)
        veto = self._veto(s, op)
        was_rest = self.rest
        clean = (
            not veto
            and not s.severe
            and not s.gate
            and op is None
            and s.pack >= START["low"]
        )
        self.rest = clean and not s.service
        if s.severe is not False:
            self.memory.severe = True
        if self.memory.severe is not False:
            if self.mode == "service" and clean and was_rest and s.service:
                self.memory.severe = False
                self._stop("locked", "serviced")
            else:
                self._stop("service", "severe")
            return "service"
        if veto or s.service:
            self._stop("locked", veto or "lock")
            return "veto"
        return self._advance(s, op, was_rest)

    def _advance(self, s, op, was_rest):
        if op == "lock":
            self._stop("locked", "lock")
            return "ok"
        if op == "cancel" and self.mode != "locked":
            self._stop("wait", "cancel")
            return "ok"
        if self.mode == "locked":
            if op != "unlock":
                return "locked"
            if not was_rest or s.gate:
                return "busy"
            if s.pack < START[self.level]:
                return "unavailable"
            self.spent = False
            self._stop("wait", "none")
            return "ok"
        if self.mode == "preheat":
            if self.session is None or s.gate:
                self._stop("wait", "link" if self.session is None else "puff")
            elif s.pack < RUN["low"]:
                self._stop("locked", "battery")
            else:
                self._count_down()
        elif self.mode == "wait":
            if not s.gate and op is None:
                self.mode = "idle"
        elif self.mode == "idle" and not s.gate:
            return self._idle(s, op)
        elif not s.gate or (self.mode == "idle" and op is not None):
            self._stop("wait", "release")
        elif s.pack < (RUN if self.mode == "draw" else START)[self.level]:
            self._stop("locked", "battery")
        elif self.mode == "idle":
            self._stop("select", "none")
        elif self.mode == "select":
            self.mode, self.left = "draw", MAX_RUN - 1
            self.draws = min(wire.LAST, self.draws + 1)
        else:
            self._count_down()
        return "busy"

    def _idle(self, s, op):
        if op == "preheat":
            if self.spent:
                return "spent"
            if s.pack < START["low"]:
                return "unavailable"
            self.spent = True
            self.mode, self.left, self.cause = "preheat", PREHEAT - 1, "none"
            return "ok"
        if op in wire.LEVELS:
            if s.pack < START[op]:
                return "unavailable"
            self.level = op
            return "ok"
        return "busy"

    def _count_down(self):
        if self.left == 0:
            self._stop("wait", "expired")
        else:
            self.left -= 1
