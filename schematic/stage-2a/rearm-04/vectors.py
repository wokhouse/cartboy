"""Freeze numbered outputs *after* a real draw. No delay or proof feedback.

U9 has one command output; count it once as a package. "held" is removal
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


def sweep(pins):
    sample = Board(pins)
    assert sample.step(0, 0) == "00"
    assert sample.step(1, 0) == "00"
    assert (sample.step(1, 1), sample.triggers) == ("11", 1)
    points = []
    for scope, drive in vectors():
        for port in ("cc1", "cc2", "usb", ""):
            # Board.step replaces, not mutates, its two dictionaries.
            b = copy(sample)
            row = {
                "scope": scope,
                "pins": " ".join(drive),
                "value": "".join(map(str, drive.values())),
                "stop": port or "release",
            }
            for tag, g, w, signal, stuck in [
                ("failed", 1, 1, "", drive),
                ("cut", bool(port), 1, port, drive),
                ("held", 1, 1, "", drive),
                ("restored", 1, 1, "", None),
                ("drop", 1, 0, "", None),
                ("retry", 1, 1, "", None),
                ("idle", 0, 0, "", None),
                ("pressure", 1, 0, "", None),
                ("fresh", 1, 1, "", None),
            ]:
                row[tag] = b.step(g, w, signal, drive=stuck)
                row[tag + "_starts"] = b.triggers
            points.append(row)
    return points


if __name__ == "__main__":
    data = sweep(export(HERE))
    encoded = serialize(data)
    if sys.argv[1:] == ["--stdout"]:
        print(encoded, end="")
    elif sys.argv[1:] or (HERE / "vectors.csv").read_text() != encoded:
        raise SystemExit("unexpected arguments or stale vectors")
    else:
        print(len(data), "pin/package stop and recovery histories")
