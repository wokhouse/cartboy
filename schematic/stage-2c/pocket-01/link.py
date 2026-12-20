"""Host-only interface specification."""

import hashlib
import struct
import zlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Inputs:
    pack: int
    bus: int
    cc1: int
    cc2: int
    ts: int
    pressure: bool = False
    game: bool = True
    control: bool = True
    valid: bool = True
    service: bool = False
    suspend: bool = False
    pg: bool = True
    charger_ok: bool = True
    fault: bool = False
    allow_charge: bool = False


OPS = ("poll", "lock", "unlock", "low", "middle", "high", "preheat", "cancel")
BODY = struct.Struct("<2sQIB")
CRC = struct.Struct("<I")


def packet(epoch, slot, verb):
    body = BODY.pack(b"P1", epoch, slot, OPS.index(verb))
    return body + CRC.pack(zlib.crc32(body))


def decode(raw):
    if not isinstance(raw, bytes) or len(raw) != BODY.size + CRC.size:
        return None
    magic, epoch, slot, code = BODY.unpack_from(raw)
    if magic != b"P1" or code >= len(OPS):
        return None
    if CRC.unpack_from(raw, BODY.size)[0] != zlib.crc32(raw[: BODY.size]):
        return None
    return epoch, slot, OPS[code]


@dataclass(frozen=True)
class Reply:
    token: tuple[int, int]
    accepted: bool
    reason: str
    locked: bool
    level: int
    request: str | None
    effective: int | None
    charge: bool
    puff: bool
    cable: bool
    fault: bool
    battery: int | None
    observed_power: None = None

    def wire(self):
        mode = MODES.index(self.request)
        flags = (
            self.accepted
            | self.locked << 1
            | self.charge << 2
            | self.puff << 3
            | self.cable << 4
            | self.fault << 5
        )
        body = STATE.pack(
            b"R1",
            *self.token,
            flags,
            self.level,
            mode,
            REASONS.index(self.reason),
            self.battery if self.battery is not None else 65535,
        )
        return body + CRC.pack(zlib.crc32(body))


STATE = struct.Struct("<2sQIBBBBH")
MODES = (None, "draw", "preheat")
REASONS = OPS + (
    "select",
    "idle",
    "locked",
    "busy",
    "refused",
    "release, pressure or link loss",
    "power",
    "expired",
    "cable",
    "quiet interval",
    "service",
    "invalid or fault",
    "active",
)


def sample_report(raw, expected):
    if not isinstance(raw, bytes) or len(raw) != STATE.size + CRC.size:
        return None
    if CRC.unpack_from(raw, STATE.size)[0] != zlib.crc32(raw[: STATE.size]):
        return None
    magic, epoch, slot, flags, level, mode, why, pack = STATE.unpack_from(raw)
    if (
        magic != b"R1"
        or (epoch, slot) != expected
        or flags >= 64
        or mode >= len(MODES)
        or why >= len(REASONS)
        or level > 2
    ):
        return None
    if pack > 4094 and pack != 65535:
        return None
    accepted, locked, charge, puff, cable, fault = (
        bool(flags & (1 << n)) for n in range(6)
    )
    if mode and (locked or cable or charge or fault):
        return None
    return Reply(
        expected,
        accepted,
        REASONS[why],
        locked,
        level,
        MODES[mode],
        (None, level, 0)[mode],
        charge,
        puff,
        cable,
        fault,
        None if pack == 65535 else pack,
    )


