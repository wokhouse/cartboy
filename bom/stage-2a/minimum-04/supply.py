"""Normal-state, quasi-static current balance. Positive battery current discharges."""

import itertools
from dataclasses import dataclass

import control as c


@dataclass(frozen=True)
class Point:
    pack: float
    sys_v: float
    rail: float
    battery_A: float
    usb_A: float
    rail_A: float
    load_W: float
    charge_A: float
    phase: str


SERIES_OHM = 0.020 + 0.020  # loop plus switch scenario, not a guaranteed on-resistance
# nominal comparator current, IC allowance and static dividers. Switch bias is on PACK.
STOP_A = 4 * 26e-6 + 12e-6 + 3.3 / 102550 + 3.3 / 200000


def logic(q, gate, button, sleep):
    # I/O budget at 3.3 V. Forced mode only when awake.
    baseline = (75e-6 if sleep else 0.0042) + 5e-6 + 10e-6
    pulls = 3.3 * (
        (2 * q.en + q.bits.count("1") + gate + button + q.charge) / 10000
        + (not sleep) / 10000
    )
    indication = {"off": 0, "red": 0.0014, "green": 0.0005, "blue": 0.0005}[q.led]
    return baseline + pulls + indication + STOP_A + q.en * 3.3 / 10000


ICC = 300 / 680
CV = 4.1


def charger(voc, rs, demand, enabled, icc=ICC):
    if not enabled:
        return "inhibited", 0.0
    # A battery-only 20k divider and the buck shutdown current are not cell current.
    limit = min(icc, 0.995 - demand)
    if voc + rs * 0.2 * limit < 3.0:
        return "pre", 0.2 * limit
    cap = (CV - voc) / rs + CV / 20000 + 0.5e-6 if rs else (limit if voc < CV else 0.0)
    if cap < 0.1 * icc:
        return "done", 0.0
    if cap < limit:
        return "cv", cap
    return "cc", limit


def solve(
    voc,
    rs,
    ohms,
    q,
    usb=0,
    *,
    gate=False,
    button=False,
    sleep=False,
    icc=ICC,
    armed_idle=False,
    veto=False,
):
    if rs < 0 or ohms <= 0 or not 2.70 <= voc <= 4.20:
        raise ValueError("outside study domain")
    external = usb >= 4.60
    if q.en and (q.charge or usb >= 1.0 or q.bits != c.stage.BITS[q.level]):
        raise ValueError("invalid controller request")
    peak = q.en
    pack = voc
    awake = external or voc >= 3.15
    for _ in range(25):
        rail = 3.3 if awake else 0.0
        ia = logic(q, gate, button, sleep) if awake else 0.0
        ia += rail / 10000 * (int(armed_idle) + int(veto))
        # Linear path to the 3V3 converter. Extra input-current allowance
        # for forced PWM is not a datasheet quiescent-current guarantee.
        sys_v = 4.5 if external else pack if awake else 0.0
        ilogic = 0.0
        if awake:
            for _ in range(4):
                ilogic = rail * ia / ((0.75 if sleep else 0.85) * sys_v) + (
                    35e-6 if sleep else 0.002
                )
                if not external:
                    sys_v = pack - 0.115 * ilogic
        v = c.stage.bus(q.level) if peak and awake else 0.0
        dummy = c.stage.load(v, ohms, SERIES_OHM)
        ibuck = (v * (dummy.amps + 0.6 / 2550) / (0.90 * pack)) if v else 0.5e-6
        trickle = pack / 20000 + ibuck + (50e-6 if q.en else 2e-6)
        charge = 0.0
        phase = "battery" if awake else "depleted"
        if external:
            demand = (
                ilogic + 0.001 + usb / 20000 + usb / 200000 + q.charge * sys_v / 10000
            )
            phase, charge = charger(voc, rs, demand, q.charge, icc)
            battery = trickle - charge
            source = demand + charge
        else:
            source = 0.0
            battery = trickle + ilogic + 5e-6
        target = voc - rs * battery
        if abs(target - pack) < 1e-10:
            break
        pack = target
    else:
        raise ArithmeticError("pack did not settle")
    return Point(pack, sys_v, rail, battery, source, ia, dummy.watts, charge, phase)


# Piecewise *scenario* for a 2 Ah source, not measured pack data.
CURVE = ((0, 2.75), (0.015, 3.0), (0.10, 3.50), (0.50, 3.70), (0.80, 3.95), (1.0, 4.20))
AH = 2.0


def ocv(fraction):
    if not 0 <= fraction <= 1:
        raise ValueError(fraction)
    for (a, lo), (b, hi) in itertools.pairwise(CURVE):
        if fraction <= b:
            return lo + (hi - lo) * (fraction - a) / (b - a)
    raise ValueError(fraction)


def cycle(rate=ICC, rs=0.10):
    """One 25 C charge, nominal CC/CV with an illustrative source curve."""
    entries = []
    unit = c.Controller()
    q = unit.step(c.adc(2.75 / 2), vbus=c.adc(2.5), cc1=c.adc(5 * 5.1 / 27.1))
    fraction = 0.0
    for seconds in range(0, 360 * 60 + 1, 10):
        v = ocv(fraction)
        p = solve(v, rs, 1.4, q, 5, icc=rate)
        entries.append(
            {
                "minutes": seconds / 60,
                "phase": p.phase,
                "fraction": fraction,
                "ocv": v,
                "pack_V": p.pack,
                "sys_V": p.sys_v,
                "logic_V": p.rail,
                "usb_A": p.usb_A,
                "cell_A": -p.battery_A,
                "charge_A": p.charge_A,
            }
        )
        if p.phase == "done":
            break
        fraction -= p.battery_A * 10 / (3600 * AH)
    return entries


def discharge():
    """Charge-removal axis; separate hypothetical draw at each point, no duty prescription."""
    out = []
    for j in range(90, -1, -1):
        v = ocv(j / 100)
        q = c.Controller()
        idle = solve(v, 0.1, 1.4, q.step(0))
        code = c.adc(idle.pack / 2)
        q.step(code, gate=True)
        command = q.step(code, gate=True)
        p = solve(v, 0.1, 1.4, command, gate=True)
        out.append(
            {
                "fraction": j / 100,
                "removed_Ah": (90 - j) * AH / 100,
                "ocv": v,
                "pack_V": p.pack,
                "cell_A": p.battery_A,
                "watts": p.load_W,
                "phase": "low" if command.en else "reserve",
            }
        )
        if not command.en:
            break
    return out
