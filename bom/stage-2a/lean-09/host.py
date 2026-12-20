"""Run the real C translation unit on host, with no device registers or IO."""

import ctypes as c
import os

LOCKED, WAIT, IDLE, SELECT, DRAW, SERVICE = range(6)
NONE, UNLOCK, LOCK, CANCEL, LOW, MID, HIGH, PREHEAT = range(8)
OFF, ALLOW, FIRE = 0, 1, 3  # bit 0 permit; bit 1 want


class State(c.Structure):
    _fields_ = [
        (f, c.c_uint)
        for f in [
            "mode",
            "level",
            "remaining",
            "quiet",
            "rest",
            "severe",
            "drives",
            "mask",
        ]
    ]


class Sample(c.Structure):
    _fields_ = [
        (f, c.c_uint)
        for f in [
            "pack",
            "cc1",
            "cc2",
            "bus",
            "lead",
            "shunt",
            "gate",
            "window_n",
            "healthy",
            "severe",
            "service",
            "charging",
            "action",
        ]
    ]


def sample(**kwargs):
    data = {"pack": 2482, "window_n": 1, "healthy": 1}
    if kwargs.get("window_n") == 0:
        data.update(lead=1280, shunt=55)
    assert not set(kwargs) - {f for f, _ in Sample._fields_}
    return Sample(**(data | kwargs))


class Policy:
    def __init__(self, record=0):
        self.lib = c.CDLL(os.environ["POLICY_SO"])
        self.lib.boot.argtypes = (c.POINTER(State), c.c_uint)
        self.lib.boot.restype = None
        self.lib.step.argtypes = (c.POINTER(State), c.POINTER(Sample))
        self.lib.step.restype = None
        self.state = State()
        self.boot(record)

    def boot(self, record):
        self.lib.boot(c.byref(self.state), record)

    def tick(self, **kwargs):
        self.lib.step(c.byref(self.state), c.byref(sample(**kwargs)))
        return self.state.drives

    def ready(self):
        for op in (NONE, UNLOCK, NONE):
            self.tick(action=op)

    def draw(self):
        self.ready()
        self.tick(gate=1)
        return self.tick(gate=1)


class Charge(c.Structure):
    _fields_ = [(k, c.c_uint) for k in ("phase", "previous", "quiet")]

    def tick(self, cpu, values, ts, prime=0):
        fn = cpu.lib.charge
        fn.argtypes = (
            c.POINTER(Charge),
            c.POINTER(State),
            c.POINTER(Sample),
            c.c_uint,
            c.c_uint,
        )
        fn.restype = c.c_uint
        return fn(
            c.byref(self), c.byref(cpu.state), c.byref(sample(**values)), ts, prime
        )
