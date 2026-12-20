"""Desk comparison: spaced digital edges and inert DC points, never physical timing."""

from functools import cache, lru_cache

import design
from design import old

EVENTS = {"release", "cc1", "cc2", "bus", "overcurrent", "timeout"}


@cache
def pins(version):
    items = design.candidate(version)
    design.check(items, version)
    return {k: [None, *row["pins_by_number"].split()] for k, row in items.items()}


def veto(version, event):
    # Nominal external stimuli are independent of any software indications.
    if event is not None and event not in EVENTS:
        raise ValueError(event)
    p = pins(version)
    analog = {
        "cc1": 0.42 * (event == "cc1"),
        "cc2": 0.42 * (event == "cc2"),
        "bus_hw": (5 / 11) * (event == "bus"),
        "trip": old.TRIP,
        "rsock": old.ohm("R32") * 3 * (event == "overcurrent"),
        "age": 2.4 * (event == "timeout"),
        "two": 2 * old.V / 3,
    }
    return any(
        analog[p[ic][neg]] >= analog[p[ic][neg + 1]]
        for ic in ("U10", "U12")
        for out, neg in ((2, 4), (1, 6), (14, 8), (13, 10))
        if p[ic][out] == "clear"
    )


class Guard:
    """'cpu' and 'level' are deliberately weakened controls, not inventories.
    Bit order on input: bit 0 permit, bit 1 want. Output string U1.1 then U7.3.
    """

    def __init__(self, version):
        if version not in ("select", "mcu", "cpu", "level"):
            raise ValueError(version)
        self.version = version
        self.a = self.b = self.gate = self.want = False

    def edge(self, gate, drives, event=None, *, clamp_open=False):
        want = bool(drives & 2)
        allow = bool(drives & 1)
        if (gate and not self.gate) and (want and not self.want):
            raise ValueError("unresolved simultaneous rise")
        trip = veto("select" if self.version == "select" else "mcu", event)
        if self.version == "cpu":
            self.b = want and allow
        elif self.version == "level":
            self.b = want and allow and gate and not trip
        else:
            # 08E U11.1 automatically cancels a spent grant on lost want.
            # mcu removes that path; PB12 must revoke before PA7 falls.
            lost = self.version == "select" and self.b and not want
            if not allow or lost or trip:
                self.a = False
            elif gate and not self.gate:
                self.a = True
            # U8.13 = U11.13, or gate via RN10.3:6 pulled low by Q3 on deny.
            accept = gate and (self.a or (self.version == "mcu" and clamp_open))
            if not accept:
                self.b = False
            elif want and not self.want:
                self.b = True if self.version == "select" else self.a
        self.gate, self.want = gate, want
        return str(int(want)) + str(int(self.b))


@lru_cache(maxsize=768)
def socket(pair, mask, load=1.4, *, pack=3.6, weld=False, ron=10):
    """Same DC buck as 08; these are separate, fixed 10k legs, not shunts."""
    if (
        pair not in ("00", "01", "10", "11")
        or mask not in range(4)
        or load <= 0
        or ron <= 0
    ):
        raise ValueError("stimulus")
    p = pins("select")

    def component(k, tail):
        return f"{k} {' '.join(p[k][1:])} {tail}"

    def branch(k, i):
        return f"R{k}_{i} {p[k][i]} {p[k][-i]} {old.ohm(k)}"

    lines = [
        ".param RHI=.026 VREF=.6 LEAK=0",
        f"Vpack pack 0 {pack}",
        f"Vreq want 0 {float(pair[0]) * 3.3}",
        f"Vwin window 0 {float(pair[1]) * 3.3}",
        "X" + component("U1", "buck"),
        old.subckt(old.sim.SOURCE, "buck"),
        component("R1", 6650),
        component("R4", old.ohm("R4")),
        *(branch("RN1", i) for i in (1, 2, 3, 4)),
        f"Ra a 0 {ron if mask & 1 else 1e12}",
        f"Rb b 0 {ron if mask & 2 else 1e12}",
        "Rdcr sw out .020",
        f"Siso {p['U7'][1]} {p['U7'][7]} {p['U7'][3]} 0 swiso",
        ".model swiso sw(ron=.020 roff=1e12 vt=1.1)",
        "Rweld out lead " + (".020" if weld else "1e12"),
        "Rwire lead tip .020",
        f"Rdummy tip rsock {load}",
        component("R32", old.ohm("R32")),
        branch("RN10", 1),
        branch("RN10", 2),
        branch("RN4", 4),
    ]
    result = old.op(lines, "out fb a b lead tip rsock lead_s sh_s")
    result["load_V"] = result["tip"] - result["rsock"]
    return result


