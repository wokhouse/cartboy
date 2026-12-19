"""Bounded desk models only. No firmware, device simulation, or CAD."""

from dataclasses import dataclass, field, replace
from itertools import product
from math import exp, log


def start(
    pack, bus, *, path_drop=0.10, cold_load=100, through_feed=False, extra_droop=0
):
    # Off-state U4.SYS is conditional on an available, discharging BATFET.
    # 3.0 V is typical. Add 210 mV and an imposed 50 mV upstream allowance.
    sys = pack - path_drop if 3.26 < pack <= 4.20 else 0
    # The 100 mA hypothesis includes the logic bank ramp, not the port bank.
    cold = cold_load * 3.37 / (0.75 * 4.5) + 20 + 60 * 2 * 2000 / 4700
    port = (
        bus - 0.045 * cold / 1000 - path_drop
        if 4.75 <= bus <= 5.05 and not through_feed
        else 0
    )
    v = max(0, sys, port)
    route = "off" if not v else ("bypass" if port >= sys else "SYS")
    reserve = 3.267 - 0.033 - 3.07 * 1.015 * 1.025 - extra_droop
    return {
        "pack_V": pack,
        "bus_V": bus,
        "route": route,
        "logic_in_V": v,
        "start_V": v - 2,
        "release_mV": reserve * 1000,
        "cold_mA": cold if port else 0,
        "boots": v >= 2 and reserve > 0 and (not port or cold < 500),
        "charge": False,
        "load": False,
    }


SIDES = "AB"
MODES = ("charge", "draw", "preheat")


@dataclass(frozen=True)
class Input:
    # Set memberships mean the listed physical inputs are high. Values have settled.
    requests: str = "AB"
    strobes: str = ""
    reg: bool = False
    reset: bool = True
    therm: bool = True
    class_ok: bool = True
    cc: bool = True
    input_ok: bool = True
    vacant: str = "AB"
    timer: str = "AB"
    over: str = "AB"  # high means below the trip threshold
    pg: bool = True
    match: bool = True
    current: str = "AB"  # high means measurable current
    mask: str = ""
    ce: bool = False
    probe: bool = False


def controls(i, k):
    # UxA/B each sees both raw inputs. These are maintained clears, NOT clocks.
    common = k in SIDES and all(x in i.requests for x in SIDES) and i.reset and i.therm
    source = i.class_ok and i.cc and i.input_ok
    charge = common and source and not i.reg
    ready = common and k in i.vacant and all(s in i.timer for s in SIDES)
    pre = ready and k in i.over and i.reg
    accepted = k in i.mask or (i.match and all(s in i.current for s in SIDES))
    return charge, pre and i.pg and accepted and not i.probe, pre, ready


def bits(x):
    return "".join("1" if b else "0" for b in x)


@dataclass
class Actuator:
    revoke_unused: bool = True
    spend: bool = True
    credit: set = field(default_factory=set)
    last: str = ""
    q: dict = field(default_factory=dict)

    def step(self, i, fault=""):
        clocks = "AB" if i.strobes and fault == "coupled" else i.strobes
        feed, load = [], []
        for k in SIDES:
            outputs = controls(i, k)
            # Hardware clears even unused credit as soon as all sustaining paths vanish.
            keep = (i.probe and i.therm and i.reset) or outputs[0] or outputs[2]
            if not i.reset or (self.revoke_unused and not keep):
                self.credit.discard(k)
            elif k in self.last and k not in clocks:
                # Utoken samples idle AND PROBE at the falling edge of its own strobe.
                if not i.requests and i.probe:
                    self.credit.add(k)
                else:
                    self.credit.discard(k)
            for j, pins in enumerate((feed, load)):
                state = self.q.get((k, j), False)
                if not outputs[j]:
                    if fault not in ("miss" + k, "missBoth"):
                        state = False
                elif k in clocks and k not in self.last:
                    state = not self.spend or k in self.credit or fault == "token"
                self.q[k, j] = state
                pins.append(
                    (outputs[j] if fault == "wire" else state) or fault == "weld" + k
                )
        self.last = clocks
        # A welded path is injected downstream of Q. CE is an additional demand, not a stop credit.
        return {
            "charge": bits(feed),
            "draw": bits(load),
            "preheat": bits(load),
            "ce_n": int(not (i.ce and self.q["B", 0])),
            "reg": int(i.reg and controls(i, "A")[3]),
            "fram_block": int(bool(i.requests)),
        }


