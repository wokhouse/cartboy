"""Separate simulated caller for the 05b charger; never used by the host.

No devices, flash, buttons or actual supply ramp. Assume a qualified source,
settled priming and the ideal handoff in charge.py. A Store lives across caller
reconstruction, not process exit. External service/stop confirmations are
hypotheses that the current schematic cannot establish. A forced grant can
still bypass this policy; charge.csv is that negative control.
"""

from dataclasses import dataclass

from analog import Rig
from charge import Charge, ntc
from check import HERE
from tables import serialize


@dataclass
class Store:
    marker: str


class Session:
    def __init__(self, store, circuit, *, initial="boot"):
        self.record = store
        self.circuit = circuit
        self.rows = []
        self.boot(initial)

    def observe(self, event):
        c = self.circuit
        p = c.log[-1]
        self.rows.append(
            {
                "voc": c.voc,
                "trial": c.name,
                "event": event,
                "fault": p["fault"],
                "mode": self.mode,
                "marker": self.record.marker,
                "edge": p["clock_edge"],
                "request_V": p["request"],
                "grant_V": p["grant"],
                "feed_V": p["feed"],
                "ce_n_V": p["ce_n"],
                "cell_A": p["cell_A"],
            }
        )

    def off(self, label):
        self.circuit.event(label, request=False)
        p = self.circuit.log[-1]
        if p["feed"] >= 0.1:
            raise ValueError("unexpected feed at rest")

    def boot(self, label):
        self.released = False
        self.mode = "locked" if self.record.marker == "clean" else "service"
        self.off(label)
        self.observe(label)

    def admit(self, label, *, ohms=10000, torn=False):
        # One explicit, qualified attempt. First drive the clock low.
        if self.mode != "locked" or self.record.marker != "clean":
            self.mode = "service"
            self.released = False
            self.off(label)
        else:
            self.circuit.event(label + "-prime", prime=True, ohms=ohms)
            self.record.marker = "unknown" if torn else "dirty"
            if self.record.marker != "dirty":
                self.mode = "service"
                self.off(label)
            else:
                self.circuit.event(label, prime=True, grant=True, ohms=ohms)
                self.mode = (
                    "admitted" if self.circuit.log[-1]["feed"] > 2.7 else "service"
                )
        self.observe(label)

    def run(self, label, *, ohms=10000):
        if self.mode not in ("admitted", "run") or self.record.marker != "dirty":
            raise ValueError("run without permission")
        self.circuit.event(label, grant=True, chg=True, ohms=ohms)
        self.mode = "run" if self.circuit.log[-1]["feed"] > 2.7 else "service"
        self.observe(label)

    def close(self, label, *, confirmed):
        if self.mode != "run" or self.record.marker != "dirty":
            raise ValueError("not running")
        self.off(label)
        if confirmed is True:
            self.record.marker = "clean"
            self.mode = "locked"
        else:
            self.mode = "service"
        self.observe(label)

    def service(self, label, *, pressed, qualified):
        if self.mode != "service":
            raise ValueError("not a service session")
        self.off(label)
        if self.released and pressed is True and qualified is True:
            self.record.marker = "clean"
            self.mode = "locked"
        self.released = pressed is False and qualified is True
        self.observe(label)


def runs(rig):
    points = []
    for v in (2.75, 3.6):
        for name in (
            "normal",
            "cold",
            "hot",
            "caller-reset",
            "open",
            "unreadable",
            "torn",
        ):
            c = Charge(rig, v, name, "" if name == "normal" else "ce")
            s = Session(Store("unknown" if name == "unreadable" else "clean"), c)
            s.admit(
                "admit", ohms=1e10 if name == "open" else 10000, torn=name == "torn"
            )
            if name == "normal":
                s.run("run")
                s.close("stop", confirmed=True)
                s.boot("reboot")
            else:
                if name in ("cold", "hot"):
                    s.run("run")
                    s.run("trip", ohms=ntc(10 if name == "cold" else 45))
                if name == "caller-reset":
                    # No final write, no stop event. Only caller state is lost.
                    points.extend(s.rows)
                    s = Session(s.record, c, initial="interrupted")
                s.admit("retry")
                s.boot("reboot")
                s.service("held", pressed=True, qualified=True)
                s.service("released", pressed=False, qualified=True)
                s.service("unqualified", pressed=True, qualified=False)
                # Simulated repair, followed by a local release and new edge.
                c.fault = ""
                s.service("rest", pressed=False, qualified=True)
                s.service("service", pressed=True, qualified=True)
                s.boot("locked")
            s.admit("new-attempt")
            s.run("new-run")
            s.close("end", confirmed=True)
            points.extend(s.rows)
    return points


if __name__ == "__main__":
    trial = runs(Rig())
    if serialize(trial) != (HERE / "guard.csv").read_text():
        raise ValueError("stale retry study")
    print(len(trial), "offline policy observations, no live charge authorization")
