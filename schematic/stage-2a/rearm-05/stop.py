"""Pin-driven settled transitions for rearm-05b. Not a gate-delay simulation.

At each input event, clocks sample the pre-update state together. An active
asynchronous clear wins over capture. AND gates resolve in topological order;
the NOR feedback pair iterates in parallel. Refuse nonconvergent traces.
The caller drives lead proof and timer expiry. No power-up assumption beyond
one successful external clear. A forced pin does not change internal Q.
"""

from collections import Counter, deque
from copy import copy

from check import control, validate

# SCLS778D, table 4-1. In dependency order; each row is Y, A, B.
AND = tuple(
    tuple("U16." + str(n) for n in ids)
    for ids in ((3, 1, 2), (6, 4, 5), (8, 9, 10), (11, 12, 13))
)
packages = {
    "U8": ("U8.5", "U8.6", "U8.8", "U8.9"),
    "U9": ("U9.5",),
    "U15": ("U15.8", "U15.9"),  # load-side outputs only
    "U11": tuple(y for y, _, _ in control.NOR),
    "U16": tuple(y for y, _, _ in AND),
}
SOURCES = {pin for pins in packages.values() for pin in pins}


class Board:
    def __init__(self, pins):
        validate(pins)
        self.p = pins
        self.q = (True, False)  # U8.5 is denial; its inverted output arms.
        self.clock = (False, False)
        self.trigger = self.window = self.token = self.last_want = False
        self.logic = {pins[y]: False for y, _, _ in control.NOR}
        self.triggers = 0
        self.step(0, 0, "usb")

    def step(
        self,
        gate,
        want,
        port="",
        expire=False,
        *,
        force_low=None,
        drive=None,
        open_clamp=False,
        open_backup=False,
        open_loss=False,
        local_clear=False,
        low_proof=False,
    ):
        """Drive faults replace the pin, not storage. Drains can only sink."""
        p = self.p
        forced = {} if drive is None else dict(drive)
        sink_pin = force_low in ("U8.13", "U10.13")
        if force_low is not None and not sink_pin:  # treat as output fault
            if force_low in forced:
                raise ValueError(force_low)
            forced[force_low] = 0
        if not forced.keys() <= SOURCES or any(
            v not in (0, 1) for v in forced.values()
        ):
            raise ValueError(forced)
        veto = {"cc1": "U10.2", "cc2": "U10.1", "usb": "U10.14"}
        if port and port not in veto:
            raise ValueError(port)
        if expire:
            self.window = False
        v = {"/0": False, "/v33": True, p["U4.2"]: bool(gate), p["U3.17"]: bool(want)}

        def at(pin):
            return v[p[pin]]

        def output(pin, bit):
            v[p[pin]] = bool(forced.get(pin, bit))

        for _ in range(48):
            for q, a, b in zip(self.q, ("U8.5", "U8.9"), ("U8.6", "U8.8"), strict=True):
                output(a, q)
                output(b, not q)
            v.update(self.logic)
            for y in packages["U11"]:
                output(y, at(y))
            output("U15.9", self.token)
            output("U15.8", not self.token)
            sinks = set()
            if port:
                sinks.add(p[veto[port]])
            if low_proof:
                sinks.add(p["U12.1"])
            if sink_pin:
                sinks.add(p[force_low])
            v[p["R22.2"]] = (at("R22.1") + at("R23.1")) / 2
            v[p["RN5.7"]] = 1 / 3
            if not open_loss and at("U10.11") < at("U10.10"):
                sinks.add(p["U10.13"])
            if not open_clamp and at("Q2.1"):
                sinks.add(p["Q2.3"])
            if not open_backup and at("U12.5") < at("U12.4"):
                sinks.add(p["U12.2"])
            v[p["RN5.5"]] = at("RN5.4") and p["RN5.5"] not in sinks
            v[p["R18.2"]] = at("R18.1") and p["R18.2"] not in sinks
            for y, a, b in AND:
                output(y, at(a) and at(b))
            clock = (at("U8.3"), at("U8.11"))
            # U8.1 and U8.10 are tied to VCC. PRE1 (not CLR1)
            # sets 1Q high, so 1Q_N cannot sustain a grant under veto.
            if not (
                at("U8.1") and at("U8.10") and at("U15.10")
            ):  # fixed inactive straps
                raise ValueError("unexpected latch straps")
            q = (
                not at("U8.4")
                or (at("U8.2") if clock[0] and not self.clock[0] else self.q[0]),
                at("U8.13")
                and (at("U8.12") if clock[1] and not self.clock[1] else self.q[1]),
            )
            # All three possible triggers (SCES586E table 7-1). A high or
            # B low masks a new edge but does NOT end an ongoing pulse.
            # local_clear overrides only the U9 receiver, not U15.13.
            timer_clear_n = at("U9.3") and not local_clear
            eligible = timer_clear_n and not at("U9.1") and at("U9.2")
            if not timer_clear_n:
                self.window = False
            elif eligible and not self.trigger:
                self.window = True
                self.triggers += 1
            self.trigger = eligible
            output("U9.5", self.window)
            logic = {p[y]: not (at(a) or at(b)) for y, a, b in control.NOR}
            want_clock = at("U15.11")
            token = at("U15.13") and (
                at("U15.12") if want_clock and not self.last_want else self.token
            )
            changed = (self.logic, self.q, self.clock, self.token, self.last_want) != (
                logic,
                q,
                clock,
                token,
                want_clock,
            )
            self.logic, self.q, self.clock = logic, q, clock
            self.token, self.last_want = token, want_clock
            if not changed:
                self.v = v
                return f"{int(at('U1.1'))}{int(at('U7.3'))}"
        raise RuntimeError("non-settling control loop")