def challenge(mode, lost="AB", bad="", *, cause="requests", fault="", spend=False):
    active = Input(
        reg=mode != "charge",
        ce=mode == "charge",
        vacant="" if mode == "charge" else "AB",
    )
    inactive = replace(active, requests="", ce=False)
    a = Actuator(spend=spend)

    def prepare():
        run(inactive, "")
        run(replace(inactive, probe=True), "")
        run(replace(inactive, probe=True, strobes="AB"), "")
        run(replace(inactive, probe=True), "")
        run(replace(active, probe=True), "")

    def run(i, f=fault):
        return a.step(i, f)[mode]

    prepare()
    run(active, "")
    first = run(replace(active, strobes="A"), "")
    both = replace(active, strobes="AB")
    start = run(both, "")
    value = getattr(both, cause)
    dipped = (
        "".join(k for k in value if k not in lost) if isinstance(value, str) else False
    )
    low = run(replace(both, **{cause: dipped}))
    held = run(both)
    returned = run(active)
    pulse = run(replace(active, strobes=bad))
    # Fault removed, both controls released and fresh healthy cycle supplied.
    off = run(inactive, "")
    prepare()
    run(active, "")
    run(replace(active, strobes="B"), "")
    fresh = run(both, "")
    return {
        "mode": mode,
        "cause": cause,
        "lost": lost,
        "fault": fault or "none",
        "extra": bad or "none",
        "first": first,
        "start": start,
        "loss": low,
        "held": held,
        "return": returned,
        "pulse": pulse,
        "off": off,
        "fresh": fresh,
        "restart": "11" in (held, returned, pulse),
    }


def veto_cases():
    rows = []
    for mode in MODES:
        causes = ["therm", "reset", "requests"]
        causes += (
            ["input_ok", "class_ok", "cc"]
            if mode == "charge"
            else ["timer", "over", "vacant", "match", "current", "pg"]
        )
        for cause in causes:
            for f, b in (
                ("", ""),
                ("", "A"),
                ("", "B"),
                ("missA", ""),
                ("missB", ""),
                ("weldA", ""),
                ("weldB", ""),
            ):
                rows.append(challenge(mode, bad=b, cause=cause, fault=f, spend=True))
    return rows


LEVELS = {"00": 2.537, "01": 2.840, "11": 3.143}  # inert load centers only
LADDER = (33.2, 20.5, 6.81, 6.81, 7.87, 34.8)  # bottom first, kohm
TAPS = (2, 3, 4, 5)


def span(values):
    values = tuple(values)
    return min(values), max(values)


def ratio(bottom, top, sign, tol=0.003):
    b = bottom * (1 + sign * tol)
    return b / (b + top * (1 - sign * tol))


def crossings(ref_error=0.006, error=0.006):
    # Independent worst direction on each tap, and on the 1/2 socket divider.
    return [
        tuple(
            (
                2.5 * (1 + s * ref_error) * ratio(sum(LADDER[:n]), sum(LADDER[n:]), s)
                + s * error
            )
            / ratio(10, 10, -s)
            for s in (-1, 1)
        )
        for n in TAPS
    ]


def match(code, v, limits=None):
    if code not in LEVELS:
        return False
    w = limits or crossings()
    # Require all four comparisons definite: 1000,1100,1110.
    # The invalid 10 code would require a non-monotonic physical word.
    return all(
        (v > mx if bit == "1" else v < mn)
        for (mn, mx), bit in zip(w, "1" + code[::-1] + "0")
    )


