"""Paired nominal cases and a bounded sensitivity study, not battery ratings."""

import csv
import itertools
import math
from pathlib import Path


def sensor(t, r=1, b=1):
    return 10 * r * math.exp(3435 * b * (1 / (273.15 + t) - 1 / 298.15))


def case(t, drive, drop, scale=1, beta=1, rb=1, up=1, dn=1, bias=38, err=0):
    ntc = sensor(t, scale, beta)
    ratio = ntc / (ntc + 47 * rb)
    mv = round(drive * ratio) + 5 * err
    bus = round((drive + drop) * 5.1 * dn / (5.1 * dn + 100 * up)) - 3 * err
    return bus, mv, round(1024 * ratio) + 5 * err, round(bias * ntc) + 5 * err


def emit(name, items):
    with Path(name + ".txt").open("w") as f:
        for item in items:
            for side in [0, 1]:
                print(side, *item, file=f)


def corners():
    for t, (d, drop), r, b, rb, up, dn, c, e in itertools.product(
        (19, 19.5, 20, 25),
        [(4100, 300), (4100, 450), (4600, 150), (4600, 450), (5250, 150), (5250, 250)],
        *[(0.99, 1.01)] * 5,
        (36.5, 39.5),
        (-1, 1),
    ):
        yield (*case(t, d, drop, r, b, rb, up, dn, c, e), 0, 1)


with open("nominal.csv", "w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "C",
            "probe_supply_mV",
            "bus_mV",
            "TS_mV",
            "TS_count",
            "active_mV",
            "old_start",
            "target_start",
        ]
    )
    nominal = []
    for t, (d, drop) in itertools.product(
        (10, 15, 19, 19.5, 20, 25, 35, 45), [(4100, 300), (4600, 400), (5250, 250)]
    ):
        params = case(t, d, drop)
        old = int(680 <= params[1] <= 925 and 260 <= params[3] <= 580)
        want = int(t in (19, 19.5, 20, 25))
        w.writerow([t, d, *params, old, want])
        nominal.append((*params, 0, want))
    emit("basic", nominal)
    emit(
        "old",
        [
            (*p, 0, int(680 <= p[1] <= 925 and 260 <= p[3] <= 580))
            for *p, _, _ in nominal
        ],
    )
emit("corners", corners())
emit(
    "faults",
    [(*case(25, 4600, 400), i, 2 if i in (1, 2, 9) else 0) for i in range(1, 10)]
    + [
        (240, p, r, 380, 0, 0)
        for p, r in [(0, 0), (2497, 1023), (4600, 1024), (80, 180), (800, 1023)]
    ],
)
