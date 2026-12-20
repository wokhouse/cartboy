"""Local libngspice bridge from minimum-01. No board I/O or device model."""

import ctypes as c
import math
from ctypes.util import find_library
from functools import lru_cache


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


@lru_cache(maxsize=1)
def spice():
    return Spice()


def op(deck, nodes):
    # Each test supplies its own independent sources and DC assumptions.
    model = spice().run("Vape 14 inert bench\n" + "\n".join(deck) + "\n.op\n.end")
    return {n: round(model.vector(n)[0], 7) for n in nodes.split()}


def legs(n, ref, ohm):
    pins = n[ref]
    assert len(pins) in (2, 8)
    return [
        f"R_{ref}_{j} {pins[j]} {pins[-1 - j]} {ohm}" for j in range(len(pins) // 2)
    ]


def levels(n):
    # Assume an already running regulator with sufficient pack headroom. An
    # ideal error amplifier is not a switching model. P1 = out, P2 = ground.
    result = []
    assert n["L1"] == ["sw", "out"] and n["U1"][2] == "fb"
    for r in (1.3, 1.4, 1.5):
        for code in ("11", "10", "00", "01"):
            wires = [
                "Vref ref 0 .6",
                "Vgate gate 0 3.3",
                "Ven buck_en 0 3.3",
                f"Va a 0 {3.3 * int(code[0])}",
                f"Vb b 0 {3.3 * int(code[1])}",
                "Ereg out 0 ref fb 1e6",
                *legs(n, "R1", 10200),
                *legs(n, "R4", 2670),
                *legs(n, "RN9", 100000),
                "Rw out tip 0.02",
                f"Rdummy tip 0 {r}",
            ]
            x = op(wires, "out tip fb")
            result.append(
                {
                    "load_ohm": r,
                    "ab": code,
                    "out_V": x["out"],
                    "terminal_V": x["tip"],
                    "current_A": round(x["tip"] / r, 6),
                    "fb_V": x["fb"],
                }
            )
    return result


def nodes(n, port, ua, charge, pulse, *, volt=5.0, therm=10000, pack=3.7, adc=True):
    # Independent inputs allow the clamp to be observed while the request is high.
    # 2 ohm sense switches on. The two Q1 channels are independent ideal
    # switches with assumed on/off resistances. This is a settled nominal check.
    assert n["Q1"] == ["ce_gate", "0", "usb", "buck_en", "0", "ce_n"]
    q = n["Q1"]
    u = n["U17"]
    raw = volt if port else 0
    deck = [
        f"Vbus usb 0 {raw}",
        f"Vs sys 0 {4.5 if port else pack}",
        f"Vp pack 0 {pack}",
        f"I1 0 cc1 {ua if port == 1 else 0}u",
        f"I2 0 cc2 {ua if port == 2 else 0}u",
        f"Its 0 ts {38 if port else 0}u",
        f"Rntc ts 0 {therm}",
        f"Vce ce_gate 0 {3.3 * charge}",
        f"Vpulse pulse 0 {3.3 * pulse}",
        f"Rce {q[5]} {q[4]} {0.09 if charge else 1e10}",
        f"Rclamp {q[3]} {q[1]} {0.09 if port else 1e10}",
        *legs(n, "RN4", 10000),
        *legs(n, "RN11", 5100),
        *legs(n, "RN13", 100000),
        legs(n, "RN3", 1000)[3],
        legs(n, "RN9", 100000)[2],
    ]
    for j, (a, b) in enumerate([(2, 3), (5, 6), (9, 8), (12, 11)]):
        deck.append(f"Rsw{j} {u[a - 1]} {u[b - 1]} {2 if adc else 1e12}")
    return op(deck, "buck_en ce_n cc1_adc cc2_adc bus_adc pack_adc ts_adc ts")


def code(voltage):
    return min(4095, max(0, round(voltage / 3.3 * 4095)))


def summarize(n):
    cases = {}
    for name, i, ua, ce, req in [
        ("rest", 0, 0, 0, 0),
        ("draw", 0, 0, 0, 1),
        ("insert", 1, 180, 0, 1),
        ("default", 1, 80, 0, 0),
        ("cc1", 1, 180, 1, 0),
        ("cc2", 2, 330, 1, 0),
    ]:
        v = nodes(n, i, ua, ce, req)
        cases[name] = {
            **v,
            "adc_counts": {k: code(x) for k, x in v.items() if k.endswith("_adc")},
        }
    cases["before_sample"] = nodes(n, 1, 180, 0, 0, adc=False)
    # Static ratio when the port is live before logic. This is not a ramp simulation.
    high = 5.5 * 5151 / (99000 + 5151) + 2e-6 / (1 / 101000 + 1 / 5151)
    assert high < 0.3
    assert cases["before_sample"]["ts"] > cases["cc1"]["ts"]
    assert cases["before_sample"]["pack_adc"] < 0.001
    assert cases["insert"]["buck_en"] < 0.4 and cases["draw"]["buck_en"] > 1
    return {
        "paths": cases,
        "bus_off_bound_assumed_V": high,
        "set_current_mA": [285000 / (820 * 1.01), 315000 / (820 * 0.99)],
        "dc": levels(n),
    }