def screen(down_hi=0.096, ref_error=0.006):
    out = []
    w = crossings(ref_error)
    for pack, r, code in product(
        (3.30, 3.60, 4.10), (1.30, 1.40, 1.50), (*LEVELS, "10")
    ):
        nth = code.count("1")
        lo, hi = span(
            v * (1 + 34800 * a * (1 / (10000 * b) + nth / (64900 * d + sw)))
            + 34800 * a * leak
            for v, a, b, d, sw, leak in product(
                (0.594, 0.606),
                (0.997, 1.003),
                (0.997, 1.003),
                (0.997, 1.003),
                (0, 50),
                (-0.25e-6, 0.25e-6),
            )
        )
        vmin, vmax = lo * r / (r + down_hi), hi * r / (r + 0.070)
        pmin, pmax = vmin * (1 + 0.0294 / r), vmax * (1 + 0.0306 / r)
        # The bank also supplies both gate returns and bleeders, outside the shunt.
        peak = vmax / r
        aux = 2 * hi / (75 * 0.98) + 2 * hi / 980 + hi / 9800 + 0.001
        reserve = pack - hi - (peak + aux) * 0.14
        cm = min(pmin - w[nth][1], w[nth + 1][0] - pmax)
        target = LEVELS.get(code, 0)
        mm = 0.032 * target - max(abs(vmin - target), abs(vmax - target))
        good = (
            mm > 0 and reserve >= 0.05 and match(code, pmin, w) and match(code, pmax, w)
        )
        out.append(
            {
                "pack": pack,
                "ohm": r,
                "code": code,
                "reg_min": lo,
                "reg_max": hi,
                "delivered_min": vmin,
                "delivered_max": vmax,
                "positive_min": pmin,
                "positive_max": pmax,
                "current_max_A": peak,
                "other_A": aux,
                "reserve_V": reserve,
                "class_margin_mV": 1000 * cm,
                "measurement_margin_mV": 1000 * mm,
                "ok": good,
            }
        )
    return out


def short(v=4.2, cap=24, *, delay=2.5, lx=4.7 * 0.8 * 0.8, rgate=75, ref=True):
    # V/us and uH. Until isolation the fault sees at most v across Lguard.
    # This bounds the feed, not the discharge of any capacitance past Lguard.
    if ref:
        lo = (2.5 * 0.994 / (1 + 26.1 * 1.02 / 0.997) - 0.010) / 0.0306
        hi = (2.5 * 1.006 / (1 + 26.1 * 0.98 / 1.003) + 0.010) / 0.0294
    else:
        lo = (3.0 * ratio(1, 30, -1, 0.02) - 0.010) / 0.0306
        hi = (3.37 * ratio(1, 30, 1, 0.02) + 0.010) / 0.0294
    full = hi + 0.020 / 0.0294
    tgate = 14.1e-3 * rgate * 1.02 / 0.65
    peak = full + v * delay / lx if lx > 0 else v / 0.0294
    # Hard fault only: require >=2 V net MAGNETIZING voltage to reach overdrive.
    # After turn-off L's circulating current bypasses the socket, not the catch diode.
    tmax = 5.64 * full / 2 + delay
    return {
        "trip_min_A": lo,
        "trip_max_A": hi,
        "full_overdrive_A": full,
        "peak_A": peak,
        "sense_mV": peak * 30.6,
        "delay_us": delay,
        "min_L_uH": lx,
        "tgate_us": tgate,
        "gate_fits": tgate + 0.65 <= delay,
        "gate_W": 4.2**2 / (rgate * 0.98),
        "resistor_fits": 4.2**2 / (rgate * 0.98) < 0.25,
        "release_bound_us": tmax,
        "stored_uJ": 0.5 * v * v * cap,
        "tail_uJ": 0.5 * v * v * 0.10,
        "shunt_uJ": peak**2 * 0.0306 * tmax,
        "transfer_uJ": v * peak * tmax,
        "magnetic_uJ": 0.5 * 5.64 * peak**2,
        "delay_at_8A_us": (8 - full) * lx / v,
        "bounded": lx > 0 and peak < 8 and peak * 0.0306 < 0.25,
    }


