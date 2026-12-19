"""Regenerate only 08 desk evidence. Regression success does not discharge open risks."""

import argparse
import json
import math
from itertools import product

import model as m
from budget import OLD, publish, read, table


def ntc(temp):
    return 10000 * math.exp(3435 * (1 / (273.15 + temp) - 1 / 298.15))


def screens():
    v = m.V
    (previous,) = [
        r
        for r in read(OLD / "charge.csv")
        if r["voc"] == "3.6"
        and r["trial"] == "shared-hot-miss-active"
        and r["event"] == "hot"
    ]
    inputs = []
    false_matches = false_refusals = 0
    for level, r in product(m.sim.m.BITS, m.sim.m.LOADS):
        pt = m.socket("11", level, r)
        for rail, scale, offset, zero in product(
            (3.267, 3.333), (0.99, 1.01), (-24, 24), (-24, 24)
        ):
            for expected in m.sim.m.BITS:
                observed = m.observe(
                    pt,
                    expected,
                    rail=rail,
                    scale=scale,
                    offset=offset,
                    shunt_offset=zero,
                )
                inputs.append(observed)
                false_matches += level != expected and observed == "match"
                false_refusals += level == expected and observed != "match"
    trips = []
    for a, b, c, d, e in product((-1, 1), repeat=5):
        top = m.ohm("RN9") * (1 + 0.01 * a)
        bottom = m.ohm("R14") * (1 + 0.001 * b)
        trips.append(
            (v * (1 + 0.01 * c) * bottom / (top + bottom) + 0.003 * d)
            / (m.ohm("R32") * (1 + 0.01 * e))
        )
    # Opposed corners of TS, fixed beta. Not pack/ambient lag or guaranteed offset.
    hot_ts = (39.5 + 2 + 2) * 1e-6 * ntc(45) * 1.01
    hot_b_min = 3.267 * 9900 / (9900 + 1.01 * m.ohm("R13")) - 0.003
    hot_a_min = 3.267 * 9900 / (9900 + 1.01 * (100000 + 30000)) - 0.003
    cold_max = 3.333 * 20200 / (20200 + 120000 * 0.99) + 0.003
    cold_ts = (36.5 - 2 - 2) * 1e-6 * ntc(10) * 0.99
    # Before feed, only PB9 drives TS. The 2.9 V case tests sensitivity,
    # not a prediction at this load (CH32X035 V2.3, table 3-14 at 6 mA).
    warm = round(ntc(30))
    prime = m.ohm("RN9")
    upper = m.ohm("R13")
    lower = m.ohm("RN10")
    nominal = v * warm / (warm + prime) - v * lower / (upper + lower)
    stress = 2.9 * warm / (warm + 1.01 * prime)
    stress -= v * (1.01 * lower) / (0.99 * upper + 1.01 * lower)
    rc = m.ohm("R38") * 10e-6

    def duration(fraction):
        return rc * math.log(3 * (1 - fraction))

    vmax = m.sim.m.bus("high", "max")
    return dict(
        previous_hot_A=float(previous["cell_A"]),
        warm_nominal_mV=1000 * nominal,
        warm_stress_mV=1000 * stress,
        hot_feed_margin_mV=(hot_b_min - hot_ts) * 1000,
        hot_CE_margin_mV=(hot_a_min - hot_ts) * 1000,
        cold_CE_margin_mV=(cold_ts - cold_max) * 1000,
        admit_C=[
            n
            for n in range(10, 46)
            if (q := m.admit(ntc(n))) is not None and q["cell_A"] < 0
        ],
        earliest_charge_fault_A=m.thermal("CE-ground", 18410)["overlap"]["cell_A"],
        trip_low_A=min(trips),
        trip_high_A=max(trips),
        trip_typ_A=m.TRIP / m.ohm("R32"),
        timer_full_s=duration(0),
        timer_half_s=duration(0.5),
        timer_5uF_s=duration(0) / 2,
        reset_tau_ms=1e3 * 10e-6 / (1 / m.ohm("R38") + 1 / m.ohm("RN8")),
        bank_peak_A=vmax / 0.070,
        bank_uJ=0.5 * 20e-6 * vmax * vmax * 1e6,
        bank_I2t_A2s=20e-6 * vmax * vmax / (2 * 0.070),
        min_low_corner_V=m.sim.m.load(m.sim.m.bus("low", "min"), 1.3, 0.07).volts,
        adc_cases=len(inputs),
        false_level_adc_cases=false_matches,
        false_refusals=false_refusals,
        guarded_adc={k: [m.cutoff(k, False), m.cutoff(k, True)] for k in m.sim.m.BITS},
    )


def traces():
    stops = []
    for trial, event in [
        ("CC1", dict(cc1=0.42)),
        ("CC2", dict(cc2=0.42)),
        ("VBUS", dict(usb=5)),
        ("deadline", dict(age=2.4)),
        ("overcurrent", dict(amps=3)),
        ("release", dict(gate=False)),
        ("withdraw", dict(want=False)),
        ("lost-pulse", dict(want=False, miss_loss=True)),
        ("kill-first", dict(kill=True)),
    ]:
        g = m.Guard()
        for label, action in [
            ("idle", dict(gate=False, want=False)),
            ("pressure", dict(want=False)),
            ("first", {}),
            ("stop", event),
            ("restore", {}),
            ("rest", dict(gate=False, want=False, kill=True)),
            ("arm", dict(gate=False, want=False)),
            ("fresh-pressure", dict(want=False)),
            ("fresh", {}),
        ]:
            pair = g.edge(**{"gate": True, "want": True, **action})
            point = m.socket(pair, "low")
            stops.append(
                dict(
                    trial=trial,
                    event=label,
                    pair=pair,
                    starts=g.starts,
                    out_V=round(point["out"], 6),
                    tip_V=round(point["load_V"], 6),
                )
            )
    return stops


def reports():
    def flatten(name, points):
        return (
            [dict(event=k, **v) for k, v in points.items()]
            if name is None
            else [
                dict(trial=name, event=k, **{n: round(x, 9) for n, x in v.items()})
                for k, v in points.items()
            ]
        )

    charge = []
    for fault, r in [
        ("none", 4700),
        ("U12.13", 4700),
        ("U10.13", 4700),
        ("feed-weld", 4700),
        ("CE-ground", 4700),
        *product(("U12.14", "CE-ground", "none"), (18410, 15000, round(ntc(5)))),
        ("none", 1),
        ("none", 1e9),
        ("prime-stuck", 4700),
    ]:
        key = f"{fault}/{r}"
        if fault != "prime-stuck":
            charge += flatten("held/" + key, m.thermal(fault, r))
        charge += flatten("sampled/" + key, m.supervised(fault, r))
    charge += flatten("low-pack/none/4700", m.thermal("none", 4700, 2.75))
    loads = [
        dict(
            level=k, ohms=r, **{n: round(x, 8) for n, x in m.socket("11", k, r).items()}
        )
        for k, r in product(m.sim.m.BITS, m.sim.m.LOADS)
    ]
    return {
        "charge.csv": table(charge),
        "load.csv": table(loads),
        "stops.csv": table(traces()),
        "ux.csv": table(flatten(None, m.experience())),
        "screens.json": json.dumps(screens(), sort_keys=True, indent=2) + "\n",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    files = reports()
    publish(files, parser.parse_args().write)
    print(files["screens.json"])
