"""Matched behavioral ngspice endpoints. No transient or hardware credit.

An event solver owns the two flip-flops and the stored side of the NOR loop.
SPICE computes the other side and checks the loop closes at each operating
point. Crucially, timebit stays HIGH on both sides of the early retry: U9.3,
not the timer expiry or a changed controller, must actually remove the grant.
"""

import sys
from importlib import import_module
from pathlib import Path

from check import BASE, HERE, OLD, PREV, rows, validate
from edges import Board, export
from tables import serialize


def load_base():
    sys.path.insert(0, str(BASE))
    try:
        b = import_module("board")
    finally:
        sys.path.pop(0)
    for m in (b, b.c, b.inv, b.cutoff, b.s):
        if not m.__file__ or Path(m.__file__).resolve().parent != BASE:
            raise ImportError(m.__file__)
    return b


# Open the cross coupling only at U11.6. The stored logic state there must
# equal the calculated level at U11.10, which actually drives the last gate.
NOR = """
.subckt stop02 y1 a1 b1 y2 a2 b2 g a3 b3 y3 a4 b4 y4 rail
B1 y1 g v={max(v(a1,g),v(b1,g))<1.65 ? v(rail,g) : 0}
B2 y2 g v={max(v(a2,g),latched*v(rail,g))<1.65 ? v(rail,g) : 0}
B3 y3 g v={max(v(a3,g),v(b3,g))<1.65 ? v(rail,g) : 0}
B4 y4 g v={max(v(a4,g),v(b4,g))<1.65 ? v(rail,g) : 0}
Bload rail g i={v(rail,g)>1 ? 2u : 0}
.ends stop02
"""


def network(b, pins, source=HERE):
    if source == HERE:
        validate(pins)
    elif source != PREV or len(pins) != 294:
        raise ValueError("unknown endpoint")
    lines = []
    for r in rows(source / "parts.csv"):
        ref = r["ref"]
        nodes = r["pins_by_number"].split()
        ids = "ABCD" if ref == "SW1" else range(1, len(nodes) + 1)
        for pin, net in zip(ids, nodes, strict=True):
            name = pins[f"{ref}.{pin}"]
            if not name.startswith("unconnected-") and name != "/" + net:
                raise ValueError((ref, pin, net, name))
        if ref == "L1":
            # Same winding resistance as the 03c deck.
            nodes[-1] = "end_l"
        model = {"U11": "stop02", "Q2": "sink", "RN5": "pulls"}.get(
            ref, b.MODELS.get(ref)
        )
        lines.append(
            " ".join(
                [("X" if model else "") + ref, *nodes, model or b.VALUES[r["code"]]]
            )
        )
    assert len(lines) == (68 if source == HERE else 67) and b.NET.count("\nRdcr ") == 1
    fixture = b.NET[b.NET.index("\nRdcr ") :]
    return "\n".join(lines) + fixture