def analogue(error=0.006):
    # Thresholds are electrical, not cell, ambient or thermal-lag measurements.
    def boundary(b, t):
        rates = []
        for s, rt, rb, bb in product((-1, 1), (0.97, 1.03), (0.99, 1.01), (0.98, 1.03)):
            v = ratio(b, t, s) + s * error / 3
            r = 33000 * rt * v / (1 - v)
            rates.append(
                1 / (1 / 298.15 + log(r / (10000 * rb)) / (3380 * bb)) - 273.15
            )
        return span(rates)

    def bus(b, t):
        return tuple(
            (2.5 * (1 + 0.006 * s) + s * error) / ratio(b, t, -s) for s in (-1, 1)
        )

    cc = tuple(
        2.5 * (1 + s * 0.006) * ratio(27.4, 64.9, s) + s * error for s in (-1, 1)
    )
    active = 0.498 + 0.045 + 0.100 * 3.37 / (0.75 * 4.5) + 0.020
    vin = 4.75 - 0.045 * active - 0.120 * 2 * 0.498 - 0.05
    return {
        "cold_range": boundary(7.87 + 6.81, 34.8),
        "hot_range": boundary(7.87, 6.81 + 34.8),
        "cc_V": cc,
        "uv_V": bus(34.8 + 6.81, 33.2),
        "ov_V": bus(34.8, 6.81 + 33.2),
        "active_mA": 1000 * active,
        "charge_headroom_mV": 1000 * (vin - 4.1205 - 0.33),
        "charge_high_mA": 330000 / (680 * 0.99),
        "cv_margin_mV": 1000 * (4.2 - 4.1 * 1.005),
    }


def grace(inductance=4.7, drive_lo=3.21):
    # Compare two *different* delays. Bound both input overdrive and decay separately.
    w = crossings()
    starts = []
    imin = []
    for r in screen():
        if r["ok"]:
            tau = inductance * 1.2 / (r["ohm"] + 0.070)
            positive = w[r["code"].count("1")][1]
            starts.append(-tau * log(1 - positive / r["positive_min"]))
            imin.append(r["delivered_min"] * 0.0294 / r["ohm"])
    low_current = 3.37 * ratio(1, 100, 1, 0.02) + 0.010
    # The capacitor must be near zero at a new assertion. 10 mV maximum initial residue.
    early = -5.62 * 0.997 * 4.7 * 0.94 * log((3.37 - 2.479) / (3.37 - 0.01))
    late = -5.62 * 1.003 * 4.7 * 1.06 * log((drive_lo - 2.521) / drive_lo)
    return {
        "inductance_uH": inductance,
        "rl_max_us": max(starts),
        "min_mask_us": early,
        "max_mask_us": late,
        "rise_margin_us": early - max(starts) - 6,
        "abort_margin_us": 50 - late - 6,
        "min_sense_margin_mV": 1000 * (min(imin) - low_current),
    }


def blank(lx=4.7, initial=0.50, cerr=0.06):
    # Two release sinks in Ublank. Each Q high releases one local R-C.
    lower = ratio(33.2, 10, -1) - 0.010 / 3.23
    upper = ratio(33.2, 10, 1) + 0.010 / 3.23
    early = -5.62 * 0.997 * 4.7 * (1 - cerr) * log((1 - lower) / (1 - initial / 3.23))
    late = -5.62 * 1.003 * 4.7 * (1 + cerr) * log(1 - upper)
    residual = 0.30 + (3.37 - 0.30) * ratio(0.22, 5.62, 1, 0.02)
    g = grace(lx)
    return {
        "min_us": early,
        "max_us": late,
        "start_V": residual,
        "discharge_peak_mA": 3370 / (220 * 0.98),
        "rise_margin_us": early - g["rl_max_us"] - 6,
        "abort_margin_us": 50 - late - 6,
    }


@dataclass
class Pulse:
    width: float
    last: bool = False
    end: float = 0

    def at(self, t, signal, reset=True):
        if not reset:
            self.end = 0
        elif signal and not self.last and t >= self.end:
            self.end = t + self.width
        self.last = signal
        return t < self.end