class Driver:
    """Edges reach hardware before a controller sample. Read pins, not fault names."""

    def __init__(self, version):
        from host import Policy

        self.cpu = Policy()
        self.guard = Guard(version)

    def sample(self, op=0, *, gate=False, pack=4.0, load=1.4, event=None, forced=None):
        cpu = self.cpu
        st = cpu.state
        hw = self.guard
        drives, previous = st.drives, st.mask
        before = hw.edge(gate, drives, event)
        physical = previous if forced is None else forced
        q = socket(before, physical, load, pack=pack)
        adc = old.control.adc
        new = cpu.tick(
            pack=adc(pack / 2),
            cc1=adc(0.42 if event == "cc1" else 0),
            cc2=adc(0.42 if event == "cc2" else 0),
            bus=adc(2.5 if event == "bus" else 0),
            lead=adc(q["lead_s"]),
            shunt=adc(q["sh_s"]),
            gate=gate,
            window_n=not hw.b,
            action=op,
        )
        first = hw.edge(gate, cpu.lib.first_write(drives, new), event)
        pair = hw.edge(gate, new, event)
        if st.mask != previous and (before != "00" or first != "00" or pair != "00"):
            raise AssertionError("selector changed under drive")
        after = socket(pair, st.mask if forced is None else forced, load, pack=pack)
        return {
            "version": hw.version,
            "mode": st.mode,
            "mask": st.mask,
            "gate": int(gate),
            "before": before,
            "first": first,
            "pair": pair,
            "request": new,
            "load_V": round(after["load_V"], 6),
            "observed_before_V": round(q["load_V"], 6),
            "severe": st.severe,
        }


def gap(version, observed):
    """A pulse at the physical want net, not a commanded stop or a re-arm."""
    from host import ALLOW, UNLOCK

    d = Driver(version)
    d.sample()
    d.sample(UNLOCK)
    d.sample()
    d.sample(gate=True)
    start = d.sample(gate=True)["pair"]
    during = d.guard.edge(True, ALLOW)
    q = socket(during, 0)
    if observed:
        adc = old.control.adc
        d.cpu.tick(
            gate=1, window_n=not d.guard.b, lead=adc(q["lead_s"]), shunt=adc(q["sh_s"])
        )
        d.guard.edge(True, d.cpu.state.drives & 1)
    final = d.guard.edge(True, d.cpu.state.drives)
    return {
        "version": version,
        "sampled": int(observed),
        "start": start,
        "gap": during,
        "restored": final,
        "restored_V": round(socket(final, 0)["load_V"], 6),
        "mode": d.cpu.state.mode,
    }


