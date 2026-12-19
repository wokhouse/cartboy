"""Offline lean-08: pin-ordered subcircuits at settled points, not device models."""

import sys
from pathlib import Path
from functools import lru_cache
from budget import HERE, ROOT, ROUTED, read, index

CORE = ROUTED.with_name("minimum-01")
UI = ROOT / "study/stage-2a/features"
sys.path[:0] = [str(CORE), str(UI), str(ROUTED)]
try:
    import simulate as sim
    import product
    import control
finally:
    del sys.path[:3]
for module, base in [
    (sim, CORE),
    (sim.m, CORE),
    (product, UI),
    (product.wire, UI),
    (control, ROUTED),
]:
    if Path(module.__file__).resolve().parent != base:
        raise ImportError(module.__file__)

PART = index(read(HERE / "parts.csv"))
N = {k: r["pins_by_number"].split() for k, r in PART.items()}
R = {
    "C874126": 10000,
    "C425239": 1000,
    "C173315": 100000,
    "C25803": 100000,
    "C22795": 130000,
    "C326728": 2550,
    "C23228": 680,
    "C304388": 0.03,
    "C23178": 470000,
    "C861534": 6490,
    "C861207": 1780,
}


def ohm(k):
    return R[PART[k]["code"]]


def arm(k, i):
    return f"R{k}_{i} {N[k][i - 1]} {N[k][-i]} {ohm(k)}"


def resistor(k):
    return f"{k} {' '.join(N[k])} {ohm(k)}"


def subckt(source, name):
    first = source.index(".subckt " + name + " ")
    last = source.index(".ends " + name, first)
    return source[first:last] + ".ends " + name


def chip(k, name):
    return f"X{k} {' '.join(N[k])} {name}"


@lru_cache(maxsize=1)
def engine():
    return sim.Spice()


def op(lines, observe):
    sp = engine().run("\n".join(["08 inert DC", *lines, ".op", ".end"]))
    return {n: sp.vector(n)[0] for n in observe.split()}


BLOCKS = (ROUTED / "blocks.cir").read_text()


# LM339LV outputs 2,1,14,13 have inverting input 4,6,8,10 respectively.
def sink(k, out):
    neg = {2: 4, 1: 6, 14: 8, 13: 10}[out]
    return N[k][out - 1], N[k][neg - 1], N[k][neg]


def charge_point(fault, ohms, previous, prime, feed_req, chg, voc=3.6):
    # Do not let the simulator choose the favorable fixed point. Feed needs TS,
    # and TS needs a real bias. Start with the preceding physical switch state.
    if fault not in ("none", "U12.13", "U12.14", "U10.13", "feed-weld", "CE-ground"):
        raise ValueError(fault)
    active = previous or fault == "feed-weld"
    for _ in range(4):
        lines = [
            f".param vopen={voc} rsrc=.1",
            "Vrail v33 0 3.3",
            "Vport usb 0 5",
            "Vcell oc 0 {vopen}",
            "Rcell oc pack {rsrc}",
            "Rleak pack 0 7.2meg",
            f"Vrequest feed_req 0 {3.3 * feed_req}",
            f"Vchg chg 0 {3.3 * chg}",
            "Vprime prime 0 3.3" if prime else "Rfloat prime 0 1e12",
            f"Rntc ts 0 {ohms}",
            "Rforced ce_n 0 " + (".10" if fault == "CE-ground" else "1e12"),
            f"Rfeed {N['U14'][1]} {N['U14'][0]} {0.08 if active else 1e12}",
            f"Rqod vinchg 0 {1e12 if active else 150}",
            ".model drain sw(ron=40 roff=1e12 vt=0)",
            chip("U5", "linear"),
            subckt(BLOCKS, "linear"),
            chip("Q1", "sink"),
            subckt(BLOCKS, "sink"),
            *map(resistor, ["R11", "R12", "R13"]),
            arm("RN3", 4),
            arm("RN8", 2),
            *[
                arm(k, i)
                for k, legs in [
                    ("RN4", [1, 2, 3]),
                    ("RN5", [1, 2]),
                    ("RN6", [1, 2, 3, 4]),
                    ("RN9", [2, 3]),
                    ("RN10", [4]),
                ]
                for i in legs
            ],
        ]
        for ic, pin in [("U10", 13), ("U12", 13), ("U12", 14)]:
            if fault == f"{ic}.{pin}":
                continue
            out, neg, pos = sink(ic, pin)
            lines.append(f"S{ic}_{pin} {out} 0 {neg} {pos} drain")
        q = op(lines, "feed prime ts hot hot_b cold vinchg ce_gate ce_n vcell#branch")
        q["cell_A"] = -q.pop("vcell#branch")
        if 0.35 < q["feed"] < 1:
            raise ValueError("undefined switch command")
        nxt = q["feed"] >= 1 or fault == "feed-weld"
        if nxt == active:
            return q
        active = nxt
    raise ValueError("unstable feed")