@dataclass
class Fixture:
    # Times in microseconds. Reset stays deasserted until a commanded power cut.
    a: Actuator = field(default_factory=Actuator)
    times: dict = field(default_factory=lambda: {"A": Pulse(70000), "B": Pulse(71000)})
    probe_windows: dict = field(
        default_factory=lambda: {"A": Pulse(329), "B": Pulse(330)}
    )
    rises: dict = field(default_factory=dict)
    probe_q: set = field(default_factory=set)
    prior: bool = False
    seen_time: float = -1

    def at(self, t, i, *, timers_lost="", mask_failed=False):
        assert t >= self.seen_time
        self.seen_time = t
        live = "".join(
            k
            for k in SIDES
            if self.times[k].at(t, k in i.requests, i.reset) or k in timers_lost
        )
        # A low Q must see a discharged delay before another attempt. Test held-ON cases
        # at two late limits. The two rise times here are externally qualified limits.
        mask = "".join(
            k
            for k in SIDES
            if mask_failed
            or k not in self.rises
            or t - self.rises[k] < {"A": 31.6, "B": 41.7}[k]
        )
        i = replace(i, timer=live, mask=mask)
        pulses = []
        for k in SIDES:
            if not controls(i, k)[2]:
                self.probe_q.discard(k)
            elif i.probe and not self.prior:
                self.probe_q.add(k)
            timed = self.probe_windows[k].at(t, i.probe, i.reset)
            pulses.append(k in self.probe_q and timed and i.probe)
        self.prior = i.probe
        r = self.a.step(i)
        for k, on in zip(SIDES, r["draw"]):
            if on == "1":
                self.rises.setdefault(k, t)
            else:
                self.rises.pop(k, None)
        return dict(**r, probe=bits(pulses), timers=live, mask=mask)


