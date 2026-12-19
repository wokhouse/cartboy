"""Pin-driven logic for rearm-03. DC states, not simultaneous-edge guarantees.

An event settles the fast gates, then R31/C28. A separate analog solve owns
R24/R25/C23. U12.1 may release after the very permission it revoked falls.
"""

from collections import Counter, deque
from copy import copy

from check import control, validate


class Board:
    def __init__(self, pins):
        validate(pins)
        self.p = pins
        self.q = self.clock = (False, False)
        self.trigger = self.window = self.seen = self.memory = False
        self.logic = {pins[y]: False for y, _, _ in control.NOR}
        self.triggers = 0
        self.step(0, 0, "usb")

    def step(
        self,
        gate,
        en,
        port="",
        expire=False,
        *,
        force_low=None,
        open_clamp=False,
        open_backup=False,
        open_loss=False,
        low_proof=False,
        hold_memory=False,
    ):
        """One resolved event; low_proof is a comparator observation, not intent."""
        p = self.p
        if force_low not in (
            None,
            "U11.10",
            "U11.13",
            "U8.8",
            "U8.13",
            "U10.13",
            "U15.9",
        ):
            raise ValueError(force_low)
        veto = {"cc1": "U10.2", "cc2": "U10.1", "usb": "U10.14"}
        if port and port not in veto:
            raise ValueError(port)
        if expire:
            self.window = False
        v = {"/0": False, "/v33": True, p["U4.2"]: bool(gate), p["U3.17"]: bool(en)}

        def at(pin):
            return v[p[pin]]

        for _ in range(48):
            for q, a, b in zip(self.q, ("U8.5", "U8.9"), ("U8.6", "U8.8"), strict=True):
                v[p[a]], v[p[b]] = q, not q
            v.update(self.logic)
            v[p["U15.9"]] = self.seen
            v[p["U15.13"]] = self.memory
            if force_low:
                v[p[force_low]] = False
            sinks = set()
            if port:
                sinks.add(p[veto[port]])
            if low_proof:
                sinks.add(p["U12.1"])
            if force_low:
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
            logic = {p[y]: not (at(a) or at(b)) for y, a, b in control.NOR}
            if force_low in ("U11.10", "U11.13"):
                logic[p[force_low]] = False
            clock = (at("U8.3"), at("U8.11"))
            q = tuple(
                at(clr) and (at(d) if clock[i] and not self.clock[i] else self.q[i])
                for i, (clr, d) in enumerate([("U8.1", "U8.2"), ("U8.13", "U8.12")])
            )
            # All three possible triggers (SCES586E table 7-1). A high or
            # B low masks a new edge but does NOT end an ongoing pulse.
            eligible = at("U9.3") and not at("U9.1") and at("U9.2")
            before = self.window
            if not at("U9.3"):
                self.window = False
            elif eligible and not self.trigger:
                self.window = True
                self.triggers += 1
            self.trigger = eligible
            v[p["U9.5"]] = self.window
            seen = at("U15.13") and (
                at("U15.12") if at("U15.11") and not before else self.seen
            )
            steady = (self.logic, self.q, self.clock, self.seen) == (
                logic,
                q,
                clock,
                seen,
            )
            self.logic, self.q, self.clock, self.seen = logic, q, clock, seen
            if steady:
                if not hold_memory and self.memory != at("R31.1"):
                    self.memory = at("R31.1")
                    continue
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
            levels,
            phase,
            used,
            b.q,
            b.clock,
            b.trigger,
            b.seen,
            b.memory,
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
            if port or i == 5:
                after = "denied"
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
            if (
                pair != f"{int(e)}{int(after == 'live')}"
                or new.triggers - b.triggers != int(start)
            ):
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
        {"open_backup": True},
        {"force_low": "U11.10"},
        {"open_loss": True},
        {"open_clamp": True, "open_backup": True},
    ):
        print(options, explore(pins, **options))
