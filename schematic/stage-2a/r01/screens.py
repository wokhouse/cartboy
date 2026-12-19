"""Bounded, behavioural ngspice checks. No manufacturer switching models.
The .cir files are the inspectable assumptions, not a full-board simulation.
"""

import ctypes as c
import ctypes.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Vec(c.Structure):
    _fields_ = [
        ("name", c.c_char_p),
        ("type", c.c_int),
        ("flags", c.c_short),
        ("reals", c.POINTER(c.c_double)),
        ("cmplx", c.c_void_p),
        ("length", c.c_int),
    ]


class Spice:
    def __init__(self):
        lib = ctypes.util.find_library("ngspice")
        if not lib:
            raise RuntimeError("libngspice required")
        self.lib = c.CDLL(lib)
        self.log = []
        self.cb = c.CFUNCTYPE(c.c_int, c.c_char_p, c.c_int, c.c_void_p)(self.echo)
        assert self.lib.ngSpice_Init(self.cb, None, None, None, None, None, None) == 0
        self.lib.ngGet_Vec_Info.restype = c.POINTER(Vec)

    def echo(self, s, n, data):
        self.log.append(s.decode(errors="replace"))
        return 0

    def run(self, name, alter=None):
        self.lib.ngSpice_Command(b"destroy all")
        self.log.clear()
        raw = (HERE / (name + ".cir")).read_text()
        for old, new in (alter or {}).items():
            assert raw.count(old) == 1, old
            raw = raw.replace(old, new)
        deck = [s.encode() for s in raw.strip().splitlines()] + [None]
        if (
            self.lib.ngSpice_Circ((c.c_char_p * len(deck))(*deck))
            or self.lib.ngSpice_Command(b"run")
            or any(
                any(
                    x in s.lower()
                    for x in ("error", "aborted", "singular", "timestep too small")
                )
                for s in self.log
            )
        ):
            raise RuntimeError(self.log[-18:])
        self.times = self.vector("time")
        return self

    def vector(self, n):
        v = self.lib.ngGet_Vec_Info(n.encode())
        assert v, (n, self.log[-10:])
        v = v.contents
        assert v.reals and v.length > 0
        return v.reals[: v.length]

    def at(self, node, sec):
        assert self.times[-1] >= sec
        k = min(range(len(self.times)), key=lambda k: abs(self.times[k] - sec))
        return self.vector(node)[k]


def analog():
    assert __debug__
    sim = Spice()
    s = sim.run("power")
    ans = {
        "logic_before_charge_V": s.at("v33", 0.018),
        "after_loss_V": s.at("v33", 0.099),
        "enabled_A": s.at("ibat", 0.030),
        "ce_stuck_off_A": s.at("ice", 0.050),
        "break_stuck_off_A": s.at("ifeed", 0.050),
        "cc_lost_A": s.at("ibat", 0.050),
        "delay_peak_V": max(s.vector("ts_wait")),
    }
    s.run("power", {"Rpriority prot log_in 0.05": "Rpriority chg_in log_in 0.05"})
    ans["circular_control_V"] = s.at("v33", 0.018)
    for v in (4.75, 5.05):
        s.run("power", {"BUSV=5.0": f"BUSV={v}"})
        ans[f"grant_at_{v}V_A"] = s.at("ibat", 0.030)
    return ans


def output():
    import csv

    s = Spice()
    result = {"sweep": []}
    with (HERE / "positions.csv").open() as source:
        rv = {
            row["ref"]: float(row["value"][:-1])
            for row in csv.DictReader(source)
            if row["ref"].startswith("R")
            and row["ref"][1:].isdigit()
            and row["value"].endswith("k")
        }

    def response(count):
        return 0.6 * (1 + rv["R35"] * (1 / rv["R36"] + count / rv["R37"]))

    def threshold(num):
        return (
            2.5
            * (1 + rv["R126"] / rv["R127"])
            / (1 + rv[f"R{num}"] / rv[f"R{num + 1}"])
        )

    with (HERE.parents[2] / "bom/stage-2a/prepcb-01/load.csv").open() as source:
        for row in csv.DictReader(source):
            code = row["selector"]
            bat = float(row["loaded_pack_V"])
            ohm = float(row["dummy_ohm"])
            goal = float(row["nominal_V"])
            # Force all points for characterization, even those denied by hardware.
            s.run(
                "load",
                {
                    "VP=3.6": f"VP={bat}",
                    "CMD=2.4": f"CMD={response(code.count('1'))}",
                    "RL=1.4": f"RL={ohm}",
                },
            )
            voltage = s.at("socket", 0.004)
            n = 131 + 4 * code.count("1")
            eligible = (
                code != "10"
                and 2.5 * (1 + rv["R79"] / rv["R80"])
                < bat
                < 2.5 * (1 + rv["R81"] / rv["R82"])
                and (code != "11" or bat > 2.5 * (1 + rv["R143"] / rv["R144"]))
            )
            match = (
                threshold(n) < voltage < threshold(n + 2)
                and abs(voltage / goal - 1) <= 0.05
            )
            result["sweep"].append(
                {
                    "code": code,
                    "pack_V": bat,
                    "dummy_ohm": ohm,
                    "forced_V": voltage,
                    "result": "refuse"
                    if not eligible
                    else "in-window"
                    if match
                    else "mismatch",
                }
            )
    # The legacy 3.3/3.6/4.1 matrix contains no admitted high point.
    # Use a separate positive control inside the narrower candidate window.
    result["high_control_3V9"] = {}
    for load in (1.3, 1.4, 1.5):
        s.run(
            "load",
            {
                "VP=3.6": "VP=3.9",
                "CMD=2.4": f"CMD={response(2)}",
                "RL=1.4": f"RL={load}",
            },
        )
        result["high_control_3V9"][str(load)] = s.at("socket", 0.004)
    for desc, args in [
        ("normal_stop", {}),
        ("A_weld", {"AFAIL=0": "AFAIL=1"}),
        ("B_weld", {"BFAIL=0": "BFAIL=1"}),
        ("short", {"SHORT=0": "SHORT=1"}),
        ("wrong_level", {"WRONG=0": "WRONG=1"}),
        ("both_failed", {"AFAIL=0": "AFAIL=1", "BFAIL=0": "BFAIL=1"}),
    ]:
        s.run(
            "load", {**args, "CMD=2.4": f"CMD={response(0)}", "3.195": str(response(2))}
        )
        v = s.vector("socket")
        i = [(x - y) / 0.01 for x, y in zip(s.vector("s_plus"), v)]
        power = [max(0, x * y) for x, y in zip(v, i)]

        def energy(start, power=power):
            return sum(
                0.5 * (pa + pb) * (b - a)
                for a, b, pa, pb in zip(s.times, s.times[1:], power, power[1:])
                if a >= start
            )

        result[desc] = {
            "before_V": s.at("socket", 0.004),
            "event_V": s.at("socket", 0.00495),
            "peak_shunt_A": max(i),
            "late_V": s.at("socket", 0.0075),
            "J_after_event": energy(0.0047),
            "J_after_command": energy(0.005),
        }
    return result


if __name__ == "__main__":
    print(json.dumps({"supply": analog(), "output": output()}, indent=2))