def history(mode, cause, timers_lost="", mask_failed=False):
    # Contract layer deliberately separate from the hardware outputs. Supply ideal
    # off witnesses ONLY in the final positive control, not to make a veto succeed.
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r03"))
    try:
        from study import DIRTY, Guard
    finally:
        sys.path.pop(0)
    charge = mode == "charge"
    s = Guard().reboot()
    assert s.idle() and s.commit(mode) and s.journal == DIRTY
    fx = Fixture()
    idle = Input(requests="", vacant="" if charge else "AB", reg=not charge)
    active = replace(idle, requests="AB")

    def at(t, i):
        return fx.at(t, i, timers_lost=timers_lost, mask_failed=mask_failed)

    def ready(t):
        at(t, idle)
        arm = replace(idle, probe=True)
        at(t + 10, arm)
        assert at(t + 20, replace(arm, strobes="AB"))["probe"] == "00"
        at(t + 30, arm)
        at(t + 2000, replace(active, probe=True))
        assert at(t + 3000, active)[mode] == "00"

    def launch(t):
        p = "00"
        if not charge:
            p = at(t + 7000, replace(active, probe=True))["probe"]
            at(t + 7200, active)
        at(t + 7300, replace(active, strobes="A"))
        r = at(t + 7301, replace(active, strobes="AB"))
        at(t + 7305, active)
        return r, p

    ready(0)
    consent = s.start(
        mode, empty=not charge, pressure=mode == "draw", contact=cause != "lost_contact"
    )
    if consent:
        r, probe = launch(0)
    else:
        probe = at(7000, replace(active, probe=True))["probe"]
        r = at(7200, idle)
    demand = replace(active, ce=charge) if consent else idle
    live = at(7400, demand)
    stimulus = {
        "lost_contact": idle,
        "done": idle,
        "short": replace(demand, over=""),
        "hot": replace(demand, therm=False),
        "loss": replace(demand, cc=False),
        "wrong": replace(demand, match=match("00", 3.20)),
        "occupied": replace(demand, vacant=""),
        "brownout": replace(demand, reset=False),
        "transfer": idle,
        "cancel": idle,
        "timeout": demand,
        "clock": demand,
    }
    stop = stimulus[cause]
    # Stalled U1 cannot withdraw requests. Even the earlier timer has expired at this sample.
    when = 75000 if cause in ("clock", "timeout") else 8000
    trip = at(when, stop)
    if cause == "brownout":
        s = s.reboot()
    elif consent:
        if cause == "timeout":
            if trip[mode] != "11":
                s.stop("timeout")
        elif cause == "clock":
            s = s.reboot()
        else:
            s.check(
                overcurrent=cause == "short",
                thermal=cause != "hot",
                level=3.20 if cause == "wrong" else None,
                cable1=cause == "occupied",
                cc=cause != "loss",
                cancel=cause in ("cancel", "done"),
                req=("draw" if mode == "preheat" else "preheat")
                if cause == "transfer"
                else mode,
            )
    reason = "hard" if s.state == "timeout" else s.state
    held = at(when + 10, active)
    replay = at(when + 20, replace(active, strobes="AB"))
    off = at(when + 100, idle)
    result = {
        "mode": mode,
        "cause": cause,
        "probe": probe,
        "run": r[mode],
        "ce_on": live["ce_n"],
        "ce_off": trip["ce_n"],
        "at_stop": trip[mode],
        "joint_after_stop": trip[mode] == "11",
        "reason": reason,
        "restored": held[mode],
        "pulse": replay[mode],
        "replayed": "11" in (held[mode], replay[mode]),
        "idle": off[mode],
        "held": False,
        "remote": False,
        "fresh_after_clear": "not tested",
    }
    if result["joint_after_stop"] or result["replayed"]:
        return dict(**result, reboot="unresolved")
    assert off[mode] == "00" and not off["fram_block"]
    if not s.locked_out:
        assert not s.finish(off=False, low=False)
        assert s.finish(off=True, low=True, detached=True)
    s = s.reboot()
    result["reboot"] = s.state
    if s.locked_out:
        result["held"] = s.service(True, True)
        s.service(False, True)
        result["remote"] = s.service(True, True, local=False)
        s.service(False, True)
        assert s.service(True, True)
    assert (
        s.state == "locked"
        and s.idle()
        and s.commit(mode)
        and s.start(mode, empty=not charge)
    )
    ready(300000)
    result["fresh_after_clear"] = launch(300000)[0][mode]
    return result


def discharge(v, c, l, r, i, f, *, bypass=False):
    """Series L/R. C bank, with feed up to f clamped at v. Units V, A, us, uH, uF, uJ.
    Stop at first peak if it precedes isolation. Never count that peak as a cutoff.
    """
    from math import atan2, cos, sin, sqrt

    if bypass:
        return {"peak_A": v / r, "detected": False, "cut": False}
    assert 0 <= i < v / r and (f == 0 or i <= f < v / r)
    threshold = short()["full_overdrive_A"]

    # While supply stays at v, i = v/r + (i0 - v/r) exp(-t*r/l).
    def reach(x):
        return -l / r * log((v - r * x) / (v - r * i))

    tc = reach(f) if f else 0
    mid = max(i, f)
    gamma = r / (2 * l)
    omega = sqrt(1 / (l * c) - gamma * gamma)
    a = mid - f
    slope = (v - r * mid) / l
    b = (slope + gamma * a) / omega
    peak_t = tc + atan2(slope, omega * a + gamma * b) / omega

    def state(t):
        if t <= tc:
            it = v / r + (i - v / r) * exp(-r * t / l)
            return it, v, v * (v * t - l * (it - i)) / r
        dt = t - tc
        cs, sn = cos(omega * dt), sin(omega * dt)
        it = f + exp(-gamma * dt) * (a * cs + b * sn)
        derivative = exp(-gamma * dt) * (slope * cs - (omega * a + gamma * b) * sn)
        vt = r * it + l * derivative
        fed = v * (v * tc - l * (mid - i)) / r + f * (
            r * (f * dt + c * (v - vt)) + l * (it - mid)
        )
        return it, vt, fed

    detected = state(peak_t)[0] >= threshold
    end = peak_t
    if detected:
        low, high = 0, peak_t
        for _ in range(52):
            h = (low + high) / 2
            if state(h)[0] >= threshold:
                high = h
            else:
                low = h
        end = min(peak_t, high + 2.5)
    it, vt, fed = state(end)
    e0 = 0.5 * (v * v * c + l * i * i)
    el = 0.5 * l * it * it
    ec = 0.5 * c * vt * vt
    dissipated = e0 + fed - el - ec
    return {
        "v": v,
        "c_uF": c,
        "L_uH": l,
        "R_ohm": r,
        "initial_A": i,
        "feed_limit_A": f,
        "detected": detected,
        "cut": end < peak_t,
        "end_us": end,
        "peak_A": it,
        "bank_V": vt,
        "start_uJ": e0,
        "fed_uJ": fed,
        "delivered_uJ": dissipated,
        "caught_uJ": el if end < peak_t else 0,
        "remaining_uJ": ec if end < peak_t else ec + el,
    }


