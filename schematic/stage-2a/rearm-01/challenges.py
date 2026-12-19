"""Bounded questions about the command circuit, not switch or energy tests."""

import json
import sys
from collections import Counter, deque
from copy import copy

from check import HERE, OLD, validate
from dc import load_base, serialize
from edges import NOR, Board, export


def changes(gate, en, port, phase):
    # One settled input transition per step. These are distinct causes, not
    # all combinations of simultaneous edges or comparator dynamics.
    yield "pressure", not gate, en, port
    yield "enable", gate, not en, port
    for name in ("",) if port else ("cc1", "cc2", "usb"):
        yield name or "detach", gate, en, name
    if phase == "live":
        yield "timeout", gate, en, port


def explore(pins):
    b = Board(pins)
    b.step(0, 0)
    todo: deque[tuple[Board, bool, bool, str, str, bool, tuple[str, ...]]] = deque(
        [(b, False, False, "", "idle", False, ())]
    )
    seen = set()
    count = Counter()
    violations = []
    while todo:
        prev, g0, e0, p0, phase, has_stopped, history = todo.popleft()
        key = (
            prev.q,
            prev.clock,
            tuple(prev.logic.items()),
            prev.timer_clear,
            prev.window,
            g0,
            e0,
            p0,
            phase,
            has_stopped,
        )
        if key in seen:
            continue
        seen.add(key)
        for event, g, en, port in changes(g0, e0, p0, phase):
            # Specification from external history only. Idle means both low
            # outside the veto; no way to queue a press or to reload on EN.
            after = phase
            if port or event == "timeout":
                after = "denied"
            elif not g and not en:
                after = "idle"
            elif phase == "idle" and g and not en:
                after = "ready"
            elif phase == "ready" and g and en:
                after = "live"
            elif phase != "live" or not g or not en:
                after = "denied"
            step = copy(
                prev
            )  # Board.step replaces its state dictionaries, not in-place.
            pair = step.step(g, en, port, expire=event == "timeout")
            start = phase == "ready" and after == "live"
            stop = phase == "live" and after != "live"
            target = f"{int(en)}{int(after == 'live')}"
            count["transitions"] += 1
            count["starts"] += start
            count["expiry"] += event == "timeout"
            count["stop"] += stop
            count["fresh_after_stop"] += start and has_stopped
            count["retry"] += phase == "denied" and g and not e0 and en and not port
            path = (*history, event)
            if pair != target or step.triggers - prev.triggers != int(start):
                violations.append(
                    {
                        "path": path,
                        "actual": pair,
                        "wanted": target,
                        "extra_grants": step.triggers - prev.triggers - int(start),
                    }
                )
                continue  # count first divergences, never assume recovery beyond them
            todo.append((step, g, en, port, after, has_stopped or stop, path))
    return {**count, "states": len(seen), "violations": violations}


def loss(pins):
    """Sensitivity controls: not predictions of a particular voltage sag."""

    def active():
        b = Board(pins)
        b.step(0, 0)
        b.step(1, 0)
        assert b.step(1, 1) == "11"
        return b

    b = active()
    assert b.step(1, 1, "usb") == "10"
    b.step(1, 0)
    coherent = b.step(1, 1)
    b = active()
    assert b.step(1, 0) == "00" and b.step(1, 1) == "10"
    # Alternative stable state of the same cross-coupled pair. No GATE or EN
    # edge, U8 still spent. Do not equate a restored rail with a proper clear.
    b.logic[pins["U11.10"]] = False
    b.logic[pins["U11.4"]] = True
    lost = b.step(1, 1)
    assert b.triggers == 2
    b = active()
    assert b.step(1, 1, expire=True) == "10"
    # Only the timer receiver sees CLR low then high. This is not a
    # connected-board claim about threshold crossings or actual reset state.
    b.timer_clear = False
    false_edge = b.step(1, 1)
    assert b.triggers == 2
    return {
        "coherent_clear": coherent,
        "lost_stop_bit": lost,
        "false_timer_edge": false_edge,
    }


def pulse_deck(pins, pole, width):
    """Illustrative closed-loop gate load. Neither a TI macro nor a time bound."""

    def node(pin):
        return pins[pin].removeprefix("/")

    def voltage(pin):
        n = node(pin)
        return f"v({n})" if n != "0" else "0"

    end = width + 1200
    lines = [
        "rearm-01: behavioral NOR pulse sensitivity, not transistor timing",
        f"Ven {node('U3.17')} 0 PULSE(3.3 0 500n .2n .2n {width}n 10u)",
        f"Vspent {node('U8.8')} 0 PWL(0 3.3 150n 3.3 151n 0)",
        "Vrail v33 0 3.3",
    ]
    # Each NOR has a smooth inverting response at half supply, driving an
    # assumed one-pole load. No latch state is supplied by Python here.
    for i, (out, a, b) in enumerate(NOR):
        lines.extend(
            [
                f"Bn{i} n{i} 0 v={{1.65*(1-tanh((max({voltage(a)},{voltage(b)})-1.65)/.08))}}",
                f"Rg{i} n{i} {node(out)} 1k",
                f"Cg{i} {node(out)} 0 {pole}p",
            ]
        )
    return "\n".join([*lines, f".tran .5n {end}n 0 .25n", ".end"]), end


def transients(pins):
    validate(pins)
    sp = load_base().sp.Spice()
    trials = []
    for pole in (3, 8, 20):
        for width in (1, 5, 10, 20, 50, 100, 1000):
            deck, end = pulse_deck(pins, pole, width)
            sp.run(deck)
            times = sp.vector("time")
            clear = sp.vector(pins["U9.3"][1:])
            blocked = sp.vector(pins["U11.10"][1:])
            assert abs(times[-1] * 1e9 - end) < 0.001 and len(clear) == len(
                times
            ) == len(blocked)
            initial = next(i for i, t in enumerate(times) if t >= 450e-9)
            trials.append(
                {
                    "pole_ns": pole,
                    "command_low_ns": width,
                    "initial_V": round(clear[initial], 6),
                    "min_V": round(min(clear[initial:]), 6),
                    "final_V": round(clear[-1], 6),
                    "blocked_V": round(blocked[-1], 6),
                }
            )
    return trials


def screens():
    pins = export(HERE)
    results = {
        "03c": explore(export(OLD)),
        "rearm": explore(pins),
        "sensitivity": loss(pins),
    }
    return {
        "closure.json": json.dumps(results, indent=2) + "\n",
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
