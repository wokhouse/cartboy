"""One-parameter necessary bounds for the 05b TS divider. Not a qualification.

Hold R26 and RN6 nominal values fixed with the timing.py tolerance screen.
A cold veto must be on the high side and a hot veto on the low side.
Preflight must admit the 25 C reference at every tested corner. Test a
sustained dual bias separately, not as an inevitable startup sequence.
"""

import json
import math
from itertools import product

from charge import ntc
from check import HERE, rows
from timing import ladder


def bounds(hot, cold, drive, bias, scale, tolerance):
    def ohms(temp, limit, current=0):
        sink = limit / (ntc(temp) * scale) - current
        if sink <= 0 or drive <= limit:
            raise ValueError("outside positive-resistance regime")
        return (drive - limit) / (sink * tolerance)

    return {
        "prime_hot_min": ohms(45, hot),
        "prime_cold_max": ohms(10, cold),
        "allow25_min": ohms(25, cold),
        "allow25_max": ohms(25, hot),
        "overlap_hot_min": ohms(45, hot, bias),
    }


def screen():
    codes = {r["ref"]: r["code"] for r in rows(HERE / "parts.csv")}
    if (
        any(codes[k] != "C25803" for k in ("R26", "R27"))
        or codes["RN6"] != "C874126"
        or codes["C26"] != "C15849"
    ):
        raise ValueError("stale divider inputs")
    base = bounds(*ladder(), 3.3, 38e-6, 1, 1)
    worst = {}
    # At fixed 100k nominal R27, compute the latest open-lead exit
    # from zero after the voltage exceeds the upper comparator threshold.
    for count, s in enumerate(product((-1, 1), repeat=12), 1):
        resistors = [
            (1 + 0.01 * s[i]) * (100000 if i == 0 else 10000) for i in range(5)
        ]
        hot, cold = ladder(resistors, (s[5] * 0.003, s[6] * 0.003))
        drive = 3.1 + s[7] * 0.2
        factor = 1 + s[8] * 0.01
        result = bounds(
            hot, cold, drive, (38 + s[9] * 1.5) * 1e-6, 1 + s[11] * 0.01, factor
        )
        for key, value in result.items():
            select = max if key.endswith("_min") else min
            worst[key] = select(value, worst.get(key, value))
        delay = -100 * factor * (1 + s[10] * 0.10) * math.log1p(-cold / drive)
        worst["exit_ms"] = max(worst.get("exit_ms", 0), delay)
    low = max(worst["prime_hot_min"], worst["allow25_min"])
    high = min(worst["prime_cold_max"], worst["allow25_max"])
    if not low < high < worst["overlap_hot_min"]:
        raise ValueError("reevaluate decision")
    return {
        "nominal_ohm": base,
        "corners": count,
        "screen": worst,
        "prime_only_nominal_ohm": [low, high],
        "joint_feasible": False,
        "decision": "HOLD",
    }


def report():
    return json.dumps(screen(), indent=2, allow_nan=False) + "\n"


if __name__ == "__main__":
    if report() != (HERE / "preflight.json").read_text():
        raise ValueError("stale preflight screen")
    print("no single R27 meets preflight and sustained overlap requirements")