def unused(mode, revoke):
    i = Input(reg=mode != "charge", requests="", probe=True)
    a = Actuator(revoke_unused=revoke)
    a.step(i)
    a.step(replace(i, strobes="AB"))
    a.step(i)
    a.step(replace(i, requests="AB"))
    live = replace(i, requests="AB", probe=False)
    a.step(live)
    a.step(
        replace(live, requests="")
    )  # withdrawal before either output received a clock
    a.step(live)
    return a.step(replace(live, strobes="AB"))[mode]


def release(width, skew=0.20):
    # In us. Bound pulse shrink from the raw pins to /CLR, not just pin propagation.
    return {
        "width_us": width,
        "shrink_us": skew,
        "received": width - skew >= 0.0033,
        "margin_ns": (width - skew) * 1000 - 3.3,
    }


def pulse_at(clear_deassert_ns, rise_ns, fall_ns, next_rise_ns):
    # LVC latch timing at 3.3 V. This does not prove token or logic propagation.
    return (
        rise_ns - clear_deassert_ns >= 2
        and fall_ns - rise_ns >= 3.3
        and next_rise_ns - fall_ns >= 3.3
    )


def timing_grid(old):
    rows = []
    for n, case in enumerate(old):
        width = case["loss_us"]
        seen = release(width)
        r = challenge(
            "charge",
            case["lane"],
            "AB",
            fault="" if seen["received"] else "missBoth",
            spend=True,
        )
        rows.append(
            dict(
                old_row=n + 2,
                lane=case["lane"],
                old_edge=case["glitch"],
                **seen,
                new_edge=r["pulse"],
                fresh=r["fresh"],
            )
        )
    return rows


def grant(c1, c2, out1, out2, bus, *, fresh=True):
    if not fresh or not 4.75 <= bus <= 5.05 or out1 != 0:
        return False
    high, low = max(c1, c2), min(c1, c2)
    raw = high > analogue()["cc_V"][1]
    return (
        raw
        and 0 <= low <= 0.12
        and (
            (0.78 <= high <= 1.10 and out2 == 1) or (1.44 <= high <= 1.92 and out2 == 0)
        )
    )


def counterexamples():
    # The normal authority is not an independent validator of its own intentions.
    a = Actuator()
    idle = Input(requests="", probe=True, reg=True)
    go = replace(idle, requests="AB", probe=False)
    for i in (
        idle,
        replace(idle, strobes="AB"),
        idle,
        replace(idle, requests="AB"),
        go,
    ):
        a.step(i)
    false_session = a.step(
        replace(go, strobes="AB", match=False, mask="AB", current="")
    )
    return {
        "fault_before_first_clock": unused("draw", True),
        "unused_survives_without_clear": unused("draw", False),
        "mcu_replays_all_idle_and_drive_pins": false_session["draw"],
        "masked_wrong_output": history("draw", "wrong", mask_failed=True)["at_stop"],
        "coupled_missed_release": challenge(
            "charge", "AB", fault="missBoth", spend=True
        )["loss"],
        "single_timer_lost": history("draw", "timeout", timers_lost="A")["at_stop"],
        "both_timers_stuck": history("draw", "timeout", timers_lost="AB")["at_stop"],
        "bypassed_choke_A": discharge(4.2, 24, 3.008, 0.0294, 0, 0, bypass=True)[
            "peak_A"
        ],
    }