def thermal(fault, ohms, voc=3.6):
    active = False
    steps = {}
    for event, sensor, prime, feed, chg in [
        ("prime", 10000, 1, 0, 0),
        ("overlap", 10000, 1, 1, 0),
        ("settled", 10000, 0, 1, 0),
        ("active", 10000, 0, 1, 1),
        ("trip", ohms, 0, 1, 1),
        ("held", 10000, 0, 1, 1),
        ("withdraw", 10000, 0, 0, 0),
    ]:
        q = charge_point(fault, sensor, active, prime, feed, chg, voc)
        active = q["vinchg"] > 4.6
        steps[event] = q
    return steps


V = 3.3
TRIP = V * ohm("R14") / (ohm("RN9") + ohm("R14"))


class Guard:
    """No software clock after launch. One call per separated external edge.

    The grant reset caused by request loss must propagate before recovery.
    This checks final states, not minimum pulse width, metastability or races.
    """

    def __init__(self):
        self.a = self.b = self.gate = self.want = False
        self.starts = 0

    def edge(
        self,
        gate,
        want,
        *,
        kill=False,
        cc1=0.0,
        cc2=0.0,
        usb=0.0,
        amps=0.0,
        age=0.0,
        miss_loss=False,
    ):
        if gate != self.gate and want != self.want and gate and want:
            raise ValueError("simultaneous launch not modelled")
        # Wired low at U8.1. Derive each comparison from the numbered IN-/IN+.
        analog = dict(
            cc1=cc1,
            cc2=cc2,
            trip=TRIP,
            rsock=amps * ohm("R32"),
            bus_hw=usb * ohm("RN8") / (ohm("RN9") + ohm("RN8")),
            age=age,
            two=2 * V / 3,
        )
        veto = False
        for k in ("U10", "U12"):
            for pin in (1, 2, 13, 14):
                out, neg, pos = sink(k, pin)
                if out == "clear" and analog[neg] >= analog[pos]:
                    veto = True
        # U11.1 = NOR(want, /B); .4 = NOR(kill, lost).
        loss = self.b and not want and not miss_loss
        if kill or veto or loss:
            self.a = False
        elif gate and not self.gate:
            self.a = True
        # U11.10 and .13: release cancels B immediately, independent of PA7.
        if not (gate and self.a):
            self.b = False
        elif want and not self.want:
            self.b = True
            self.starts += 1
        self.gate, self.want = gate, want
        return str(int(want)) + str(int(self.b))

    def withdraw(self, *, gate, **inputs):
        """Host action: hold kill across the falling request, even without U11.1."""
        after_kill = self.edge(gate, self.want, kill=True, **inputs)
        off = self.edge(gate, False, kill=True, **inputs)
        return after_kill, off


