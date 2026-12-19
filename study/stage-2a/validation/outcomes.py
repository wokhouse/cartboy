"""03c regression evidence. Read the design and run DC models; no device or serial I/O."""

import argparse
import csv
import importlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOM = HERE.parents[2] / "bom/stage-2a"
MODEL = BOM / "minimum-04"
FEATURES = HERE.parent / "features"
sys.path.insert(0, str(FEATURES))
try:
    f = importlib.import_module("fixture")
finally:
    sys.path.pop(0)
if Path(f.__file__).resolve().parent != FEATURES or f.MODEL != MODEL:
    raise ImportError("wrong fixture")


def read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream, strict=True))


def coverage(rows):
    all_pins = {r["ref"] + "." + r["pin"] for r in read(MODEL / "terminals.csv")}
    ids = {r["id"] for r in read(BOM / "requirements-01/matrix.csv")}
    if (
        len(ids) != 5
        or len(rows) != 8
        or {r["id"] for r in rows} != ids | {"START", "AIR", "LINK"}
    ):
        raise ValueError("fixture scope drift")
    for row in rows:
        pins = row["model_pins"].split()
        if not all(row.values()) or not pins or not set(pins) <= all_pins:
            raise ValueError("fixture contents")
    return ids


def injections():
    # Authorize at rest once. Only sensor logic changes after unlock: physical
    # pressure stays zero. Then change one control output with intent held low.
    b, c = f.b, f.c
    device = f.product.Controller(f.product.Retained(False))
    stop = f.hw.Hardware()
    engine = b.sp.Spice()
    t = b.Stimulus(pa=0)
    q = c.Outputs("locked", "low")

    def sample(gate=False, action=None):
        nonlocal q
        pre = b.read(engine, t, q, gate, stop.bits())
        stop.sample(
            c.TICK_MS, pre["gate"] > pre["half"], pre["en"] > 1.8, pre["clear"] > 1.65
        )

        def adc(n):
            return c.adc(pre[n], pre["v33"])

        s = f.product.Sample(
            adc("bat_s"), pre["gate"] > 1.8, adc("cc1"), adc("cc2"), adc("usb_s")
        )
        v = device.step(s, local=action)
        q = c.Outputs(v.mode, v.level, v.selection or "00", v.mode == "draw")
        stop.sample(0, gate, q.en, pre["clear"] > 1.65)
        return b.read(engine, t, q, gate, stop.bits())

    sample()
    sample(action="unlock")
    rest = sample()
    sample(True)
    spur = sample(True)
    # A second experiment: exercise a healthy draw, not a double fault.
    # The pressure transfer here is the same assumption as minimum-04.
    sample()
    sample()
    puff = c.Puff()
    t = b.Stimulus(pa=-170)
    for _ in range(4):
        normal = sample(puff.sample(t.pa))
    if not (q.en and q.bits == "11" and q.level == "low" and normal["window"] > 3):
        raise ValueError("active control absent")
    circuit = b.deck(t, q, True, stop.bits())
    src = "BselA a g v={da*v(rail,g)}"
    if circuit.count(src) != 1:
        raise ValueError("selector source drift")
    engine.run(circuit.replace(src, "BselA a g v=0"))
    failed = engine.vector("tip")[0]
    a = engine.vector("a")[0]
    return {
        "commanded_W": normal["tip"] ** 2 / t.ohms,
        "wrong_W": failed**2 / t.ohms,
        "requested_A_V": normal["a"],
        "wrong_A_V": a,
    }, {"rest_V": rest["tip"], "false_edge_V": spur["tip"]}


def thermal():
    # Same unfavorable recovery screen as prepcb-03/reconcile.py; resistance
    # tolerances, no beta spread. Kelvin, ohms, milliamperes -> millivolts.
    def resistance(degc):
        return 10000 * math.exp(3435 * (1 / (273.15 + degc) - 1 / 298.15))

    return {
        "cold_mV": resistance(10) * 0.0395 * 1.01 - 777.5,
        "hot_mV": 145 - resistance(45) * 0.0365 * 0.99,
    }


def assess():
    ids = coverage(read(HERE / "fixture.csv"))
    faults = read(MODEL / "faults.csv")
    trace = read(MODEL / "trace.csv")
    by_event = {r["event"]: r for r in faults}
    if len(by_event) != len(faults) or len(trace) != len({r["name"] for r in trace}):
        raise ValueError("duplicate event")

    def num(event, key="tip_V"):
        return float(by_event[event][key])

    level, edge = injections()
    data = {
        "USB": {
            "largest_live_stop_V": max(num(name) for name in ["cc1", "cc2", "vbus"]),
            "silent_V": num("silent-plug-equivalent"),
            "normal_command_overlap": sum(
                int(r["en"]) * int(r["charge"]) for r in trace
            ),
        },
        "TEMP": thermal(),
        "LEVEL": level,
        "FAULT": {
            **edge,
            "interrupted_V": num("dropped-en"),
            "restart_V": num("restart-in-window"),
            "expired_V": num("expired"),
        },
        "CHARGE": {
            "ce_normal_A": num("ce-normal", "cell_A"),
            "ce_grounded_A": num("ce-short", "cell_A"),
            "headroom_before_sys_mA": 995 - 330000 / (680 * 0.99),
        },
    }
    if data.keys() != ids:
        raise ValueError("outcome mismatch")
    # This revision has a fixed review decision. No input can promote it.
    return {
        key: {"decision": "HOLD", **{name: round(v, 7) for name, v in row.items()}}
        for key, row in data.items()
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--require-release", action="store_true")
    args = p.parse_args()
    result = assess()
    rendered = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if (HERE / "observations.json").read_text() != rendered:
        raise SystemExit("changed model outcomes; investigate")
    print(rendered, end="")
    print("HOLD: disconnected model only. No assembly, physical validation or release.")
    if args.require_release:
        sys.exit(2)