@lru_cache(maxsize=160)
def charge_point(fault, ohms, active, commands):
    """08E DBV: pin 1 IN, 3 ON, 4 NC, 5 QOD tied to 6 OUT. 5 V DC sensitivity."""
    if fault not in ("none", "CE-ground", "U12.14", "U12.13", "U10.13", "feed-weld"):
        raise ValueError(fault)
    p = pins("select")
    u = p["U14"]
    assert u[5] == u[6] and u[4] == "nc_slew"
    for ref in ("Q1", "U5", "U10", "U12", "RN3", "RN4", "RN5", "RN6", "RN9"):
        assert p[ref][1:] == old.N[ref]
    assert (p["RN10"][4], p["RN10"][5]) == ("hot_b", "0")  # separate arm
    assert (p["RN8"][2], p["RN8"][7]) == ("feed_req", "feed")
    prime, feed, ce = [int(bool(commands & bit)) for bit in (1, 2, 4)]
    active = active or fault == "feed-weld"
    for _ in range(4):
        deck = [
            ".param vopen=3.6 rsrc=.1",
            "Vrail v33 0 3.3",
            "Vport usb 0 5",
            "Vcell oc 0 {vopen}",
            "Rcell oc pack {rsrc}",
            "Rleak pack 0 7.2meg",
            f"Vreq feed_req 0 {feed * 3.3}",
            f"Vchg chg 0 {ce * 3.3}",
            "Vprime prime 0 3.3" if prime else "Rfloat prime 0 1e12",
            f"Rntc ts 0 {ohms}",
            "Rforced ce_n 0 " + (".1" if fault == "CE-ground" else "1e12"),
            f"Rfeed {u[1]} {u[6]} {0.08 if active else 1e12}",
            f"Rqod {u[5]} {u[2]} {1e12 if active else 150}",
            ".model drain sw(ron=40 roff=1e12 vt=0)",
            old.chip("U5", "linear"),
            old.subckt(old.BLOCKS, "linear"),
            old.chip("Q1", "sink"),
            old.subckt(old.BLOCKS, "sink"),
            *map(old.resistor, ["R11", "R12", "R13"]),
            old.arm("RN3", 4),
            old.arm("RN8", 2),
            *(
                old.arm(k, i)
                for k, arms in [
                    ("RN4", [1, 2, 3]),
                    ("RN5", [1, 2]),
                    ("RN6", [1, 2, 3, 4]),
                    ("RN9", [2, 3]),
                    ("RN10", [4]),
                ]
                for i in arms
            ),
        ]
        for ic, pin in [("U10", 13), ("U12", 13), ("U12", 14)]:
            if fault != f"{ic}.{pin}":
                out, neg, pos = old.sink(ic, pin)
                deck.append(f"S{ic}_{pin} {out} 0 {neg} {pos} drain")
        q = old.op(deck, "feed prime ts vinchg ce_n vcell#branch")
        level = q[u[3]]
        if 0.35 < level < 1:
            raise ValueError("undefined EN")
        on = level >= 1 or fault == "feed-weld"
        if active == on:
            return {
                "commands": commands,
                "active": on,
                "ts": old.control.adc(q["ts"]),
                "prime": int(old.raw_prime(q["prime"]) is not False),
                "ce_n": round(q["ce_n"], 5),
                "vin": round(q["vinchg"], 5),
                "cell_A": round(-q["vcell#branch"], 8),
            }
        active = on
    raise ValueError("unsettled feed")


def charging(fault, *, early=False, cold_start=False, trip=22897):
    from host import Charge, Policy

    c = Charge()
    cpu = Policy()
    x = {"cc1": 1150, "bus": 3102}
    sensor = trip if cold_start else 10000
    f = fault if early else "none"
    result = {}
    q = charge_point(f, sensor, False, 0)

    def tick(label, ohms):
        nonlocal q
        cpu.tick(**x)
        commands = c.tick(cpu, x, q["ts"], q["prime"])
        q = charge_point(f, ohms, q["active"], commands)
        result[label] = q

    for phase in ("rest", "probe", "overlap", "settle", "active"):
        tick(phase, sensor)
    f = fault
    q = charge_point(f, trip, q["active"], q["commands"])
    result["cold"] = q  # demand with no CPU progress; may instead be the hot control
    tick("sample", trip)
    q = charge_point(f, 10000, q["active"], q["commands"])
    tick("restore", 10000)
    return result