class Controller:
    """Scans model boundaries, not actual elapsed time. No GPIO writes or power feedback."""

    def __init__(self, epoch):
        # The environment must supply a fresh boot ID, not a constant in device firmware.
        if type(epoch) is not int or not 0 <= epoch < 2**64:
            raise ValueError("boot ID")
        self.epoch = epoch
        self.slot = 0
        self.locked = True
        self.level = 0
        self.mode = None
        self.previous = True
        self.ready = False
        self.quiet = self.age = self.attached = 0
        self.game = True

    @property
    def challenge(self):
        return self.epoch, self.slot

    def end(self, lock):
        self.locked |= lock
        self.mode = None
        self.ready = False
        self.age = self.quiet = 0

    def tick(self, x, frame=None, *, menu=False):
        token = self.challenge
        valid = (
            all(
                type(flag) is bool
                for flag in (
                    x.game,
                    x.valid,
                    x.control,
                    x.pressure,
                    x.service,
                    x.fault,
                    x.suspend,
                    x.pg,
                    x.charger_ok,
                    x.allow_charge,
                )
            )
            and x.valid
            and not x.fault
            and x.control
            and all(
                type(v) is int and 0 <= v <= 4094
                for v in (x.bus, x.cc1, x.cc2, x.ts, x.pack)
            )
        )
        edge = valid and x.pressure and not self.previous
        self.previous = x.pressure or not valid
        # The trusted game-side driver supplies the origin. It is not a flag in a frame.
        # Never admit traffic from a game. Neither a checksum nor this model authenticates a peer.
        cmd = decode(frame) if menu is True else None
        op = None
        if cmd and cmd[:2] == token and menu is True and x.game and self.game:
            op = cmd[2]
        # All scans consume their slot. Also burn the interval through an early frame,
        # so the same bytes cannot execute later. Never allocate another boot's epoch.
        limit = 0xFFFFFFFF
        latest = max(self.slot, cmd[1]) if cmd and cmd[0] == self.epoch else self.slot
        exhausted = latest == limit
        self.slot = min(limit, latest + 1)
        if exhausted:
            valid = False
            op = None
        self.game = x.game

        def result(reason, ok=False, request=None, charge=False):
            demand = (
                None if not request else (0 if request == "preheat" else self.level)
            )
            return Reply(
                token,
                ok,
                reason,
                self.locked,
                self.level,
                request,
                demand,
                charge,
                edge and x.game and not x.service,
                valid and max(x.cc1, x.cc2, x.bus) >= 60,
                not valid or reason == "power",
                x.pack if valid else None,
            )

        # Revocations run even with no packet or a corrupt record.
        if not valid or x.service:
            self.end(True)
            self.attached = 0
            if not x.control:
                self.level = 0
            return result("service" if x.service else "invalid or fault")
        if max(x.cc1, x.cc2, x.bus) >= 60 or x.suspend:
            self.end(True)
            # Same nominal ADC classes as vape-14. An advertised class alone is not permission.
            peak = max(x.cc1, x.cc2)
            good = (
                min(x.cc1, x.cc2) < 60
                and (950 <= peak <= 1320 or 1730 <= peak <= 2350)
                and 280 <= x.bus <= 321
                and 865 <= x.pack <= 1325
                and 300 <= x.ts <= 555
                and not x.pressure
                and x.charger_ok
                and x.allow_charge
                and not x.suspend
            )
            self.attached = min(20, self.attached + 1) if good else 0
            return result("cable", charge=self.attached >= 20)
        self.attached = 0
        if op in ("lock", "cancel"):
            self.end(op == "lock")
            return result(op, True)
        if self.mode:
            draw = self.mode == "draw"
            level = self.level if draw else 0
            if x.pressure != draw or (not draw and op is None):
                self.end(False)
                return result("release, pressure or link loss")
            # Recheck admission on the first output sample, including a drop after selection.
            floor = (
                (1130 if level == 2 else 1080)
                if self.age == 0
                else (1080 if level == 2 else 1030)
            )
            if not floor <= x.pack <= 1325 or (self.age >= 2 and not x.pg):
                self.end(True)
                return result("power")
            if self.age >= (200 if draw else 100):
                self.end(False)
                return result("expired")
            self.age += 1
            return result(
                "active" if op in (None, "poll") else "busy", op == "poll", self.mode
            )
        if self.quiet < 20:
            self.quiet = 0 if x.pressure else self.quiet + 1
            return result("quiet interval")
        if not x.pressure and op == "unlock" and not self.ready and self.locked:
            self.locked = False
            self.end(False)
            return result(op, True)
        if self.locked:
            return result("locked", op == "poll")
        if not x.pressure and op in ("low", "middle", "high"):
            self.level = OPS.index(op) - 3
            self.end(False)
            return result(op, True)
        if self.ready and (edge or (op == "preheat" and not x.pressure)):
            if not (1130 if edge and self.level == 2 else 1080) <= x.pack <= 1325:
                self.end(True)
                return result("power")
            self.mode = "draw" if edge else "preheat"
            self.age = 0
            self.ready = False
            return result("select", op == "poll" or (op == "preheat" and not edge))
        self.ready = not x.pressure
        return result("idle" if op in (None, "poll") else "refused", op == "poll")


@dataclass
class Service:
    """Abstract entry and recovery check. A fixture can supply isolation, the UART cannot."""

    state: str = "locked"
    card: str = "local"
    locked: bool = True
    target: str | None = None

    def enter(self, mode, *, usb, quiescent, isolated=False):
        if (
            self.state != "locked"
            or usb is not True
            or quiescent is not True
            or self.card != "local"
        ):
            return False
        if mode == "files":
            self.card = "host"
        elif mode not in ("game", "controller") or isolated is not True:
            return False
        self.target = mode if mode != "files" else None
        self.state = mode
        return True

    def leave(self, event):
        if self.state == "files":
            self.card = "local" if event == "eject" else "check"
            self.state = "locked"
        elif self.state in ("controller", "game"):
            self.state = "recovery"

    def verify(self, target, image, size, digest):
        # The trusted target, length and digest are inputs, not claims of authentication.
        if self.state not in ("controller", "game"):
            return
        ok = (
            target == self.state
            and 0 < len(image) == size
            and hashlib.sha256(image).digest() == digest
        )
        self.state = "locked" if ok else "recovery"
        if ok:
            self.target = None

    def recover(self, target, image, size, digest, *, local, isolated):
        """Separate debug repair. No UART opcode reaches this path."""
        if (
            self.state != "recovery"
            or target != self.target
            or local is not True
            or isolated is not True
        ):
            return False
        self.state = target
        self.verify(target, image, size, digest)
        return self.state == "locked"

    def media_check(self, *, clean):
        if self.state != "locked" or self.card != "check" or clean is not True:
            return False
        self.card = "local"
        return True
