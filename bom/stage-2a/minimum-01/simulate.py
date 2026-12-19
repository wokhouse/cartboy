"""Run the inert circuit in a disposable libngspice process, without PySpice."""

import ctypes as c
import json
import math
import subprocess
import sys
from ctypes.util import find_library
from pathlib import Path

import study as m

HERE = Path(__file__).resolve().parent
SOURCE = (HERE / "power.cir").read_text()


class Vector(c.Structure):
    _fields_ = [
        ("name", c.c_char_p),
        ("kind", c.c_int),
        ("flags", c.c_short),
        ("data", c.POINTER(c.c_double)),
        ("complex", c.c_void_p),
        ("count", c.c_int),
    ]


class Spice:
    def __init__(self):
        name = find_library("ngspice")
        if not name:
            raise RuntimeError("Install libngspice0 to replay the electrical model")
        self.lib = c.CDLL(name)
        self.log = []
        self.cb = c.CFUNCTYPE(c.c_int, c.c_char_p, c.c_int, c.c_void_p)(self.message)
        if self.lib.ngSpice_Init(self.cb, None, None, None, None, None, None):
            raise RuntimeError(self.log)
        self.lib.ngGet_Vec_Info.restype = c.POINTER(Vector)

    def message(self, text, *_):
        self.log.append(text.decode(errors="replace"))
        return 0

    def run(self, deck):
        self.lib.ngSpice_Command(b"destroy all")
        self.log.clear()
        lines = [s.encode() for s in deck.splitlines()] + [None]
        if (
            self.lib.ngSpice_Circ((c.c_char_p * len(lines))(*lines))
            or self.lib.ngSpice_Command(b"run")
            or any(
                s in line.lower()
                for line in self.log
                for s in (
                    "error",
                    "aborted",
                    "singular",
                    "too small",
                    "failed",
                    "no convergence",
                )
            )
        ):
            raise RuntimeError((deck.splitlines()[3], self.log[-12:]))
        return self

    def vector(self, key):
        result = self.lib.ngGet_Vec_Info(key.encode())
        if not result or not result.contents.data or result.contents.count < 1:
            raise RuntimeError((key, self.log[-8:]))
        data = result.contents.data[: result.contents.count]
        if not all(map(math.isfinite, data)):
            raise ArithmeticError(key)
        return data


def circuit(pack, ohms, bits, enable, pulse=False):
    a, b = bits
    lines = SOURCE.splitlines()
    lines[3] = f".param BAT={pack} OHMS={ohms} A={a} B={b} RUN={enable}"
    if pulse:
        lines[lines.index("Vcmd en 0 {RUN*BAT}")] = (
            "Vcmd en 0 PULSE(0 {BAT} 1m 5n 5n 5m 12m)"
        )
        lines[lines.index(".op")] = ".tran 2u 8m 0 500n"
    return "\n".join(lines)


def extremes(sp):
    """Run opposed static corners at the first allowed loaded supply."""
    cases = []
    for k, bits in m.BITS.items():
        pack = m.floor_voltage(k)
        for r in m.LOADS:
            for label, tol, ref, ron, leak, loss in [
                ("min", -0.001, 0.594, 0.001, -2.05e-6, 0.035),
                ("max", 0.001, 0.606, 30, 2.05e-6, 1e-8),
            ]:
                lines = circuit(pack, r, bits, 1).splitlines()
                # Set high side + interconnect to 65 mOhm plus L1's 25 mOhm.
                lines[4] = (
                    f".param RPATH={loss} RHI=.065 DCR=.025 RON={ron} VREF={ref} LEAK={leak}"
                )
                lines[5] = (
                    f".param RT={6490 * (1 + tol)} STEP_R={1780 * (1 + tol)} RB={2550 * (1 - tol)}"
                )
                volts = sp.run("\n".join(lines)).vector("tip")[0]
                expected = m.load(m.bus(k, label), r, loss).volts
                cases.append(
                    {
                        "level": k,
                        "corner": label,
                        "pack_V": pack,
                        "ohms": r,
                        "volts": volts,
                        "expected": expected,
                        "watts": volts**2 / r,
                    }
                )
    return cases


def run():
    sp = Spice()
    dc = [
        sp.run(
            circuit(row["pack_V"], row["ohms"], row["shunts"], row["enable"])
        ).vector("tip")[0]
        for row in m.sweep()
    ]
    clipped = sp.run(circuit(2.75, 1.4, "00", 1)).vector("tip")[0]
    traces = []
    for k, bits in m.BITS.items():
        sp.run(circuit(3.6, 1.4, bits, 1, True))
        times = sp.vector("time")
        v = sp.vector("tip")
        if len(v) != len(times) or times[-1] < 0.007999:
            raise RuntimeError("truncated transient")

        def sample(t, v=v, times=times):
            return v[min(range(len(v)), key=lambda i: abs(times[i] - t))]

        traces.append(
            {
                "level": k,
                "before": sample(0.0009),
                "on": sample(0.00599),
                "after": sample(0.00799),
            }
        )
    return {
        "dc": dc,
        "clipped_V": clipped,
        "transient": traces,
        "corners": extremes(sp),
    }


def execute():
    result = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve())],
        capture_output=True,
        text=True,
        timeout=80,
        check=False,
    )
    if result.returncode:
        raise RuntimeError((result.returncode, result.stderr[-1200:]))
    return json.loads(result.stdout)


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False))
