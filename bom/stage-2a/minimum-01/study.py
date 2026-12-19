"""Phases 1/2 only: settled electrical behavior of inert resistive loads."""

import math
from itertools import product
from typing import NamedTuple

LOADS = (1.30, 1.40, 1.50)
RANGE = (2.0, 4.0)


class Reading(NamedTuple):
    volts: float
    amps: float
    watts: float


def load(bus: float, ohms: float, path: float = 0.0) -> Reading:
    """Separate simulated coil power from power lost in the connections."""
    if (
        not all(map(math.isfinite, (bus, ohms, path)))
        or ohms <= 0
        or bus < 0
        or path < 0
    ):
        raise ValueError(
            "positive finite resistance, nonnegative bus and path required"
        )
    amps = bus / (ohms + path)
    return Reading(amps * ohms, amps, amps * amps * ohms)


def envelope():
    return [
        dict(ohms=r, **load(v / 10, r)._asdict())
        for v, r in product(range(20, 41), LOADS)
    ]


# U2 controls are physical shunt states, not a binary power command.
BITS = {"low": "11", "middle": "01", "high": "00"}
PACK = tuple(i / 100 for i in range(275, 421, 5))  # loaded at block input
NOM_PATH = 0.020
MAX_PATH = 0.035


FINAL = (6490, 1780)
FIRST = (6810, 2000)  # rejected at loaded 3.30 V


def bus(level, corner="typ", parts=FINAL):
    """Four-resistor upper/lower divider, two active-high bypasses.

    For the endpoint screen concentrate both channel leakage allowances at
    FB, where each has greatest transresistance. Static, no drift margin.
    """
    if level not in BITS:
        raise ValueError(level)
    sign = {"min": -1, "typ": 0, "max": 1}[corner]
    ron = {"min": 0, "typ": 12, "max": 30}[corner]
    step = parts[1] * (1 + 0.001 * sign)
    top = parts[0] * (1 + 0.001 * sign)
    for on in BITS[level]:
        top += step * ron / (step + ron) if on == "1" else step
    base = 2550 * (1 - 0.001 * sign)
    ref = 0.600 + 0.006 * sign
    return ref + top * (ref / base + sign * 2.05e-6)


class Bounds(NamedTuple):
    min_pack: float
    min_v: float
    max_v: float
    min_w: float
    max_w: float
    max_a: float
    peak_a: float


def conditions(level, path=MAX_PATH, parts=FINAL):
    lo, hi = bus(level, "min", parts), bus(level, "max", parts)
    low_w = load(lo, max(LOADS), path).watts
    low_v = load(lo, min(LOADS), path).volts
    worst = load(hi, min(LOADS))
    dc = worst.amps + 0.00025  # bound on divider, including assumed leakage
    need = hi + 0.090 * dc + 0.030  # do not depend on future knowledge of cartridge R
    # v*(1-v/Vin) <= Vin/4; use the largest input, effective -30% L.
    half_ripple = max(PACK) / (8 * 0.47e-6 * 0.70 * 2.2e6)
    return Bounds(need, low_v, hi, low_w, worst.watts, worst.amps, dc + half_ripple)


def floor_voltage(level):
    # Round up to the first modeled loaded voltage with positive reserve.
    return next(v for v in PACK if v >= conditions(level).min_pack)


def choose(pack, level):
    """Stimulus contract for a later caller, NOT a detector inside the buck."""
    if level not in BITS or not floor_voltage(level) <= pack <= max(PACK):
        return None
    return BITS[level]


def sweep():
    rows = []
    for pack, ohms, k in product(PACK, LOADS, BITS):
        setpoint = bus(k)
        # Upper attainable nominal rail at full duty. Not the acceptance test.
        req = 1 / (1 / (ohms + NOM_PATH) + (0.6 / 2550) / setpoint)
        forced = min(setpoint, pack * req / (req + 0.026 + 0.020))
        enable = choose(pack, k) is not None
        v = load(forced if enable else 0, ohms, NOM_PATH)
        rows.append(
            {
                "pack_V": pack,
                "ohms": ohms,
                "level": k,
                "shunts": BITS[k],
                "enable": int(enable),
                "reserve_V": pack - conditions(k).min_pack,
                "if_forced_V": load(forced, ohms, NOM_PATH).volts,
                "load_V": v.volts,
                "load_A": v.amps,
                "load_W": v.watts,
            }
        )
    return rows


def source_grid():
    """Sensitivity only: try to sustain a given operating point before admission.

    The high-voltage root of V = Voc - Rs * Pout / (.90 * V).
    Values on refused rows describe the *request*, not delivered current.
    """
    rows = []
    for voc, rs, r, k in product(PACK, (0, 0.10, 0.20), LOADS, BITS):
        out = bus(k)
        p = out * (out / (r + NOM_PATH) + 0.6 / 2550)
        vin = (voc + math.sqrt(voc**2 - 4 * rs * p / 0.90)) / 2
        rows.append(
            {
                "open_V": voc,
                "source_ohms": rs,
                "level": k,
                "ohms": r,
                "output_W": p,
                "loaded_V": vin,
                "input_A": p / (0.90 * vin),
                "admit": int(choose(vin, k) is not None),
            }
        )
    return rows