def explore(pins, **faults):
    """Cover stable inputs, not analog response. Stop at each first mismatch."""
    state = Board(pins)
    state.step(0, 0, **faults)
    queue = deque([(state, (False,) * 5, "idle", False)])
    visited = set()
    totals = Counter(miss=0)
    while queue:
        b, levels, phase, used = queue.popleft()
        key = (
            b.last_want,
            levels,
            phase,
            used,
            b.q,
            b.clock,
            b.trigger,
            b.token,
            b.window,
            tuple(b.logic.items()),
        )
        if key in visited:
            continue
        visited.add(key)
        for i in range(6 if phase == "live" else 5):
            changed = tuple(bit ^ (j == i) for j, bit in enumerate(levels))
            g, e, *ports = changed
            # The three drains are tied at the same pin. Charging is not modeled here.
            port = next(
                (k for k, v in zip(("cc1", "cc2", "usb"), ports, strict=True) if v), ""
            )
            if port:
                after = "denied"
            elif i == 5:
                after = "expired"  # before the separate, delayed proof loss

            elif not (g or e):
                after = "idle"
            elif phase == "idle" and g and not e:
                after = "ready"
            elif phase in ("ready", "live") and g and e:
                after = "live"
            else:
                after = "denied"
            new = copy(b)
            pair = new.step(g, e, port, expire=i == 5, **faults)
            start = phase == "ready" and after == "live"
            totals["events"] += 1
            totals["overlap"] += sum(ports) > 1
            totals["expiry"] += i == 5
            totals["retry"] += phase == "denied" and g and e and i == 1 and not port
            totals["fresh"] += start and used
            if pair != {"live": "11", "expired": "10"}.get(
                after, "00"
            ) or new.triggers - b.triggers != int(start):
                totals["miss"] += 1
                continue
            queue.append(
                (new, changed, after, used or (phase == "live" and after != "live"))
            )
    return {"states": len(visited), **totals}


if __name__ == "__main__":
    from check import HERE, export

    pins = export(HERE)
    for options in (
        {},
        {"open_clamp": True},
        {"force_low": "U11.4"},
    ):
        result = explore(pins, **options)
        print(options, result)
        if result["miss"]:
            raise RuntimeError("command mismatch")