class Fixture:
    def __init__(self, b, spice, revision):
        self.b = b
        self.sp = spice
        self.revision = revision
        source = {"03c": OLD, "01": PREV, "rearm": HERE}[revision]
        self.new = source != OLD
        self.pins = export(source)
        self.net = network(b, self.pins, source) if self.new else b.NET
        self.reset()

    def reset(self):
        self.hw = Board(self.pins)
        self.elapsed = False

    def circuit(self, t, q, gate, extra=""):
        h = self.hw
        deck = self.b.deck(t, q, gate, (*h.q, not self.elapsed))
        assert deck.count(self.b.NET) == 1 and deck.count("\n.op\n") == 1
        if self.new:
            extra += f"\n.param latched={int(h.logic[self.pins['U11.6']])}\n" + NOR
            deck = deck.replace(self.b.NET, self.net).replace(
                "minimum-04 /",
                "rearm-02 /" if self.revision == "rearm" else "rearm-01 /",
                1,
            )
        if self.revision == "rearm":
            deck = deck.replace(
                "the fourth removes accept at low pressure.",
                "the fourth joins clear to detect a spent EN loss.",
            )
            # The event solver owns both asynchronous clears. Break the DC
            # feedback through the FF outputs, then check the resulting pins.
            # R17 no longer exists. Account for the new source currents at
            # the pressure, enable and spent_n drivers instead of U8.5.
            for prior, changed in (
                ("v(clr1,g)>1.65 ? armedbit*v(rail,g) : 0", "armedbit*v(rail,g)"),
                ("v(clr2,g)>1.65 ? spentbit*v(rail,g) : 0", "spentbit*v(rail,g)"),
                ("12u+v(q1,clr2)/10k", "12u"),
            ):
                assert deck.count(prior) == 1
                deck = deck.replace(prior, changed)
            extra += "\nBrearm v33 0 i={max(0,v(gate,accept))/10k+(max(0,v(en,loss))+max(0,v(spent_n,loss)))/100k}\n"
        return deck.replace("\n.op\n", "\n" + extra + "\n.op\n")

    def solve(self, t, q, gate, extra):
        self.sp.run(self.circuit(t, q, gate, extra))

    def v(self, node):
        return self.sp.vector(node)[0]

    def event(self, t, q, gate, expire=False, extra=""):
        v = self.v
        self.solve(t, q, gate, extra)
        if v("v33") < 3:
            # The one depleted case is a full loss, not a brownout trajectory.
            assert v("v33") < 0.01 and not q.en and not gate
            self.reset()
        else:
            before = self.hw.triggers
            # The U10 sinks share a wired line. Select an asserted input
            # from actual pin voltages, not the requested source type.
            port = next(
                (
                    key
                    for key, node in [("cc1", "cc1"), ("cc2", "cc2"), ("usb", "bus_hw")]
                    if v(node) > v("trip")
                ),
                "",
            )
            # A low comparator output can be transient: when it revokes
            # U8.5, Q2 clears spent, releasing the original demand.
            self.hw.step(v("gate") > v("v33") / 2, v("en") > 1.65, port, expire)
            if expire:
                self.elapsed = True
            if before != self.hw.triggers:
                self.elapsed = False
        self.solve(t, q, gate, extra)
        h = self.hw
        if v("v33") > 3:
            for node, bit in h.logic.items():
                assert (v(node[1:]) > 1.65) == bit, (node, bit, v(node[1:]))
            if self.revision == "rearm":
                assert abs(v("loss") - (v("en") + v("spent_n")) / 2) < 1e-5
                assert abs(v("third") - v("v33") / 3) < 1e-5
                assert (v("clear") > 1.65) == h.v[self.pins["U8.1"]]
                assert (v("accept") > 1.65) == h.v[self.pins["U8.13"]]
                assert not h.q[0] or v("clear") > 1.65
                assert not h.q[1] or v("accept") > 1.65
            assert (v("window") > 1.65) == h.window
            assert (v("armed") > 1.65) == h.q[0]
            assert (v("spent_n" if self.new else "spent") > 1.65) == (
                h.q[1] != self.new
            )
        result = {"time_available": int(not self.elapsed), "grants": h.triggers}
        for node in [
            "gate",
            "en",
            "clear",
            "accept",
            "armed",
            "spent_n",
            "ask",
            "blocked",
            "run_ok",
            "window",
            "out",
            "lead",
            "tip",
        ]:
            if not self.new and node in ("ask", "blocked"):
                result[node + "_V"] = ""
            elif not self.new and node == "spent_n":
                result[node + "_V"] = round(v("nc_q2"), 7)
            else:
                result[node + "_V"] = round(
                    v("spent" if not self.new and node == "run_ok" else node), 7
                )
        result["cell_A"] = round(-v("vcell#branch"), 7)
        return result