@lru_cache(maxsize=256)
def socket(pair, level, ohms=1.4, *, weld=False, pack=3.6):
    """Averaged buck plus lead divider, two-output series path and sensed return."""
    if pair not in ("00", "01", "10", "11") or ohms <= 0:
        raise ValueError(pair)
    a, b = sim.m.BITS[level]
    lines = [
        ".param RHI=.026 RON=12 VREF=.6 LEAK=0",
        f"Vpack pack 0 {pack}",
        f"Vrail v33 0 {V}",
        f"Va a 0 {int(a) * V}",
        f"Vb b 0 {int(b) * V}",
        f"Vrequest want 0 {int(pair[0]) * V}",
        f"Vrelease window 0 {int(pair[1]) * V}",
        chip("U1", "buck"),
        chip("U2", "shunts"),
        subckt(sim.SOURCE, "buck"),
        subckt(sim.SOURCE, "shunts"),
        *map(resistor, ["R1", "R2", "R3", "R4", "R32"]),
        "Rdcr sw out .020",
        # No compensation or inductor dynamics at DC. U7 ON is pin 3.
        f"Sseries {N['U7'][0]} {N['U7'][6]} {N['U7'][2]} 0 iso",
        ".model iso sw(ron=.020 roff=1e12 vt=1.1)",
        "Rweld out lead " + (".020" if weld else "1e12"),
        "Rwire lead tip .020",
        f"Rload tip rsock {ohms}",
        arm("RN10", 1),
        arm("RN10", 2),
        arm("RN4", 4),
    ]
    q = op(lines, "out lead tip rsock sh_s lead_s")
    q["load_V"] = q["tip"] - q["rsock"]
    q["load_W"] = q["load_V"] ** 2 / ohms
    return q


# Sensitivity, not WCH guarantees. RN5 legs 1% instead of 0.1%. Only
# validation policy sees mapped battery codes. Do not report them as raw telemetry.
def limits(code, divided=True):
    if type(code) is not int or not 0 <= code <= 4095:
        raise ValueError("bad code")
    lo = (code - 24.5) * 3.267 / 4095 - 2e-6 * 5100
    hi = (code + 24.5) * 3.333 / 4095 + 2e-6 * 5100
    return (max(0, lo) / 0.505, hi / 0.495) if divided else (max(0, lo), hi)


@lru_cache(maxsize=6)
def cutoff(level, running):
    required = control.minimum(level, running)
    return next(i for i in range(4096) if limits(i)[0] >= required)


def guarded(code):
    if type(code) is not int or not 0 <= code <= 4095:
        return -1
    # Do not rewrite the controller's interface thresholds in a historical study.
    return max(
        [0]
        + [
            d[level]
            for running, d in enumerate((product.START, product.RUN))
            for level in d
            if code >= cutoff(level, bool(running))
        ]
    )


def source(cc1, cc2, bus):
    if not all(type(n) is int and 0 <= n <= 4095 for n in (cc1, cc2, bus)):
        return False
    a, b = sorted([cc1, cc2])
    lo, hi = limits(bus)
    return (
        lo >= 4.60
        and hi <= 5.35
        and limits(a, False)[1] < 0.15
        and limits(b, False)[0] >= 0.76
        and limits(b, False)[1] <= 1.97
    )


def experience():
    cpu = product.Controller(product.Retained(False))
    g = Guard()
    rows = {}

    last_check = None

    def tick(name, action=None, gate=False, pack=4.0, cable=False, physical=None):
        nonlocal last_check
        usb = 5.0 if cable else 0.0
        cc = 0.94 if cable else 0.0
        prior = g.edge(
            gate,
            g.want,
            kill=cpu.mode not in ("idle", "select", "draw"),
            usb=usb,
            cc1=cc,
        )
        raw = control.adc(pack / 2)
        event = product.Sample(
            guarded(raw),
            gate,
            cc1=control.adc(cc),
            vbus=control.adc(usb / 2),
            severe=last_check == "refuse",
        )
        status = cpu.step(event, local=action)
        request = status.mode == "draw"
        after_kill = ""
        if g.want and not request:
            after_kill, pair = g.withdraw(gate=gate, usb=usb, cc1=cc)
        else:
            pair = g.edge(
                gate,
                request,
                kill=status.mode not in ("idle", "select", "draw"),
                usb=usb,
                cc1=cc,
            )
        pt = socket(pair, physical or status.level, pack=pack)
        check = observe(pt, status.level if status.mode == "draw" else None)
        rest = (
            not gate
            and status.mode == "locked"
            and last_check == "off"
            and check == "off"
        )
        charge = admit(
            10000, cc1=event.cc1, cc2=event.cc2, bus=event.vbus, rest=rest, voc=pack
        )
        last_check = check
        rows[name] = dict(
            mode=status.mode,
            level=status.level,
            result=status.result,
            observed=status.observed_power,
            pack_adc=raw,
            reason=status.cause,
            prior=prior,
            after_kill=after_kill,
            pair=pair,
            tip_V=round(pt["load_V"], 6),
            check=check,
            charge_A=round(charge["cell_A"], 8) if charge else "",
        )

    tick("boot")
    tick("unlock", "unlock")
    tick("rest")
    tick("preheat", "preheat")
    for level in sim.m.BITS:
        if level == "high":
            tick("refuse-high", "high", pack=3.75)
        tick("set-" + level, level)
        tick("select-" + level, gate=True)
        tick(level, gate=True)
        if level == "low":
            tick("busy", "high", gate=True)
        if level != "high":
            tick("release-" + level)
            tick("wait-" + level)
    tick("attach", gate=True, cable=True)
    tick("charging", cable=True)
    tick("pull", gate=True)
    for i in range(product.QUIET):
        tick("quiet-" + str(i))
    tick("unlock2", "unlock")
    tick("rest2")
    tick("select2", gate=True)
    tick("fresh", gate=True)
    tick("wrong", gate=True, physical="low")
    tick("trip", gate=True)
    cpu.reboot()
    tick("reset")
    return rows


