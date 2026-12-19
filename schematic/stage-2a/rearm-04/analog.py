"""Disconnected rearm-04 DC operating points. Inputs are simulated; delay is separate.

The event model supplies stored bits, not the lead voltage or TS verdict. Rebuild
all package calls in pin order. Reuse minimum-04's averaged buck, charger and test load.
"""

import math
import subprocess
import sys
from importlib import import_module
from pathlib import Path

from check import BASE, HERE, export, numbered, rows, validate
from stop import Board


def reference():
    for root in (BASE, BASE.with_name("minimum-01")):
        subprocess.run(
            ["sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS"],
            cwd=root,
            check=True,
        )
    sys.path.insert(0, str(BASE))
    try:
        b = import_module("board")
    finally:
        sys.path.pop(0)
    for m in (b, b.c, b.inv, b.s, b.cutoff):
        if Path(m.__file__).resolve().parent != BASE:
            raise ImportError(m.__file__)
    return b


def sub(deck, before, after):
    if deck.count(before) != 1:
        raise ValueError(before)
    return deck.replace(before, after)


MODELS = {
    "U11": "stop02",
    "Q2": "sink",
    "RN5": "pulls",
    "RN6": "pulls",
    "U12": "veto",
    "U13": "choose",
    "U14": "supplygate",
    "U15": "history",
    "U16": "veto08",
}
NOR = """
.subckt stop02 y1 a1 b1 y2 a2 b2 g a3 b3 y3 a4 b4 y4 rail
B1 y1 g v={max(v(a1,g),v(b1,g))<1.65 ? v(rail,g) : 0}
B2 y2 g v={max(v(a2,g),latched*v(rail,g))<1.65 ? v(rail,g) : 0}
B3 y3 g v={max(v(a3,g),v(b3,g))<1.65 ? v(rail,g) : 0}
B4 y4 g v={max(v(a4,g),v(b4,g))<1.65 ? v(rail,g) : 0}
Bload rail g i={v(rail,g)>1 ? 2u : 0}
.ends stop02

.subckt veto08 a1 b1 y1 a2 b2 y2 g y3 a3 b3 y4 a4 b4 rail
B1 y1 g v={min(v(a1,g),v(b1,g))>1.65 ? v(rail,g) : 0}
B2 y2 g v={min(v(a2,g),v(b2,g))>1.65 ? v(rail,g) : 0}
B3 y3 g v={min(v(a3,g),v(b3,g))>1.65 ? v(rail,g) : 0}
B4 y4 g v={min(v(a4,g),v(b4,g))>1.65 ? v(rail,g) : 0}
Bload rail g i={v(rail,g)>1 ? 2u : 0}
.ends veto08
"""


SUPPLY = """
.subckt choose g y1 a pr mode b y2 st
* Only 0/5 V bus, clamped valid SYS or off. Both mode pins grounded.
.model path sw(ron=.04 roff=1e12 vt=0 vh=0)
.model low sw(ron=40 roff=1e12 vt=0 vh=0)
Susb a y1 a b path
Ssys b y2 b a path
Sst st g b a low
Rfloor y1 g 1e10
.ends choose
.subckt supplygate y a g on
.model pole sw(ron=.06 roff=1e12 vt=1 vh=0)
.model qod sw(ron=150 roff=1e12 vt=-.35 vh=0)
Sfeed a y on g pole
Sclear y g g on qod
.ends supplygate
.subckt history clr1 d1 clk1 pre1 q1 qb1 g qb2 q2 pre2 clk2 d2 clr2 rail
Bf q1 g v={feedbit*v(rail,g)}
Bnf qb1 g v={v(rail,q1)}
Bh q2 g v={seenbit*v(rail,g)}
Bnh qb2 g v={v(rail,q2)}
.ends history
Breq request 0 v={reqbit*v(v33)}
Bclk grant 0 v={clockbit*v(v33)}
Rsense v33 prime {source_ohms}
* Positive contributions omitted by the original behavioral source drivers.
Badded v33 0 i={max(0,v(gate,accept))/10k+v(en)/10k+(max(0,v(want,loss))+max(0,v(spent_n,loss))+max(0,v(spent_n,proof))+v(grant)+v(feed))/100k+max(0,v(request,eligible))/10k}
"""


def network(b, p):
    validate(p)
    lines = []
    for part in rows(HERE / "parts.csv"):
        ref = part["ref"]
        nodes = numbered(ref, part["pins_by_number"])
        for pin, net in nodes.items():
            assert p[pin] == "/" + net or p[pin].startswith("unconnected-"), pin
        if ref == "L1":
            nodes["L1.2"] = "end_l"
        model = MODELS.get(ref, b.MODELS.get(ref))
        lines.append(
            " ".join(
                [
                    ("X" if model else "") + ref,
                    *nodes.values(),
                    model or b.VALUES[part["code"]],
                ]
            )
        )
    assert len(lines) == 89
    return "\n".join(lines) + b.NET[b.NET.index("\nRdcr ") :]


