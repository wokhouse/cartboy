"""Recompute electrical screens from positions.csv, which check.py pins to KiCad.
Tolerance assumptions are explicit and conditional, not fitted-component guarantees.
"""

import csv
import itertools
import json
import math
from pathlib import Path


def bounds(fun, *points):
    xs = [fun(*args) for args in itertools.product(*points)]
    return min(xs), max(xs)


def screen():
    with Path(__file__).with_name("positions.csv").open() as f:
        values = {r["ref"]: r["value"] for r in csv.DictReader(f)}

    def value(k):
        item = values[k].split("/")[0]
        scale = {"n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6}.get(item[-1])
        return float(item) if scale is None else float(item[:-1]) * scale

    def r(n, err=0.001):
        raw = value("R" + str(n))
        return raw * (1 - err), raw * (1 + err)

    def cap(n):
        raw = value("C" + str(n))
        return raw * 0.8, raw * 1.2

    # Assumed 0.5% reference and 22 mV signed comparator allowance (8 + 14).
    # Neither argument bounds dynamic lag or off-state behavior.
    ref = (2.4875, 2.5125)
    ofs = (-0.022, 0.022)
    supply = (3.267, 3.333)
    q = {}
    for k, n in [("ov_rise_V", 62), ("uv_rise_V", 60), ("pg_rise_V", 58)]:
        q[k] = bounds(
            lambda a, b, t, i: t * (1 + a / b) + a * i,
            r(n),
            r(n + 1),
            (1.183, 1.223),
            (-1e-7, 1e-7),
        )
    q["priority_rise_V"] = bounds(
        lambda a, b, t: t * (1 + a / b), r(69), r(70), (0.92, 1.08)
    )
    for k, n in [
        ("cc1_lo_V", 71),
        ("cc1_hi_V", 73),
        ("cc2_lo_V", 75),
        ("cc2_hi_V", 77),
        ("TS_lo_V", 89),
        ("TS_hi_V", 91),
        ("contact_lo_V", 118),
        ("contact_hi_V", 120),
    ]:
        q[k] = bounds(lambda a, b, t, e: t * b / (a + b) + e, r(n), r(n + 1), ref, ofs)
    for k, n in [
        ("bat_min_V", 79),
        ("bat_max_V", 81),
        ("high_min_V", 143),
        ("raw_min_V", 67),
        ("bus_min_V", 65),
    ]:
        q[k] = bounds(
            lambda a, b, t, e: (t + e) * (1 + a / b), r(n), r(n + 1), ref, ofs
        )
    for i in range(3):
        for j, side in enumerate(("lo", "hi")):
            n = 131 + 4 * i + 2 * j
            q[f"socket_{i}_{side}_V"] = bounds(
                lambda a, b, t, e, c, d: (t * b / (a + b) + e) * (1 + c / d),
                r(n),
                r(n + 1),
                ref,
                ofs,
                r(126),
                r(127),
            )
    for k, n in [("absolute_floor_fall_V", 44), ("absolute_cap_rise_V", 46)]:
        q[k] = bounds(lambda a, b, t: t * (1 + a / b), r(n), r(n + 1), (0.397, 0.403))
    for k, n, j in [
        ("common_trip_s", 147, 91),
        ("preheat_trip_s", 148, 92),
        ("settle_s", 149, 94),
    ]:
        q[k] = bounds(
            lambda a, c, b, d, v, o: -a * c * math.log(1 - d / (d + b) - o / v),
            r(n, 0.01),
            cap(j),
            r(145),
            r(146),
            supply,
            ofs,
        )
    q["arm_after_full_cap_s"] = bounds(
        lambda a, c, b, d, v, o: -a * c * math.log(d / (d + b) + o / v),
        r(147, 0.01),
        cap(91),
        r(150),
        r(151),
        supply,
        ofs,
    )
    for one, two in [
        ("R145", "R160"),
        ("R146", "R161"),
        ("R147", "R162"),
        ("R148", "R163"),
        ("C91", "C123"),
        ("C92", "C124"),
    ]:
        assert value(one) == value(two)
    q["QOD_only_at_100us_V"] = 3.3 * math.exp(-0.0001 / (225 * value("C18")))
    q["QOD_and_bleed_at_100us_V"] = 3.3 * math.exp(
        -0.0001 * (1 / 225 + 1 / value("R104")) / value("C18")
    )
    q["ILIM_A"] = bounds(
        lambda sh, rl, i, o: (rl * i - 0.0005 + o) / sh,
        r(49, 0.01),
        r(50, 0.001),
        (19.85e-6, 20.15e-6),
        (-0.00065, 0.00065),
    )

    # Assume no switch leakage and no burden from the measuring instrument.
    def contact(v, a, b, z, on, r1, r2, rg, rf):
        top = r1
        btm = 1 / (1 / r2 + 1 / (value("R114") + on))
        load = 1 / (1 / z + 1 / (top + btm) + 1 / 20000 + 1 / 118000)
        return (
            v
            * load
            / (a + b + on + load)
            * btm
            / (top + btm)
            * value("R114")
            / (value("R114") + on)
            * (1 + rf / rg)
        )

    q["cold_contact_V"] = bounds(
        contact,
        supply,
        r(110),
        r(111),
        (1.3, 1.5),
        (0, 5),
        r(112),
        r(113),
        r(117),
        r(116),
    )
    q["probe_short_A"] = supply[1] / (min(r(110)) + min(r(111)))
    q["probe_max_load_W"] = supply[1] ** 2 / (4 * (min(r(110)) + min(r(111))))
    q["probe_one_resistor_short_W"] = supply[1] ** 2 / (4 * min(r(111)))
    q["reference_static_A"] = sum(
        2.5 / (value("R" + str(i)) + value("R" + str(i + 1)))
        for i in [71, 73, 75, 77, 89, 91, 96, 118, 120, 131, 133, 135, 137, 139, 141]
    )
    for trip in ("hot", "cold"):

        def ntc(a, b, c, d, v, err, r25, trip=trip):
            y = (d if trip == "hot" else c + d) / (b + c + d) + err / v
            return 1 / (1 / 298.15 + math.log(a * y / (1 - y) / r25) / 3435) - 273.15

        q["pouch_or_air_" + trip + "_C"] = bounds(
            ntc, r(26), r(27), r(28), r(29), supply, ofs, (9900, 10100)
        )
    q["adc_fraction_ideal"] = 1 / (2 + 100000 / value("R40"))
    q["adc_settle_1pct_s"] = (
        math.log(100) * (1 / (2 / 100000 + 1 / value("R40"))) * value("C23")
    )
    return q


if __name__ == "__main__":
    print(json.dumps(screen(), indent=2))
