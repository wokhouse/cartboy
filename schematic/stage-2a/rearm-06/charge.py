"""A held charge request is not an edge. Sample both physical vetoes.

Operating points before and after ideal bias handoff, not pulse or ramp limits.
The handoff uses an explicit grant edge with the veto already settled. No code
may infer valid preflight from feed readback (which occurs only afterward).
"""

import math
import sys

from analog import Rig
from check import HERE
from tables import serialize


def ntc(temp):
    return 10000 * math.exp(3435 * (1 / (temp + 273.15) - 1 / 298.15))


class Charge:
    def __init__(self, f, voc, name, fault, *, adapter_ua=38):
        self.adapter_ua = adapter_ua
        self.f = f
        f.reset()
        self.voc, self.name, self.fault = voc, name, fault
        self.feed = self.clock = False
        self.log = []

    def event(
        self,
        label,
        *,
        prime=False,
        request=True,
        grant=False,
        chg=False,
        ohms=10000,
        connected=True,
    ):
        f = self.f
        t = f.b.Stimulus(
            voc=self.voc, usb=5 if connected else 0, rp1=22000 if connected else 1e12
        )
        q = f.b.c.Outputs("charge", "low", charge=chg)

        def solve(bias):
            f.solve(
                t,
                q,
                0,
                prime=bias,
                request=request,
                grant=grant,
                feed=self.feed,
                ntc=ohms,
                adapter_ua=self.adapter_ua,
                fault=self.fault,
            )
            assert f.v("v33") > 3
            assert f.v("eligible") < 0.35 or f.v("eligible") > 2.5
            return f.v("eligible") > 2.5

        # The U15.3 edge exists only at the start of this event. Settle the
        # command again without another edge after the supply changes.
        valid = solve(prime)
        edge = grant and not self.clock
        self.clock = grant
        self.feed = valid and (self.feed or edge)
        # Do not make the caller turn prime off on feed assertion. Follow
        # the actual U17.13 sink as soon as the divided input is high.
        after = prime
        admitted = solve(after)
        first_ts = f.v("ts")
        first_cell = -f.v("vcell#branch")
        if not admitted:
            self.feed = False
            solve(after)
        assert (f.v("feed") > 1) == self.feed
        assert not self.feed or f.v("eligible") > 2.5
        assert abs(f.v("tip") - f.v("rsock")) < 0.001
        self.log.append(
            dict(
                voc=self.voc,
                trial=self.name,
                event=label,
                fault=self.fault or "none",
                pre_ok=int(valid),
                clock_edge=int(edge),
                prime_after=int(after),
                first_ts=round(first_ts, 7),
                first_cell_A=round(first_cell, 7),
                cell_A=round(-f.v("vcell#branch"), 7),
                bus_A=round(-f.v("vusb#branch"), 7),
                **f.read(
                    "usb sys aux v33 hot ts cold prime bias feed_s third request grant eligible feed vinchg ce_n want en time_ok window"
                ),
            )
        )

    def admit(self):
        self.event("attached", request=False)
        self.event("preflight", prime=True)
        self.event("admitted", prime=True, grant=True)
        self.event("active", grant=True, chg=True)


def trials(f):
    out = []
    for voc in (2.75, 3.6):
        for fault in ("", "ce", "weld"):
            c = Charge(f, voc, fault or "healthy", fault)
            if fault == "weld":
                # VIN already applied. TS has adapter bias; do not also prime.
                c.event("attached", request=False)
                c.event("admitted", grant=True)
                c.event("active", grant=True, chg=True)
            else:
                c.admit()
            c.event("stop", request=False, grant=True)
            out.extend(c.log)
        # A real thermal stop demand is not a second injected fault. Keep
        # the original enable command throughout; withdraw it separately.
        c = Charge(f, voc, "weld-hot", "weld")
        c.event("attached", request=False)
        c.event("admitted", grant=True)
        c.event("active", grant=True, chg=True)
        c.event("hot", grant=True, chg=True, ohms=ntc(45))
        c.event("withdraw", grant=True, ohms=ntc(45))
        out.extend(c.log)
        c = Charge(f, voc, "clamp-open", "bias-open")
        c.event("prime", prime=True)
        c.event("denied", prime=True, grant=True)
        out.extend(c.log)
        c = Charge(f, voc, "hold-prime", "")
        c.event("preflight", prime=True)
        c.event("admitted", prime=True, grant=True)
        c.event("active", prime=True, grant=True, chg=True)
        c.event("hot", prime=True, grant=True, chg=True, ohms=ntc(45))
        out.extend(c.log)
        for name, sensor in [
            ("cold", ntc(10)),
            ("hot", ntc(45)),
            ("ntc-short", 0.1),
            ("ntc-open", 1e10),
        ]:
            c = Charge(f, voc, name, "ce")
            c.event("preflight", prime=True, ohms=sensor)
            c.event("refused", prime=True, grant=True, ohms=sensor)
            out.extend(c.log)
        for name, temp in [("cold-trip", 10), ("warm-trip", 45)]:
            c = Charge(f, voc, name, "ce")
            c.admit()
            c.event("tripped", grant=True, chg=True, ohms=ntc(temp))
            # Deliberately re-present good temperature and stale request.
            c.event("held", prime=True, grant=True, chg=True)
            c.event("prepare", prime=True)
            c.event("reclock", prime=True, grant=True)
            out.extend(c.log)
    c = Charge(f, 3.6, "status", "ce")
    c.admit()
    c.event("lost", grant=True, connected=False)
    c.event("restored", prime=True, grant=True)
    return out + c.log


if __name__ == "__main__":
    points = trials(Rig())
    contents = serialize(points)
    if sys.argv[1:] == ["--stdout"]:
        print(contents, end="")
    elif sys.argv[1:] or contents != (HERE / "charge.csv").read_text():
        raise SystemExit("stale charge study")
    else:
        print("charge replay:", len(points), "states")
