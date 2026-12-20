"""Settle the F13 logic at distinct edges. No propagation or exposure claim."""

from dataclasses import dataclass


@dataclass
class Store:
    armed: bool = False
    window: bool = False
    accept_high: bool = False
    event: bool = False
    want: bool = False

    def tick(
        self, *, gate=False, pre=False, kill=False, want=False, stop="", freeze=False
    ):
        event = gate != pre
        # Prior pin levels matter. The diagram requires two separate edges.
        if event and not self.event and want and not self.want:
            raise ValueError("unresolved setup/hold")
        if not freeze:
            veto = stop in ("cc1", "cc2", "usb", "timer", "overcurrent", "collapse")
            lost = not (want or not self.window)
            if kill or veto or lost:
                self.armed = False
            elif event and not self.event:
                self.armed = True
            if not (self.accept_high or (self.armed and event)):
                self.window = False
            elif want and not self.want:
                self.window = True
        self.event = event
        self.want = want
        # /Q and the current threshold produce a second analog clamp. See limits.py.
        buck = want and self.window and stop != "reference"
        return f"{int(self.window)}{int(buck)}"


def challenge(n):
    assert n["U9"] == ["gate", "pre", "0", "event", "v33"]
    assert n["U3"][1] == "pre" and n["U3"][19] == "gate"
    assert n["U8"][2] == "event" and n["U11"][7:9] == ["event", "event"]
    assert n["U7"][2] == "window" and n["U15"][13] == n["U1"][0] == "buck_en"
    assert n["U11"][12] == n["U8"][12] == "accept"
    assert n["U8"][7] == n["R23"][0] == "spent_n"
    assert n["R23"][1] == n["U15"][7] == "off_sum"
    checks = {"no_event": [Store(accept_high=f).tick(want=True) for f in (False, True)]}
    for mode in ("draw", "preheat"):
        response = checks[mode] = {}
        trigger = {"gate": mode == "draw", "pre": mode == "preheat"}
        # A fault on the final clear receiver can mask expiry even when armed clears.
        for fault in (False, True):
            latch = Store(accept_high=fault)
            latch.tick(**trigger)
            response["accept_high" if fault else "healthy_expiry"] = [
                latch.tick(**trigger, want=True),
                latch.tick(**trigger, want=True, stop="timer"),
                latch.tick(**trigger, want=True),
                latch.tick(**trigger, want=False),
                latch.tick(**trigger, want=True),
            ]
            assert not latch.armed
        for stop in (
            "release",
            "overcurrent",
            "cc1",
            "cc2",
            "usb",
            "timer",
            "collapse",
            "kill",
        ):
            s = Store()
            a = [s.tick(), s.tick(**trigger), s.tick(**trigger, want=True)]
            assert a == ["00", "00", "11"]
            response["start"] = a
            hit = {} if stop == "release" else trigger
            transit = [
                a[-1],
                s.tick(**hit, want=True, kill=stop == "kill", stop=stop),
                s.tick(**trigger, want=True),
            ]
            s.tick(kill=True)
            s.tick()
            s.tick(**trigger)
            response[stop] = transit + [s.tick(**trigger, want=True)]
    s = Store()
    s.tick(gate=True)
    s.tick(gate=True, want=True)
    s.tick(gate=True, want=True, stop="timer")
    s.tick(gate=True)
    checks["timer_reclock"] = s.tick(gate=True, want=True)
    s = Store()
    s.tick(pre=True)
    s.tick(pre=True, want=True)
    checks["pressure_interrupt"] = s.tick(pre=True, want=True, gate=True)
    s = Store()
    s.tick(gate=True)
    s.tick(gate=True, want=True)
    checks["frozen_latch"] = s.tick(want=True, stop="timer", freeze=True)
    checks["reference_open"] = s.tick(gate=True, want=True, stop="reference")
    # A missed event + another software edge is not a fresh physical request.
    s = Store()
    s.tick(gate=True)
    s.tick(gate=True, want=True)
    checks["no_disarm_control"] = [
        s.tick(want=True),
        s.tick(gate=True, want=True),
        s.tick(gate=True),
        s.tick(gate=True, want=True),
    ]
    s = Store()
    s.tick(gate=True)
    s.tick(gate=True, want=True)
    checks["disarm_before_drop"] = [
        s.tick(want=True),
        s.tick(gate=True, want=True),
        s.tick(gate=True, kill=True),
        s.tick(gate=True, want=True),
    ]
    return checks