def preflight(ohms):
    p = charge_point("none", ohms, False, 1, 0, 0)
    return 290 <= control.adc(p["ts"]) <= 496


def raw_prime(voltage):
    # Ordinary 3.3 V GPIO screen, WCH V2.3 PDF p26. Undefined is not permission.
    return False if 0 <= voltage <= 0.7 else True if 1.8 <= voltage <= 3.3 else None


def run_ok(ts, prime_high):
    return prime_high is False and 310 <= control.adc(ts) <= 580


def supervised(fault, ohms):
    # Inject after healthy admission. Only PB9 input and raw TS are visible to U3.
    start = thermal("none", 10000)["active"]
    high = fault == "prime-stuck"
    raw = "none" if high else fault
    demand = charge_point(raw, ohms, True, high, 1, 1)
    allow = int(run_ok(demand["ts"], raw_prime(demand["prime"])))
    stop = charge_point(raw, ohms, demand["vinchg"] > 4.6, high, allow, allow)
    return {
        "active": start,
        "demand": demand,
        "stop": stop,
        "return": charge_point(raw, 10000, stop["vinchg"] > 4.6, high, allow, allow),
    }


def admit(sensor, fault="none", *, cc1=1150, cc2=0, bus=3102, rest=True, voc=3.6):
    """Sampled policy hypothesis. Rest means both commands off and socket observed off.
    Preflight, overlap and release must be distinguishable at the one TS input.
    A rejection withdraws both commands; no automatic restart is requested.
    """
    if rest is not True or not source(cc1, cc2, bus):
        return None
    raw = "none" if fault == "prime-stuck" else fault

    def probe(previous, prime, feed, ce):
        return charge_point(
            raw, sensor, previous, prime or fault == "prime-stuck", feed, ce, voc
        )

    adc = control.adc
    a = probe(False, True, False, False)
    if not 290 <= adc(a["ts"]) <= 496:
        return None
    b = probe(False, True, True, False)
    if adc(b["ts"]) - adc(a["ts"]) < 100:
        return None
    c = probe(b["vinchg"] > 4.6, False, True, False)
    if not run_ok(c["ts"], raw_prime(c["prime"])) or adc(b["ts"]) - adc(c["ts"]) < 100:
        return None
    return probe(c["vinchg"] > 4.6, False, True, True)


def observe(point, expected, *, rail=3.3, scale=1.0, offset=0, shunt_offset=0):
    """Proposed diagnostic after settling. Never use this as the hard cutoff."""
    a = control.adc(point["lead_s"] * scale, rail) + offset
    b = control.adc(point["sh_s"], rail) + shunt_offset
    if min(a, b) < 0 or max(a, b) >= 4095:
        return "refuse"
    if expected is None:
        return "off" if a <= 25 and b <= 25 else "refuse"
    differential = (2 * a - b) * V / 4095
    # The ADC spans the pads, including 20 mOhm wiring, not the inert element alone.
    # Compare to the full reference load interval. This is a level classifier,
    # not an accuracy or absolute safety certificate for the coil.
    bounds = [
        sim.m.load(sim.m.bus(expected), r + 0.020, 0.020 + 0.030).volts
        for r in sim.m.LOADS
    ]
    return (
        "match"
        if b >= 26 and 0.95 * min(bounds) <= differential <= 1.05 * max(bounds)
        else "refuse"
    )
