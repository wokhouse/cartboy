"""Disconnected rearm-07 DC operating points. Inputs are simulated; delay is separate.

The event model supplies stored bits, not the lead voltage or TS verdict. Rebuild
all package calls in pin order. Reuse minimum-04's averaged buck, charger and test load.
"""

import math
import subprocess
import sys
from importlib import import_module
from pathlib import Path

from check import BASE, HERE, export, numbered, rows, validate
from spice_models import MODELS, NOR, SUPPLY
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
                    model or (".030" if ref == "R32" else b.VALUES[part["code"]]),
                ]
            )
        )
    assert len(lines) == 109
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
        self.trips = (False,) * 4
        self.sample = None

    def v(self, name):
        sample = self.sp.vector(name)[0]
        if not math.isfinite(sample):
            raise ValueError("non-finite operating point: " + name)
        return sample

    def solve(
        self,
        t,
        q,
        gate,
        *,
        fault="",
        feed=False,
        ce_ok=False,
        used=False,
        request=False,
        grant=False,
        prime=False,
        ntc=10000,
        ts_hold=None,
        adapter_ua=38,
        contact=0.0,
        proof_hold=None,
        blank_hold=None,
        aged=False,
        miss_low=False,
    ):
        b, h = self.b, self.h
        # The old deck calls U8.5 armedbit. On 06 and 07 this is the
        # unused, positive Q: its complement drives the armed net.
        deck = b.deck(t, q, gate, (*h.q, h.window))
        deck = sub(deck, b.NET, self.net)
        if not 36.5 <= adapter_ua <= 39.5 or not (
            math.isfinite(contact) and contact >= 0
        ):
            raise ValueError("outside sensitivity range")
        if contact:
            if fault == "wire":
                raise ValueError("conflicting contact models")
            deck = sub(deck, "Rloop lead tip .020", f"Rloop lead tip {0.020 + contact}")
        deck = sub(
            deck,
            "Bts g ts i={v(bus,g)>=4.6 ? 38u : 0}",
            "Bts g ts i={v(bus,g)>=4.6 ? " + str(adapter_ua) + "u : 0}",
        )
        # The event solver sets both Q states; check the asynchronous pins
        # after settling. Pulse masking has already been evaluated by Board.
        for a, z in [
            ("v(clr1,g)>1.65 ? armedbit*v(rail,g) : 0", "armedbit*v(rail,g)"),
            ("v(clr2,g)>1.65 ? spentbit*v(rail,g) : 0", "spentbit*v(rail,g)"),
            ("12u+v(q1,clr2)/10k", "12u"),
            # U3.17 drives one pull; the other section now loads U8.9.
            ("2*v(en,g)+v(chg,g)", "v(en,g)+v(chg,g)"),
            (
                "v(clr,g)>1.65 && v(na,g)<.5 && v(b,g)>2 ? timebit*v(rail,g) : 0",
                "timebit*v(rail,g)",
            ),
            ("Rntc ts g 10k", f"Rntc ts g {ntc}"),
            ("Rdummy tip 0 {ohms}", "Rdummy tip rsock {ohms}"),
            ("v(tip)/ohms+", "v(tip,rsock)/ohms+v(lead,proof)/100k+"),
        ]:
            deck = sub(deck, a, z)
        params = f""".param openbit={int(h.early)} latched={int(h.v["/seen"])} tokenbit={int(h.token)}
.param cebit={int(ce_ok)} usedbit={int(used)}
.param feedbit={int(feed)} reqbit={int(request)} clockbit={int(grant)} source_ohms={1 if prime else 1e12}
"""
        deck = sub(deck, "\n.op\n", "\n" + params + NOR + SUPPLY + "\n.op\n")
        extra = ""
        if fault == "clamp":
            deck = sub(deck, "XQ2 lost 0 accept sink", "Ropen accept 0 1e12")
        elif fault == "spent-low":
            # Only U8.8 fails. The internal latch still responds to U8.13.
            deck = sub(deck, "Bqb2 qb2 g v={v(rail,q2)}", "Bqb2 qb2 g v=0")
        elif fault == "u8-active":
            # 06 and 07: pin 5 is NC; 6 is armed. Hold 5/6/8/9 at 0101.
            deck = sub(deck, "Bq1 q1 g v={armedbit*v(rail,g)}", "Bq1 q1 g v=0")
            deck = sub(
                deck, "Bq2 q2 g v={spentbit*v(rail,g)}", "Bq2 q2 g v={v(rail,g)}"
            )
        elif fault in ("en-high", "en-low"):
            # Keep the complementary driver responsive to internal state.
            deck = sub(
                deck,
                "Bqb2 qb2 g v={v(rail,q2)}",
                "Bqb2 qb2 g v={(1-spentbit)*v(rail,g)}",
            )
            deck = sub(
                deck,
                "Bq2 q2 g v={spentbit*v(rail,g)}",
                "Bq2 q2 g v=" + ("0" if fault == "en-low" else "{v(rail,g)}"),
            )
        elif fault == "token-low":
            deck = sub(
                deck, "Bnh qb2 g v={v(rail,q2)}", "Bnh qb2 g v={(1-tokenbit)*v(rail,g)}"
            )
            deck = sub(deck, "Bh q2 g v={tokenbit*v(rail,g)}", "Bh q2 g v=0")
        elif fault == "idle-high":
            deck = sub(
                deck,
                "B1 y1 g v={max(v(a1,g),v(b1,g))<1.65 ? v(rail,g) : 0}",
                "B1 y1 g v={v(rail,g)}",
            )
        elif fault in ("clear-high", "clear-low"):
            deck = sub(
                deck,
                "B4 y4 g v={min(v(a4,g),v(b4,g))>1.65 ? v(rail,g) : 0}",
                "B4 y4 g v=" + ("0" if fault == "clear-low" else "{v(rail,g)}"),
            )
        elif fault == "window-high":
            deck = sub(
                deck, "Bpermit q2 g v={timebit*v(rail,g)}", "Bpermit q2 g v={v(rail,g)}"
            )
        elif fault == "backup":
            deck = sub(deck, "XU12 clear accept", "XU12 clear isolated")
            extra = "Ropen isolated 0 1e12"
        elif fault in ("vin", "blink"):
            deck = sub(deck, "sw pack buck", "sw burg buck")
            deck = sub(deck, "C1 pack 0", "C1 burg 0")
            deck = sub(deck, "Binput pack 0 i={v(en)", "Binput pack 0 i={0")
            extra = "Vloss burg 0 0"
            if fault == "blink" and proof_hold is None:
                raise ValueError("missing initial proof")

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
        elif fault in ("bias-open", "q4-open", "both-open"):
            if fault in ("q4-open", "both-open"):
                deck = sub(deck, "XQ4 feed 0 bias sink", "Roff4 bias 0 1e12")
            if fault in ("bias-open", "both-open"):
                deck = sub(
                    deck, "third 0 bias clear veto", "third 0 disconnected clear veto"
                )
                extra = "Ropen disconnected 0 1e12"
        elif fault == "feed-high":
            # Single driven output, not a frozen U15 or a forced state bit.
            deck = sub(
                deck, "Bnf qb1 g v={v(rail,q1)}", "Bnf qb1 g v={(1-feedbit)*v(rail,g)}"
            )
            deck = sub(deck, "Bf q1 g v={feedbit*v(rail,g)}", "Bf q1 g v={v(rail,g)}")
        elif fault == "q3-weld":
            deck = sub(deck, "XQ3 ce_ok 0 ce_mid sink", "Rshort3 ce_mid 0 .1")
        elif fault == "shared-hot-miss":
            # U12.13 alone cannot sink. Its single output feeds both clears.
            deck = sub(
                deck, "hot ts 0 eligible eligible veto", "hot ts 0 nohot eligible veto"
            )
            extra = "Rhot nohot 0 1e12"
        elif fault == "ce":
            extra = "Rshort ce_n 0 .1"
        elif fault == "weld":
            deck = sub(deck, "Sfeed a y on g pole", "Rweld a y .06")
            deck = sub(deck, "Sclear y g g on qod", "Ropen y g 1e12")
        elif fault:
            raise ValueError(fault)
        if ts_hold is not None:
            if not 0 <= ts_hold <= 3.3:
                raise ValueError("invalid capacitor snapshot")
            extra += f"\nVts_hold ts 0 {ts_hold}"
        if miss_low:
            deck = sub(deck, "XU17 clear clear ", "XU17 clear low_unused ")
            extra += "\nRmiss low_unused 0 1e12"
        # Snapshot the independent pressure integrator on either side of
        # its trip. No implicit time step, no 3.3 V pulse-width guarantee.
        extra += "\nVage age 0 " + ("2.4" if aged else "0")
        if blank_hold is not None:
            extra += f"\nVblank blank 0 {blank_hold}"
        if proof_hold is not None:
            extra += f"\nVsample proof 0 {proof_hold}"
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
        brief=False,
        carry=False,
        within=False,
        contact=0.0,
        aged=False,
        miss_low=False,
    ):
        ports = {
            "": {},
            "cc1": {"rp1": 56000},
            "cc2": {"rp2": 56000},
            "bus": {"usb": 5},
        }
        if stimulus is not None and port:
            raise ValueError("port duplicated by explicit stimulus")
        t = stimulus or self.b.Stimulus(**ports[port])
        q = self.b.c.Outputs("freeze", "low", bits, want)
        v = self.v

        # Optional one-event samples BEFORE DC proof settles. Assume the
        # lead and spent_n go to zero immediately and hold that RC result
        # through the veto, then optionally this same instant on return.
        hold = blank = None
        if within and not brief:
            raise ValueError("within requires brief startup")
        if sum([carry, brief, gap_ms is not None]) > 1:
            raise ValueError("overlapping samples")
        if carry:
            if self.sample is None or not (gate and want) or port or expire:
                raise ValueError("no adjacent return")
            hold, blank = self.sample
        if gap_ms is not None:
            if (
                fault != "u8-active"
                or gap_ms not in (3, 7)
                or gate
                or not want
                or port
                or stimulus is not None
                or expire
                or not self.h.window
                or not self.h.token
                or self.h.q != (False, True)
            ):
                raise ValueError("requires an active draw then a pressure drop")
            hold = v("proof") * math.exp(-gap_ms / 5)
        if brief:
            if (
                not (gate and want and self.h.v["/gate"])
                or port
                or stimulus is not None
                or not (
                    fault in ("blink", "clear-low", "token-low", "en-low", "wire")
                    or (expire and not fault)
                )
            ):
                raise ValueError("unexpected brief loss")
            if (expire or fault in ("blink", "en-low")) and not self.h.window:
                raise ValueError("live window required")
            # With an active window, suppressing only token does NOT
            # interrupt the pole. Before the very first window, it does
            # prevent launch. No fictitious collapse on an active output.
            if fault == "token-low" and self.h.window:
                if not self.h.q[1] or v("lead") < 1:
                    raise ValueError("live lead required")
                hold = v("proof")
            else:
                hold = v("proof") * math.exp(-1 / 5)
            # Suppress a first signal or break the contact during startup.
            # C33 starts charged only for an unused, settled idle allowance.
            # At zero return the bias sees R33 || (R34+R35+R32).
            if not self.h.q[1] and not self.h.window:
                ms = 0.1 if within else 1.0
                tau = 1e-3 / (1 / 2550 + 1 / 101780.03)
                blank = v("blank") * math.exp(-ms / tau)
                hold = v("proof") * math.exp(-ms / 5)
        self.sample = None if carry or hold is None else (hold, blank)

        def solve():
            self.solve(
                t,
                q,
                gate,
                fault=fault,
                proof_hold=hold,
                blank_hold=blank,
                contact=contact,
                aged=aged,
                miss_low=miss_low,
            )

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

        def step(trips, *, elapsed=False, close=False):
            self.h.step(
                gate,
                want,
                actual,
                expire=elapsed,
                drive={
                    "spent-low": {"U8.8": 0},
                    "u8-active": {"U8.5": 0, "U8.6": 1, "U8.8": 0, "U8.9": 1},
                    "idle-high": {"U11.1": 1},
                    "en-high": {"U8.9": 1},
                    "en-low": {"U8.9": 0},
                    "token-low": {"U15.9": 0},
                    "clear-low": {"U16.11": 0},
                    "clear-high": {"U16.11": 1},
                    "window-high": {"U9.5": 1},
                }.get(fault),
                open_clamp=fault == "clamp",
                open_backup=fault == "backup",
                low_proof=trips[0],
                low_current=trips[1],
                high_current=trips[2],
                aged=trips[3],
                close=close,
            )
            solve()

        step(self.trips, elapsed=expire)
        # An ordinary observation is after the short launch window. Keep it
        # open only for an explicitly early trial. A carry applies the next
        # input BEFORE closing it, so a recovery inside can really launch.
        if self.h.early and not within:
            step(self.trips, close=True)

        def inputs():
            return (
                v("proof") < v("cold"),
                v("sense") < v("floor_i") and not miss_low,
                v("rsock") > v("trip"),
                v("age") > v("two"),
            )

        initial = inputs()
        observed, before_lead, before_sense = v("proof"), v("lead"), v("sense")
        before_A = (v("tip") - v("rsock")) / t.ohms
        # Remember which sink observed the transient before clearing the
        # state. Clear can itself restore spent_n and erase the indication.
        for _ in range(8):
            active = inputs()
            if active == self.trips:
                break
            self.trips = active
            step(active)
        else:
            raise RuntimeError("no stable detector decision")
        for pin in (
            "U3.17",
            "U8.9",
            "U9.13",
            "U9.9",
            "U9.10",
            "U9.11",
            "U9.2",
            "U9.3",
            "U16.3",
            "U16.6",
            "U16.8",
            "U16.11",
            "U8.1",
            "U8.6",
            "U15.13",
            "U8.4",
            "U15.8",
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
            ohms=t.ohms,
            load_A=round((v("tip") - v("rsock")) / t.ohms, 7),
            tip=round(v("tip") - v("rsock"), 7),
            before_A=round(before_A, 7),
            before_lead=round(before_lead, 7),
            low_i=int(initial[1]),
            high_i=int(initial[2]),
            age_trip=int(initial[3]),
            before_sense=round(before_sense, 7),
            pair=pair,
            starts=self.h.triggers,
            trip=int(initial[0]),
            before_V=round(observed, 7),
            **self.read(
                "v33 want rest en clear accept armed spent_n token token_n matched start early time_ok window lost fresh seen out lead rsock proof cold age two blank sense floor_i"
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
