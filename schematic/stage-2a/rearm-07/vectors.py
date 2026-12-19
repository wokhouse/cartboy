"""Freeze numbered outputs *after* a real draw. No delay or proof feedback.

Only the two connected U9 outputs are varied; for U15 only the two load-side outputs are varied. "held" is removal
of the demand (pressure returns or port goes quiet) with want high. Repair
the fault before cycling want, then require a fresh successful draw.
"""

import sys
from copy import copy
from itertools import product

from check import HERE, export
from stop import Board, packages
from tables import serialize


def vectors():
    for outputs in packages.values():
        if len(outputs) > 1:
            for pin in outputs:
                for v in (0, 1):
                    yield "pin", {pin: v}
        for states in product((0, 1), repeat=len(outputs)):
            yield "package", dict(zip(outputs, states, strict=True))


def advance(previous, tag, g, w, signal, stuck, drive):
    """Do not silently pick a NOR winner after a forced package leaves equal NOR targets."""
    trial = copy(previous)
    try:
        pair = trial.step(g, w, signal, drive=stuck)
    except RuntimeError as error:
        p = previous.p
        if (
            str(error) != "non-settling control loop"
            or tag != "restored"
            or not {"U11.10", "U11.13"} <= drive.keys()
            or previous.logic[p["U11.10"]] != previous.logic[p["U11.13"]]
            or previous.window
            or previous.token
            or previous.q[1]
            or not (g and w)
            or signal
            or stuck
        ):
            raise
        # Both forcing inputs to the memory are low on repair. No
        # active enable, clock, token or window. Compare both stable states;
        # neither predicts actual resolution or the absence of a transient.
        for seen in (False, True):
            branch = copy(previous)
            branch.logic = {**previous.logic, p["U11.10"]: not seen, p["U11.13"]: seen}
            pair = branch.step(g, w)
            assert not branch.v[p["U11.1"]] and not branch.v[p["U9.5"]]
            assert branch.v[p["U11.13"]] == seen and branch.v[p["U11.10"]] != seen
            yield branch, "seen" if seen else "fresh", pair
    else:
        yield trial, "", pair


def sweep(pins, *, closed=False):
    sample = Board(pins)
    pre = [sample.step(g, w) for g, w in ((0, 0), (1, 0), (1, 1))]
    assert pre == ["00", "00", "11"] and sample.triggers == 1
    if closed:
        assert sample.step(1, 1, close=True) == "11" and not sample.early
    points = []
    for scope, drive in vectors():
        for port in ("cc1", "cc2", "usb", ""):
            # Board.step replaces, not mutates, its two dictionaries.
            b = copy(sample)
            row = {
                "aperture": "closed" if closed else "open",
                "scope": scope,
                "pins": " ".join(drive),
                "value": "".join(map(str, drive.values())),
                "stop": port or "release",
            }
            stages = [
                ("failed", 1, 1, "", drive),
                ("cut", bool(port), 1, port, drive),
                ("held", 1, 1, "", drive),
                ("restored", 1, 1, "", None),
                ("drop", 1, 0, "", None),
                ("retry", 1, 1, "", None),
                ("idle", 0, 0, "", None),
                ("pressure", 1, 0, "", None),
                ("fresh", 1, 1, "", None),
            ]
            prefixes = [(b, dict(row, resolution="settled"))]
            for tag, g, w, signal, stuck in stages:
                follow = []
                for previous, trace in prefixes:
                    for state, mark, result in advance(
                        previous, tag, g, w, signal, stuck, drive
                    ):
                        record = {**trace, tag: result, tag + "_starts": state.triggers}
                        if mark:
                            record["resolution"] = mark
                        follow.append((state, record))
                prefixes = follow
            points.extend(trace for _, trace in prefixes)
    return points


if __name__ == "__main__":
    p = export(HERE)
    data = sweep(p) + sweep(p, closed=True)
    encoded = serialize(data)
    if sys.argv[1:] == ["--stdout"]:
        print(encoded, end="")
    elif sys.argv[1:] or (HERE / "vectors.csv").read_text() != encoded:
        raise SystemExit("unexpected arguments or stale vectors")
    else:
        print(len(data), "pin/package stop and recovery histories")
