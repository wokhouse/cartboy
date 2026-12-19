"""Host model and five hold decisions on the new schematic, not the routed PCB."""

import argparse
import importlib
import json
import math
import sys
from pathlib import Path

from check import BASE, HERE, ROOT, rows
from dc import Fixture, load_base


def screen(f):
    parent = ROOT / "study/stage-2a/features"
    sys.path.insert(0, str(parent))
    try:
        product = importlib.import_module("product")
    finally:
        sys.path.pop(0)
    if not product.__file__ or Path(product.__file__).resolve().parent != parent:
        raise ImportError("unexpected policy model")
    b = f.b
    unit = product.Controller(product.Retained(False))
    q = b.c.Outputs("locked", "low")
    t = b.Stimulus(pa=0)

    def tick(gate=False, action=None):
        nonlocal q
        f.event(t, q, gate)

        def adc(k):
            return b.c.adc(f.v(k), f.v("v33"))

        sample = product.Sample(
            adc("bat_s"), f.v("gate") > 1.8, adc("cc1"), adc("cc2"), adc("usb_s")
        )
        status = unit.step(sample, local=action)
        q = b.c.Outputs(
            status.mode, status.level, status.selection or "00", status.mode == "draw"
        )
        return f.event(t, q, gate)

    tick()
    tick(action="unlock")
    rest = tick()
    tick(True)
    unwanted = tick(True)  # no physical pressure, only the shared gate changed
    tick()
    tick()
    puff = b.c.Puff()
    t = b.Stimulus(pa=-170)
    for _ in range(4):
        tick(puff.sample(t.pa))
    if not (q.en and q.level == "low" and q.bits == "11" and f.v("tip") > 2):
        raise ValueError("no healthy positive control")
    power = f.v("tip") ** 2 / t.ohms
    deck = f.circuit(t, q, True)
    sel = "BselA a g v={da*v(rail,g)}"
    if deck.count(sel) != 1:
        raise ValueError("selector source drift")
    f.sp.run(deck.replace(sel, "BselA a g v=0"))
    wrong = f.v("tip") ** 2 / t.ohms
    assert f.v("a") < 0.001

    # Separate perturbation. Force only the local EN receiver low and then
    # restore it, NOT the controller net. It is a sensitivity test, not an
    # assumption that an open lead naturally falls to zero.
    assert f.pins["U1.1"] == f.pins["U11.2"] == f.pins["U3.17"] == "/en"
    assert deck.count("XU1 en ") == deck.count("Binput pack 0 i={v(en)") == 1
    isolated = deck.replace("XU1 en ", "XU1 0 ").replace(
        "Binput pack 0 i={v(en)", "Binput pack 0 i={0"
    )
    triggers_before = f.hw.triggers
    f.sp.run(isolated)
    interrupted = f.v("tip")
    assert f.v("window") > 3 and f.v("en") > 3 and interrupted < 0.001
    through = f.event(t, q, True)
    assert triggers_before == through["grants"]
    silent = f.event(b.Stimulus(pa=-170, advert=0), q, True)
    return (
        {"commanded_W": power, "wrong_W": wrong},
        {
            "rest_V": rest["tip_V"],
            "false_edge_V": unwanted["tip_V"],
            "isolated_EN_low_V": interrupted,
            "missed_branch_V": through["tip_V"],
        },
        silent["tip_V"],
    )


def thermal():
    # Same unfavorable recovery screen as prepcb-03/reconcile.py; resistance
    # tolerances, no beta spread. Kelvin, ohms, milliamperes -> millivolts.
    def resistance(degc):
        return 10000 * math.exp(3435 * (1 / (273.15 + degc) - 1 / 298.15))

    return {
        "cold_mV": resistance(10) * 0.0395 * 1.01 - 777.5,
        "hot_mV": 145 - resistance(45) * 0.0365 * 0.99,
    }


def evaluate():
    if not __debug__:
        raise RuntimeError("enable assertions")
    b = load_base()
    f = Fixture(b, b.sp.Spice(), "rearm")
    level, fault, silent = screen(f)
    # The fixture uses the very same path for CE and the same NTC. Check
    # that before carrying the temperature screen from the held design.
    assert f.pins["U5.6"] == f.pins["J2.2"] == "/ts"
    assert f.pins["U5.10"] == f.pins["J1.2"] == "/usb"
    table = rows(HERE / "events.csv")
    cases = {(r["revision"], r["event"]): r for r in table}
    assert len(cases) == len(table) == 52

    def n(event, key="tip_V", rev="rearm"):
        return float(cases[rev, event][key])

    fault.update(
        old_restart_V=n("retry", rev="03c"),
        restart_V=n("retry"),
        fresh_V=n("fresh"),
        raw_retry_V=n("retry", "out_V"),
    )
    result = {
        "USB": {
            "silent_V": silent,
            "largest_live_stop_V": max(n(x) for x in ("cc1", "cc2", "usb")),
        },
        "TEMP": thermal(),
        "LEVEL": level,
        "FAULT": fault,
        "CHARGE": {
            "ce_normal_A": n("ce-ok", "cell_A"),
            "ce_grounded_A": n("ce-short", "cell_A"),
        },
    }
    assert result.keys() == {
        r["id"] for r in rows(BASE.parent / "requirements-01/matrix.csv")
    }
    return {
        id_: {"decision": "HOLD", **{k: round(x, 7) for k, x in record.items()}}
        for id_, record in result.items()
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-release", action="store_true")
    args = parser.parse_args()
    rendered = json.dumps(evaluate(), indent=2, allow_nan=False) + "\n"
    if (HERE / "outcomes.json").read_text() != rendered:
        raise SystemExit("unexpected outcomes")
    print(rendered, end="")
    print("HOLD: no layout transfer, manufacture or power. Five open requirements.")
    if args.require_release:
        sys.exit(2)
