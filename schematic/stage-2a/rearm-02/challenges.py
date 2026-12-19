"""Pin-level reachability and sensitivity. No claim of switch timing or safe energy."""

import json
import sys
from collections import Counter, deque
from copy import copy
from itertools import product

from check import HERE, PREV, rows, validate
from dc import load_base
from edges import Board, export
from tables import serialize


def explore(pins, fault=None):
    """External history is the oracle. Report each first divergence, not all paths."""
    assert {pins[x] for x in ("U10.1", "U10.2", "U10.14")} == {pins["U8.1"]}
    if fault not in (None, "U11.10", "U10.13-open"):
        raise ValueError(fault)
    options = {"open_loss": True} if fault == "U10.13-open" else {"force_low": fault}
    state = Board(pins)
    state.step(0, 0, **options)
    queue = deque([(state, (False,) * 5, "idle", False, ())])
    checked = set()
    counts = Counter()
    errors = []
    labels = ("gate", "enable", "cc1", "cc2", "usb", "timeout")
    while queue:
        b, levels, phase, used, path = queue.popleft()
        key = (
            levels,
            phase,
            used,
            b.q,
            b.clock,
            tuple(b.logic.items()),
            b.timer_clear,
            b.window,
        )
        if key in checked:
            continue
        checked.add(key)
        for i in range(6 if phase == "live" else 5):
            new = tuple(bit ^ (i == j) for j, bit in enumerate(levels))
            g, e, *ports = new
            veto = next(
                (name for bit, name in zip(ports, labels[2:5], strict=True) if bit), ""
            )
            if veto or i == 5:
                after = "denied"
            elif not (g or e):
                after = "idle"
            elif phase == "idle" and g and not e:
                after = "ready"
            elif phase in ("ready", "live") and g and e:
                after = "live"
            else:
                after = "denied"
            out = copy(b)  # step replaces the state mappings
            pair = out.step(g, e, veto, expire=i == 5, **options)
            start = phase == "ready" and after == "live"
            stop = phase == "live" and after != "live"
            counts["transitions"] += 1
            counts["overlap"] += sum(ports) > 1
            counts["starts"] += start
            counts["fresh"] += start and used
            counts["expired"] += i == 5
            counts["retry"] += phase == "denied" and g and e and i == 1 and not veto
            want = str(int(e)) + str(int(after == "live"))
            trace = path + (labels[i],)
            if (pair, out.triggers - b.triggers) != (want, int(start)):
                errors.append(
                    {
                        "path": trace,
                        "pair": pair,
                        "wanted": want,
                        "extra_starts": out.triggers - b.triggers - int(start),
                    }
                )
            else:
                queue.append((out, new, after, used or stop, trace))
    return dict(states=len(checked), **counts, violations=errors)


def limits(pins):
    def active(**kw):
        b = Board(pins)
        b.step(0, 0, **kw)
        b.step(1, 0, **kw)
        assert b.step(1, 1, **kw) == "11" and b.triggers == 1
        return b

    out = {}
    for k, opts in [
        ("logic_only", {"open_loss": True}),
        ("comparator_only", {"force_low": "U11.10"}),
        ("both_blind", {"force_low": "U11.10", "open_loss": True}),
    ]:
        b = active(**opts)
        b.step(1, 0, **opts)
        out[k] = b.step(1, 1, **opts)
        assert b.triggers == 1
    b = active()
    assert b.step(1, 1, local_en=False) == "00"
    out["pickup_sees_drop"] = b.step(1, 1)
    b = active()
    b.step(1, 0)
    b.step(1, 1)
    b.logic[pins["U11.10"]] = False
    b.logic[pins["U11.4"]] = True
    out["lost_nor_memory"] = b.step(1, 1)
    b = active()
    assert b.step(1, 1, expire=True) == "10"
    b.timer_clear = False  # timer input alone forgot the previous high
    out["timer_reset"] = b.step(1, 1)
    assert b.triggers == 2
    b = active(open_clamp=True)
    out["clamp_open_port"] = b.step(1, 1, "usb", open_clamp=True)
    for name, e in [("accept_glitch_after_drop", 0), ("accept_glitch_active", 1)]:
        b = active()
        b.step(1, e)
        b.step(1, e, force_low="U8.13")
        b.step(1, e)
        b.step(1, 0)
        out[name] = b.step(1, 1)
    return out