def challenges(f):
    b = f.b
    out = {}

    def step(label, gate=True, en=True, expire=False, extra="", **kw):
        t = b.Stimulus(**kw)
        q = b.c.Outputs("freeze", "low", "11", en)
        answer = f.event(t, q, gate, expire, extra)
        if label:
            assert label not in out
            out[label] = answer

    def start(label=""):
        f.reset()
        step("", False, False)
        step("", True, False)
        step(label)
        assert f.v("tip") > 2

    start("first")
    step("drop", en=False)
    step("retry")
    step("second-drop", en=False)
    step("again")
    step("idle", False, False)
    step("new-pressure", True, False)
    step("fresh")
    step("expired", expire=True)
    step("late-drop", en=False)
    step("late-retry")
    for name, kw in [
        ("cc1", {"rp1": 56000}),
        ("cc2", {"rp2": 56000}),
        ("usb", {"usb": 5}),
    ]:
        start()
        step(name, **kw)
        step(name + "-held")
        step("", en=False)
        step(name + "-retry")
        step("", False, False)
        step("", True, False)
        step(name + "-new")
    start()
    step("bypass", usb=5, extra="Rbypass out lead .020")
    for label, extra in [("ce-ok", ""), ("ce-short", "Rfault ce_n 0 0.1")]:
        f.reset()
        step(label, False, False, usb=5, voc=3.6, extra=extra)
    return out


def normal(f):
    # Repeat the 03c stimulus schedule, not the original electrical answers.
    b = f.b
    f.reset()
    puff, ctl, q = b.c.Puff(), b.c.Controller(), b.c.Outputs("wait", "low")
    actual = []
    for (label, t), old in zip(b.sequence(), rows(BASE / "trace.csv"), strict=True):
        gate = puff.sample(t.pa)
        f.event(t, q, gate)

        def sample(node, fixture=f):
            return b.c.adc(fixture.v(node), fixture.v("v33"))

        if f.v("v33") < 3:
            puff, ctl, q = b.c.Puff(), b.c.Controller(), b.c.Outputs("off", "low")
        elif t.sleep:
            q = b.c.Outputs("sleep", ctl.level)
        else:
            q = ctl.step(
                sample("bat_s"),
                button=f.v("button") < 0.7,
                gate=f.v("gate") > 1.8,
                cc1=sample("cc1"),
                cc2=sample("cc2"),
                vbus=sample("usb_s"),
            )
        now = f.event(t, q, gate)
        assert (label, q.mode, q.level, q.bits, int(q.en), int(q.charge), q.led) == (
            old["name"],
            old["mode"],
            old["level"],
            old["bits"],
            int(old["en"]),
            int(old["charge"]),
            old["led"],
        ), label
        actual.append(
            {
                "name": label,
                "level": q.level,
                "mode": q.mode,
                "tip_V": now["tip_V"],
                "cell_A": now["cell_A"],
                "difference_V": round(now["tip_V"] - float(old["tip_V"]), 7),
            }
        )
    return actual


def run():
    b = load_base()
    spice = b.sp.Spice()
    old = Fixture(b, spice, "03c")
    new = Fixture(b, spice, "rearm")
    return {"03c": challenges(old), "rearm": challenges(new)}, normal(new)


def records(events, profile):
    paired = []
    for rev, cases in events.items():
        for event, row in cases.items():
            paired.append({"revision": rev, "event": event, **row})
    return {"events.csv": paired, "normal.csv": profile}


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--stdout", "events.csv"], ["--stdout", "normal.csv"]):
        raise SystemExit("expected no args or --stdout events.csv|normal.csv")
    for filename, data in records(*run()).items():
        if sys.argv[1:] == ["--stdout", filename]:
            print(serialize(data), end="")
        elif not sys.argv[1:]:
            if (HERE / filename).read_text() != serialize(data):
                raise ValueError("stale electrical results: " + filename)
            print(filename, len(data), "rows agree")