class Rig:
    def __init__(self):
        self.b = reference()
        self.sp = self.b.sp.Spice()
        self.p = export(HERE)
        self.net = network(self.b, self.p)
        self.reset()

    def reset(self):
        self.h = Board(self.p)
        self.low_proof = False

    def v(self, name):
        return self.sp.vector(name)[0]

    def solve(
        self,
        t,
        q,
        gate,
        *,
        fault="",
        feed=False,
        request=False,
        grant=False,
        prime=False,
        ntc=10000,
        proof_hold=None,
        memory_hold=None,
    ):
        b, h = self.b, self.h
        deck = b.deck(t, q, gate, (*h.q, h.window))
        deck = sub(deck, b.NET, self.net)
        # The event solver sets both Q states; check the asynchronous pins
        # after settling. Pulse masking has already been evaluated by Board.
        for a, z in [
            ("v(clr1,g)>1.65 ? armedbit*v(rail,g) : 0", "armedbit*v(rail,g)"),
            ("v(clr2,g)>1.65 ? spentbit*v(rail,g) : 0", "spentbit*v(rail,g)"),
            ("12u+v(q1,clr2)/10k", "12u"),
            # U3.17 drives one pull; the other section now loads U11.13.
            ("2*v(en,g)+v(chg,g)", "v(en,g)+v(chg,g)"),
            (
                "v(clr,g)>1.65 && v(na,g)<.5 && v(b,g)>2 ? timebit*v(rail,g) : 0",
                "timebit*v(rail,g)",
            ),
            ("Rntc ts g 10k", f"Rntc ts g {ntc}"),
            ("v(tip)/ohms+", "v(tip)/ohms+v(lead,proof)/100k+"),
        ]:
            deck = sub(deck, a, z)
        params = f""".param latched={int(h.logic["/blocked"])} seenbit={int(h.seen)}
.param feedbit={int(feed)} reqbit={int(request)} clockbit={int(grant)} source_ohms={1 if prime else 1e12}
"""
        deck = sub(deck, "\n.op\n", "\n" + params + NOR + SUPPLY + "\n.op\n")
        extra = ""
        if fault == "clamp":
            deck = sub(deck, "XQ2 deny 0 accept sink", "Ropen accept 0 1e12")
        elif fault == "spent-low":
            # Only U8.8 fails. The internal latch still responds to U8.13.
            deck = sub(deck, "Bqb2 qb2 g v={v(rail,q2)}", "Bqb2 qb2 g v=0")
        elif fault == "u8-active":
            # Both Q drivers frozen high. Both complementary pins are low,
            # even when the internal bits have been cleared.
            for name, bit in (("q1", "armedbit"), ("q2", "spentbit")):
                deck = sub(
                    deck,
                    f"B{name} {name} g v={{{bit}*v(rail,g)}}",
                    f"B{name} {name} g v={{v(rail,g)}}",
                )
            if proof_hold is not None:
                extra = f"Vsample proof 0 {proof_hold}\nVmemory memory 0 {memory_hold}"
        elif fault == "idle-high":
            deck = sub(
                deck,
                "B1 y1 g v={max(v(a1,g),v(b1,g))<1.65 ? v(rail,g) : 0}",
                "B1 y1 g v={v(rail,g)}",
            )
        elif fault == "en-high":
            deck = sub(
                deck,
                "B4 y4 g v={max(v(a4,g),v(b4,g))<1.65 ? v(rail,g) : 0}",
                "B4 y4 g v={v(rail,g)}",
            )
        elif fault == "clear-high":
            deck = sub(
                deck,
                "B4 y4 g v={min(v(a4,g),v(b4,g))>1.65 ? v(rail,g) : 0}",
                "B4 y4 g v={v(rail,g)}",
            )
        elif fault == "window-high":
            deck = sub(
                deck, "Bpermit q g v={timebit*v(rail,g)}", "Bpermit q g v={v(rail,g)}"
            )
        elif fault == "backup":
            deck = sub(deck, "XU12 clear accept", "XU12 clear isolated")
            extra = "Ropen isolated 0 1e12"
        elif fault in ("vin", "blink"):
            deck = sub(deck, "sw pack buck", "sw burg buck")
            deck = sub(deck, "C1 pack 0", "C1 burg 0")
            deck = sub(deck, "Binput pack 0 i={v(en)", "Binput pack 0 i={0")
            extra = "Vloss burg 0 0"
            if fault == "blink":
                if proof_hold is None:
                    raise ValueError("missing initial proof")
                extra += f"\nVsample proof 0 {proof_hold}"
        elif fault == "receiver":
            deck = sub(deck, "XU1 en ", "XU1 recv ")
            deck = sub(deck, "Binput pack 0 i={v(en)", "Binput pack 0 i={v(recv)")
            extra = "Vloss recv 0 0"
        elif fault == "switch-open":
            deck = sub(deck, "Spass i1 o1 on g outputsw", "Rfail i1 o1 1e12")
        elif fault == "wire":
            deck = sub(deck, "Rloop lead tip .020", "Rloop lead tip 1e12")
        elif fault == "bridge":
            extra = "Rbypass out lead .020"
        elif fault == "ce":
            extra = "Rshort ce_n 0 .1"
        elif fault == "weld":
            deck = sub(deck, "Sfeed a y on g pole", "Rweld a y .06")
            deck = sub(deck, "Sclear y g g on qod", "Ropen y g 1e12")
        elif fault:
            raise ValueError(fault)
        self.sp.run(sub(deck, "\n.op\n", "\n" + extra + "\n.op\n"))

    def read(self, nodes):
        return {n: round(self.v(n), 7) for n in nodes.split()}

    def event(
        self,
        gate,
        want,
        *,
        port="",
        fault="",
        expire=False,
        bits="11",
        stimulus=None,
        gap_ms=None,
    ):
        ports = {
            "": {},
            "cc1": {"rp1": 56000},
            "cc2": {"rp2": 56000},
            "bus": {"usb": 5},
        }
        t = stimulus or self.b.Stimulus(**ports[port])
        q = self.b.c.Outputs("freeze", "low", bits, want)
        v = self.v

        hold = memory = None
        if gap_ms is not None:
            # Only the two explicit pressure-release samples are modeled. Both
            # are assumed to clear history. No unearned timing interpolation.
            if (
                fault != "u8-active"
                or gap_ms not in (3, 7)
                or gate
                or not want
                or port
                or stimulus is not None
                or expire
                or not self.h.window
                or not self.h.seen
                or not self.h.memory
                or not all(self.h.q)
            ):
                raise ValueError("requires a recorded draw and one pressure drop")
            hold = v("proof") * math.exp(-gap_ms / 5)
            memory = v("memory") * math.exp(-gap_ms)
        if fault == "blink":
            # Sample after 1 ms assuming an ideal collapse to zero at lead.
            # The switched output itself is constrained by the DC solve.
            if not (want and gate and self.h.window and self.h.q[1]):
                raise ValueError("live draw required")
            hold = v("proof") * math.exp(-0.001 / (50000 * 100e-9))

        def solve():
            self.solve(t, q, gate, fault=fault, proof_hold=hold, memory_hold=memory)

        solve()
        assert v("v33") > 3
        actual = next(
            (
                name
                for name, node in [("cc1", "cc1"), ("cc2", "cc2"), ("usb", "bus_hw")]
                if v(node) > v("trip")
            ),
            "",
        )

        def step(trip, *, elapsed=False):
            self.h.step(
                gate,
                want,
                actual,
                expire=elapsed,
                drive={
                    "spent-low": {"U8.8": 0},
                    "u8-active": {"U8.5": 1, "U8.6": 0, "U8.8": 0, "U8.9": 1},
                    "idle-high": {"U11.1": 1},
                    "en-high": {"U11.13": 1},
                    "clear-high": {"U16.11": 1},
                    "window-high": {"U9.5": 1},
                }.get(fault),
                open_clamp=fault == "clamp",
                open_backup=fault == "backup",
                low_proof=trip,
            )
            solve()

        step(self.low_proof, elapsed=expire)
        # R24,R25 meet at proof. Sample the loss BEFORE the feedback clears
        # spent, then recompute to prove the stop survives loss of the sink.
        observed = v("proof")
        trip = observed < v("cold")
        # Preserve a previous sink until proof actually recovers. No extra
        # request edge on a self-clearing trip or repeated DC solve.
        for _ in range(4):
            active = v("proof") < v("cold")
            if active == self.low_proof:
                break
            self.low_proof = active
            step(active)
        else:
            raise RuntimeError("no stable proof decision")
        for pin in (
            "U3.17",
            "U8.9",
            "U9.2",
            "U9.3",
            "U16.3",
            "U16.6",
            "U16.8",
            "U16.11",
            "U8.1",
            "U8.6",
            "U15.13",
            "U8.5",
            "U8.8",
            "U8.13",
            "U9.5",
            "U15.9",
            "U11.1",
            "U11.4",
            "U11.10",
            "U11.13",
        ):
            net = self.p[pin]
            assert (v(net[1:]) > 1.65) == self.h.v[net], pin
        pair = str(int(v("recv" if fault == "receiver" else "en") > 1)) + str(
            int(v("window") > 1.1)
        )
        return dict(
            pair=pair,
            starts=self.h.triggers,
            trip=int(trip),
            before_V=round(observed, 7),
            **self.read(
                "v33 want want_n ask en clear accept armed spent spent_n time_ok window memory seen out lead tip proof cold"
            ),
        )

    def fresh(self, fault=""):
        self.event(0, 0, fault=fault)
        self.event(1, 0, fault=fault)
        row = self.event(1, 1, fault=fault)
        assert row["tip"] > 2 and row["pair"] == "11"
        return row

    def start(self, fault=""):
        self.reset()
        return self.fresh(fault)
