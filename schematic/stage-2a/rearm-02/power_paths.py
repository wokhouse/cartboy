"""Review-only power partitions. These substitutions are not fitted parts.

Do not infer switching order from the independent charger operating points.
Pressure, EN and timer history are retained within each load-side trace.
"""

import sys

from check import HERE
from dc import Fixture, load_base
from tables import serialize


def substitute(deck, old, new):
    if deck.count(old) != 1:
        raise ValueError("fixture changed: " + old)
    return deck.replace(old, new)


def solve(f, trial, case, deck, feed="usb", buck="en", vin="pack"):
    f.sp.run(deck)

    def read(node):
        return round(f.v(node), 7)

    if f.v("v33") > 3:
        for n, bit in [
            ("window", f.hw.window),
            ("armed", f.hw.q[0]),
            ("spent_n", not f.hw.q[1]),
        ]:
            assert (f.v(n) > 1.65) == bit, (trial, case, n, f.v(n))
    return {
        "trial": trial,
        "case": case,
        "starts": f.hw.triggers,
        "in_V": read(feed),
        "buck_en_V": read(buck),
        "vin_V": read(vin),
        "logic_V": read("v33"),
        "cell_A": -read("vcell#branch"),
        **{
            n + "_V": read(n)
            for n in (
                "usb",
                "sys",
                "ce_n",
                "ts",
                "en",
                "loss",
                "clear",
                "armed",
                "accept",
                "window",
                "out",
                "tip",
            )
        },
    }


def charger(f, trial, voc):
    b = f.b
    for name in (
        "unplugged",
        "attached-off",
        "fresh-charge",
        "enable-short",
        "feed-open",
        "upstream-only",
        "feed-closed-short",
        "feed-weld-off",
    ):
        f.reset()
        t = b.Stimulus(voc=voc, usb=0 if name == "unplugged" else 5)
        q = b.c.Outputs("freeze", "low", "11", False, charge=name == "fresh-charge")
        extra = (
            "Rfault ce_n 0 .1"
            if name
            in ("enable-short", "feed-open", "upstream-only", "feed-closed-short")
            else ""
        )
        deck = f.circuit(t, q, False, extra)
        inlet = "usb"
        if name in ("feed-open", "upstream-only", "feed-closed-short", "feed-weld-off"):
            # Hypothetical input break only. C10 follows U5.10. Place a
            # test bleed on its island so open-circuit DC is well defined.
            inlet = "charge_in"
            deck = substitute(
                deck, "nc_stat1 usb 0 linear", "nc_stat1 charge_in 0 linear"
            )
            deck = substitute(deck, "C10 usb 0", "C10 charge_in 0")
            r = ".02" if name in ("feed-closed-short", "feed-weld-off") else "1e12"
            deck = substitute(
                deck,
                "\n.op\n",
                f"\nRprobe usb charge_in {r}\nRbleed charge_in 0 1meg\n.op\n",
            )
            if name == "upstream-only":
                # Counterfactual: an ideal supply selector has already chosen
                # USB for U6.5/6/8. No claims about its implementation.
                deck = substitute(
                    deck, "lx1 sys sys force sys", "lx1 usb usb force usb"
                )
                for ref in ("C13", "C14"):
                    deck = substitute(deck, ref + " sys 0", ref + " usb 0")
        yield solve(f, trial, name, deck, feed=inlet)


def begin(f, clamp_open=False):
    f.reset()
    assert f.hw.step(0, 0, open_clamp=clamp_open) == "00"
    assert f.hw.step(1, 0, open_clamp=clamp_open) == "00"


def interruption(f, trial):
    watch = trial == "watched"
    b = f.b
    begin(f)
    q = b.c.Outputs("freeze", "low", "11", True)
    for name in ("active", "low", "restored", "fresh"):
        if name == "fresh":
            f.hw.step(0, 0)
            f.hw.step(1, 0)
        low = name == "low"
        f.hw.step(1, 1, local_en=False if watch and low else None)
        deck = f.circuit(b.Stimulus(), q, True)
        no_vin = low and trial == "buck-supply"
        if no_vin:
            # Only the local converter supply is forced down. The pack,
            # U7 bias and logic all stay valid. Not a floating-pin model.
            deck = substitute(deck, "sw pack buck", "sw local_supply buck")
            deck = substitute(deck, "C1 pack 0", "C1 local_supply 0")
            deck = substitute(deck, "Binput pack 0 i={v(en)", "Binput pack 0 i={0")
            deck = substitute(deck, "\n.op\n", "\nVlocal local_supply 0 0\n.op\n")
        elif low:
            # Forced level at U1.1 only. Not a prediction of a floating pin.
            deck = substitute(deck, "XU1 en ", "XU1 receiver ")
            deck = substitute(
                deck, "Binput pack 0 i={v(en)", "Binput pack 0 i={v(receiver)"
            )
            deck = substitute(deck, "\n.op\n", "\nVlocal receiver 0 0\n.op\n")
            if watch:
                deck = substitute(deck, "R22 en loss", "R22 receiver loss")
                deck = substitute(deck, "max(0,v(en,loss))", "max(0,v(receiver,loss))")
        yield solve(
            f,
            trial,
            name,
            deck,
            buck="receiver" if low and not no_vin else "en",
            vin="local_supply" if no_vin else "pack",
        )


def port_test(f, port, bad):
    b = f.b
    begin(f, bad)
    trial = port + ("-open" if bad else "-intact")
    params = {"cc1": {"rp1": 56000}, "cc2": {"rp2": 56000}, "bus": {"usb": 5}}[port]
    q = b.c.Outputs("freeze", "low", "11", True)
    for tag in ("active", "veto", "detach"):
        t = b.Stimulus(**(params if tag == "veto" else {}))
        f.hw.step(
            1,
            1,
            ("usb" if port == "bus" else port) if tag == "veto" else "",
            open_clamp=bad,
        )
        deck = f.circuit(t, q, True)
        if bad:
            deck = substitute(deck, "XQ2 deny 0 accept sink", "Ropen accept 0 1e12")
        yield solve(f, trial, tag, deck)


def study():
    b = load_base()
    f = Fixture(b, b.sp.Spice(), "rearm")
    p = f.pins
    assert p["U5.10"] == p["C10.1"] == p["J1.2"] == "/usb"
    assert p["U6.5"] == p["U6.6"] == p["U6.8"] == p["U5.1"] == "/sys"
    assert p["U1.1"] == p["U3.17"] == p["R22.1"] == "/en"
    assert p["Q2.3"] == p["RN5.5"] == p["U8.13"] == "/accept"
    out = [*charger(f, "low", 2.75), *charger(f, "normal", 3.6)]
    assert p["U1.6"] == p["C1.1"] == p["U7.4"] == p["J2.1"] == "/pack"
    for trial in ("watched", "unsensed", "buck-supply"):
        out.extend(interruption(f, trial))
    for bad in (False, True):
        for port in ("cc1", "cc2", "bus"):
            out.extend(port_test(f, port, bad))
    assert len(out) == len({(r["trial"], r["case"]) for r in out}) == 46
    return out


if __name__ == "__main__":
    data = study()
    text = serialize(data)
    if sys.argv[1:] == ["--stdout"]:
        print(text, end="")
    elif sys.argv[1:] or text != (HERE / "power.csv").read_text():
        raise SystemExit("power results differ")
    else:
        print("power partitions:", len(data), "operating points")
