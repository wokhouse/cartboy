"""C26 histories for the held 07 study. No actual charge timing is assumed.

Ideal clamps and adapter current steps drive a first-order capacitor. Each
voltage snapshot is applied to the real pin-ordered operating-point model.
The charger is assumed immediately available at the declared time origin.
Negative current means the model permits charge, not a measured first pulse.
"""

import math
import sys

from analog import Rig
from charge import Charge
from check import HERE, rows
from tables import serialize
from timing import par, require

BIAS = par(100000, 470000)
COLD = 3.3 / 7
HOT = 3.3 / 14


def segment(opened, start, gap_ms, ua):
    if not (
        math.isfinite(gap_ms)
        and gap_ms >= 0
        and HOT < start < COLD
        and 36.5 <= ua <= 39.5
    ):
        raise ValueError("bad entry conditions")
    # 1 uF. Gap after the clamp acts but before adapter bias begins.
    r = BIAS if opened else par(BIAS, 10000)
    tau_ms = 0.001 * r
    v0 = start * math.exp(-gap_ms / tau_ms)
    final = r * ua * 1e-6
    if v0 <= HOT:
        duration = 0.0
    elif final > COLD:
        duration = tau_ms * math.log((final - v0) / (final - COLD))
    else:
        duration = None
    return {"initial": v0, "final": final, "tau_ms": tau_ms, "duration_ms": duration}


def voltage(curve, t):
    return curve["final"] + (curve["initial"] - curve["final"]) * math.exp(
        -t / curve["tau_ms"]
    )


def histories(f):
    require(rows(HERE / "parts.csv"))
    out = []
    for name in ("healthy", "early-prime", "at-grant", "late-enable", "ce-short"):
        early = name == "early-prime"
        opened = name != "healthy"
        c = Charge(f, 3.6, name, "ce" if name == "ce-short" else "")
        c.event("idle", request=False)
        if early:
            # Open from the beginning. PB9 initially high for 10 ms.
            c.event(
                "pre",
                prime=True,
                ohms=1e10,
                ts_hold=3.3 * (1 - math.exp(-10 / (0.001 * (BIAS + 2551)))),
            )
        else:
            # First see a settled 25 C sensor. If it opens on the edge,
            # the capacitor voltage is continuous between the two solves.
            c.event("pre", prime=True)
        start = c.log[-1]["ts"]
        curve = segment(opened, start, 0, 38)
        trip = curve["duration_ms"]
        times = {"idle": None, "pre": None, "granted": 0.0, "recovered": None}
        resistance = 1e10 if opened else 10000
        c.event("granted", prime=True, grant=True, ohms=resistance, ts_hold=start)
        late = name == "late-enable"
        times["later"] = 10.0 if trip is None else trip + 0.01
        if not late:
            times["enabled"] = 1.0
            c.event(
                "enabled",
                grant=True,
                chg=True,
                ohms=resistance,
                ts_hold=voltage(curve, 1.0),
            )
        # Just across the threshold, before the bias changes in response.
        c.event(
            "later",
            grant=True,
            chg=not late,
            ohms=resistance,
            ts_hold=voltage(curve, times["later"]),
        )
        if late:
            # Evaluation immediately after settled veto; no additional ramp.
            times["enabled"] = times["later"]
            c.event(
                "enabled",
                grant=True,
                chg=True,
                ohms=resistance,
                ts_hold=voltage(curve, times["later"]),
            )
        c.event("recovered", grant=True, chg=True, prime=True)
        for row in c.log:
            when = times[row["event"]]
            out.append(
                {
                    "trial": name,
                    "event": row["event"],
                    "relative_ms": None if when is None else round(when, 6),
                    "crossing_ms": None if trip is None else round(trip, 6),
                    **{
                        k: row[k]
                        for k in (
                            "fault",
                            "clock_edge",
                            "enable_edge",
                            "ts",
                            "hot",
                            "cold",
                            "eligible",
                            "unused",
                            "feed",
                            "ce_ok",
                            "vinchg",
                            "ce_n",
                            "cell_A",
                        )
                    },
                }
            )
    return out


if __name__ == "__main__":
    points = histories(Rig())
    content = serialize(points)
    if sys.argv[1:] == ["--stdout"]:
        print(content, end="")
    elif sys.argv[1:] or content != (HERE / "entry.csv").read_text():
        raise SystemExit("unexpected input or stale entry comparison")
    else:
        print(len(points), "capacitor snapshots; charger latency not established")