def package_cut(mode, fault, split=True, *, wired=False, cause=None):
    """Settled high outputs on one package during a demand, after the valid strobes fall.
    No new MCU edges before held. Only the live load sinks are scored here.
    """
    assert mode in ("draw", "preheat")
    timeout = (
        (fault in ("Ut", "Utp", "Uc", "Uqual")) if cause is None else cause == "expiry"
    )
    i = Input(reg=True, requests="", probe=True)
    a = Actuator()
    for event in (i, replace(i, strobes="AB"), i, replace(i, requests="AB")):
        a.step(event)
    high = Input(reg=True)
    a.step(replace(high, strobes="A"))
    a.step(replace(high, strobes="AB"))
    start = a.step(high)[mode]

    def high_output(owner, value):
        return owner == fault or value

    timer_a = high_output("Ut", not timeout)
    timer_b = high_output("Utp" if split else "Ut", not timeout)
    pair_a = high_output("Uc", timer_a and timer_b)
    pair_b = high_output("Uqual" if split else "Uc", timer_a and timer_b)
    # Timing demand uses valid level. Voltage demand has both current signals high.
    correct_voltage = timeout or cause == "loss_of_current"
    pos = 2.60 if correct_voltage else 3.20
    t = [pos > mx for mn, mx in crossings()]
    # Active-high package fault means released drains, not the ability to source a shared net.
    above_min = high_output("Ulevel", t[0])
    below_max = high_output("Ulevel", not t[3])
    middle = high_output("Ulevel", t[1])
    upper = high_output("Ulevel", t[2])
    # Low intent on both pins. A forced high on an open drain cannot mask another sink.
    measured = (
        above_min
        and below_max
        and high_output("Umatch", not middle)
        and high_output("Umatch", not upper)
    )
    current_ok = high_output("Uvalid", cause != "loss_of_current")
    verified = (
        (measured and high_output("Umatch", current_ok))
        if wired
        else high_output("Uvalid", measured and current_ok)
    )
    ma = high_output("Ublank", False)
    mb = high_output("Ubus" if split else "Ublank", False)
    mon_a = high_output("Uor", ma or verified)
    mon_b = high_output("Ustay" if split else "Uor", mb or verified)
    # Strobe pins are low throughout: clear can only REMOVE stored permission.
    # Other outputs forced high (e.g., PREP and BUSY) cannot clock UfA/UfB.
    for k, pair, mon in [("A", pair_a, mon_a), ("B", pair_b, mon_b)]:
        pre = pair and k in high.vacant and k in high.over and high.reg
        quiet = high_output("Uc", high.pg and not high.probe)
        if not (pre and quiet and mon):
            a.q[k, 1] = False
    cut = bits(a.q[k, 1] for k in SIDES)
    held = a.step(high)[mode]
    a.step(replace(i, probe=False))
    for event in (i, replace(i, strobes="AB"), i, replace(i, requests="AB"), high):
        a.step(event)
    fresh = a.step(replace(high, strobes="AB"))[mode]
    return {
        "mode": mode,
        "fault": fault,
        "split": split,
        "wired": wired,
        "demand": "expiry" if timeout else (cause or "wrong class"),
        "probe_idle": bits(
            [
                high_output("Uvalid", False),
                high_output("Uqual" if wired else "Uvalid", False),
            ]
        ),
        "observed": bits([timer_a, timer_b]),
        "pair": bits([pair_a, pair_b]),
        "mask": bits([ma, mb]),
        "mon": bits([mon_a, mon_b]),
        "start": start,
        "stop": cut,
        "held": held,
        "new": fresh,
    }


def check_package(mode, fault, cause=None):
    return package_cut(mode, fault, split=True, wired=True, cause=cause)
