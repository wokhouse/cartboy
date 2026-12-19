"""Matched feedback failure and spurious drain pulse on 01 vs 02.

The pin model advances the latches with no timer expiry. ngspice solves the
endpoints including the failed output; the bit solver does not supply tip V.
"""

import sys

from check import HERE
from dc import Fixture, load_base
from tables import serialize


def sequence(f, case):
    f.reset()
    b = f.b
    trace = []
    for label, g, en in [
        ("idle", 0, 0),
        ("pressed", 1, 0),
        ("draw", 1, 1),
        ("drop", 1, 0),
        ("challenge", 1, 0),
        ("recover", 1, 0),
        ("retry", 1, 1),
        ("release", 0, 0),
        ("again", 1, 0),
        ("fresh", 1, 1),
    ]:
        pin = (
            "U11.10"
            if case == "feedback"
            else "U10.13"
            if label == "challenge"
            else None
        )
        pair = f.hw.step(g, en, force_low=pin)
        deck = f.circuit(
            b.Stimulus(), b.c.Outputs("freeze", "low", "11", bool(en)), bool(g)
        )
        if pin == "U11.10":
            # Override the actual third NOR output, not just the feedback term.
            assert deck.count("B3 y3 g v=") == 1
            deck = "\n".join(
                "B3 y3 g v=0" if s.startswith("B3 y3 g v=") else s
                for s in deck.split("\n")
            )
        if pin == "U10.13":
            # In 01 this sinks accept. In 02 the same pin sinks clear.
            node = f.pins[pin].removeprefix("/")
            assert deck.count("\n.op\n") == 1
            deck = deck.replace("\n.op\n", f"\nRdrain {node} 0 40\n.op\n")
        f.sp.run(deck)
        v = f.v
        assert v("v33") > 3
        for name in (
            "U8.1",
            "U8.5",
            "U8.8",
            "U8.13",
            "U11.4",
            "U11.10",
            "U11.13",
            "U9.5",
        ):
            n = f.pins[name]
            assert (v(n[1:]) > 1.65) == f.hw.v[n], (label, name, v(n[1:]), f.hw.v[n])
        assert pair == str(int(v("en") > 1)) + str(int(v("window") > 1.1))
        if pin:
            assert v(f.pins[pin][1:]) < 0.1
        trace.append(
            dict(
                revision="02" if f.revision == "rearm" else "01",
                fault=case,
                event=label,
                forced_low=pin or "",
                command=pair,
                starts=f.hw.triggers,
                **{
                    n + "_V": round(v(n), 7)
                    for n in ("armed", "clear", "accept", "window", "out", "tip")
                },
            )
        )
    return trace


def trials():
    b = load_base()
    sp = b.sp.Spice()
    data = []
    for rev in ("01", "rearm"):
        f = Fixture(b, sp, rev)
        for fault in ("feedback", "drain"):
            data.extend(sequence(f, fault))
    return data


if __name__ == "__main__":
    data = trials()
    text = serialize(data)
    if sys.argv[1:] == ["--stdout"]:
        print(text, end="")
    elif sys.argv[1:] or text != (HERE / "faults.csv").read_text():
        raise SystemExit("unexpected fault replay")
    else:
        print("matched fault replay:", len(data), "endpoints")