def corners(pins):
    validate(pins)
    r = {row["ref"]: row["rating"] for row in rows(HERE / "parts.csv")}
    assert r["R22"] == r["R23"] == "100 kΩ ±1%"
    assert r["RN1"] == r["RN5"] == "4 × 10 kΩ ±1% isolated"
    # Engineering screen: independent 1% endpoints, trial rail ±5%,
    # low ≤0.4 V, high ≥rail−0.4 V, combined comparator allowance ±10 mV.
    minimum = []
    quiet = []
    required = []
    floating = []
    for rail, err in product((3.135, 3.465), (-0.01, 0.01)):
        for a, b, c, d, e in product((0.99, 1.01), repeat=5):
            ref = rail * e / (c + d + e) + err
            minimum.append(ref - 0.4)
            quiet.append((rail - 0.4) * min(a, b) / (a + b) - ref)
            required.append(ref * (a + b) / b)  # spent_n at zero; a=R22, b=R23
            # Assumes both RN1 pulls intact and high impedance EN source.
            floating.append(rail * 5.05 / (100 * (a + b) + 5.05))
    return {
        "cases": len(quiet),
        "min_loss_margin_mV": round(1000 * min(minimum), 4),
        "min_quiet_margin_mV": round(1000 * min(quiet), 4),
        "minimum_full_en_V": round(max(required), 6),
        "open_drive_en_V": round(max(floating), 6),
    }


def transients(pins, step_ns=1):
    """Divider and assumed sink response only; no maker model or timing guarantee."""
    validate(pins)
    sp = load_base().sp.Spice()
    results = []
    for cap, width in product((3, 10, 30), (5, 50, 200, 500, 1000, 2000, 5000, 10000)):
        duration = width + 6000
        # Hold spent_n low. Isolate analog sensitivity: no flip-flop release
        # feedback, no guaranteed delay, C20 initially charged to 3.3 V.
        deck = f"""rearm-02 comparator-only pulse screen
Vrail v33 0 3.3
Ven en 0 PULSE(3.3 0 2u 1n 1n {width}n 50u)
Vspent spent_n 0 0
R22 en loss 100k
R23 spent_n loss 100k
Cs loss 0 {cap}p
Ra v33 two 10k
Rb two third 10k
Rc third 0 10k
Bv target 0 v={{1.65*(1+tanh((v(third)-v(loss))/.01))}}
Rlag target lag 1k
Clag lag 0 866p
.model sink sw(ron=40 roff=1e12 vt=1.65 vh=.01)
Ssink clear 0 lag 0 sink
R18 v33 clear 10k
R19 clear waitcap 2550
C20 waitcap 0 1u
Cc clear 0 10p
.options method=gear maxord=1 reltol=1e-5
.tran 2n {duration}n 0 {step_ns}n
.end"""
        sp.run(deck)
        t = sp.vector("time")
        sense = sp.vector("loss")
        clear = sp.vector("clear")
        assert len(t) == len(sense) == len(clear) and abs(t[-1] * 1e9 - duration) < 0.01
        results.append(
            {
                "load_pF": cap,
                "pulse_ns": width,
                "initial_V": round(sense[0], 6),
                "min_loss_V": round(min(sense), 6),
                "min_clear_V": round(min(clear), 6),
                "return_V": round(clear[-1], 6),
            }
        )
    return results


def screens():
    pins = export(HERE)
    data = {
        "01_feedback": explore(export(PREV), "U11.10"),
        "02": explore(pins),
        "02_feedback": explore(pins, "U11.10"),
        "02_no_drain": explore(pins, "U10.13-open"),
        "controls": limits(pins),
        "corners": corners(pins),
    }
    return {
        "closure.json": json.dumps(data, indent=2) + "\n",
        "pulses.csv": serialize(transients(pins)),
    }


if __name__ == "__main__":
    for name, text in screens().items():
        if sys.argv[1:] == ["--stdout", name]:
            print(text, end="")
        elif not sys.argv[1:]:
            if (HERE / name).read_text() != text:
                raise ValueError("stale challenge: " + name)
            print(name, "agrees")
