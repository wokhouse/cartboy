"""Numerical screens for the static component and wiring contract. No target I/O."""

from itertools import product
from math import ceil, floor


def inputs(n, m):
    assert m["RN13"] == "4D03WGF1003T5E" and m["RN11"] == "YC164-FR-075K1L"
    assert m["RN5"] == "TC164-FR-0710KL" and m["R16"] == "0603WAF1002T5E"
    assert m["U18"] == "TPS3808G33DBVR" and n["U17"] == [
        "supply_ok",
        "cc1",
        "cc1_adc",
        "supply_ok",
        "cc2",
        "cc2_adc",
        "0",
        "pack_adc",
        "bat_s",
        "supply_ok",
        "bus_adc",
        "usb_s",
        "supply_ok",
        "v33",
    ]
    # Static sensitivity. IPOFF is tested at VD=0. No guarantee during a partial supply.
    vmin, vmax = 3.267, 3.333
    bleed = 101000
    r_on = 4.5
    leakage = (
        2.05e-6  # WCH + TMUX on; comparator bias and drift still require measurement
    )
    bounds = []
    ratios = []
    raw = []
    for ua, tol, r5, r3, err in [
        (80, 0.2, 56000, 36000, 0.20),
        (180, 0.08, 22000, 12000, 0.05),
        (330, 0.08, 10000, 4700, 0.05),
    ]:
        codes = []
        for sign, rd, rb, rs, offset, il, rail in product(
            (-1, 1),
            (5049, 5151),
            (99000, 101000),
            (0, r_on),
            (0, 0.25),
            (-leakage, leakage),
            (vmin, vmax),
        ):
            # Solve raw and post-switch nodes separately; positive il leaves the ADC node.
            for src, rp in [
                (ua * 1e-6 * (1 + tol * sign), None),
                (4.75 if sign < 0 else 5.5, r5 * (1 - sign * err)),
                (3.3 * (1 + sign * 0.05), r3 * (1 - sign * err)),
            ]:
                supply = (src - offset) / rp if rp else src
                v = (supply - il * rb / (rs + rb)) / (
                    1 / rd + 1 / (rs + rb) + (1 / rp if rp else 0)
                )
                adc = (v - il * rs) * rb / (rs + rb)
                raw.append(adc)
                ratios.append(v / (v / rd + adc / rb + il))
                codes.append(adc * 4095 / rail)
        bounds.append([floor(min(codes)) - 24, ceil(max(codes)) + 24])
    # Separate off-state load; plus loaded half-rail ratios, before ADC offset.
    ratios.extend(
        1 / (1 / rd + il / v)
        for rd, il, v in product((5049, 5151), (-2e-6, 2e-6), (0.25, 2.5))
    )
    scales = []
    for a, b, r, rs in product(
        (9900, 10100), (9900, 10100), (99000, 101000), (0, r_on)
    ):
        scales.append(r / (r + rs + a * b / (a + b)) * b / (a + b))
    return dict(
        off_V=bleed * 2e-6,
        release_margin_V=vmin - 3.07 * 1.015 * 1.025,
        effective_rd_ohm=[min(ratios), max(ratios)],
        cc_code=bounds,
        on_R_ohm=5151 + r_on,
        adc_max_V=max(max(raw), 5.5 * max(scales) + leakage * (5050 + r_on)),
        divider=[min(scales), max(scales)],
    )


def levels(n, m):
    assert m["U1"] == "TPS62826DMQR" and m["U2"] == "SN74LVC2G66DCTR"
    assert m["R4"] == "RT0603BRD072K55L" and m["C4"] == "GRM1885C1H472JA01D"
    assert m["R1"] == "RT0603BRD076K81L" and m["R2"] == m["R3"] == "RT0603BRD071K78L"
    assert m["C2"] == m["C3"] == "CL21A106KAYNNNE" and m["L1"] == "TFM201610ALC-R47MTAA"
    assert n["U2"] == "top mid b 0 mid fb a v33".split() and n["R4"] == ["fb", "0"]
    assert n["RN1"] == "want window a b v33 v33 0 0".split()
    assert (
        n["C4"] == ["out", "fb"]
        and n["R1"] + n["R2"] + n["R3"] == "out top top mid mid fb".split()
    )
    # Eq.5: Cff*Rlower=12us independent of the code. 3 V Ron and 1uA per switch
    # leakage sensitivity. Rated load fitted to wire pads; assumed 20mOhm leads.
    rows = []
    for mask in range(4):
        volts = []
        e = []
        peak = []
        for sign, fb, ron, sink, lo, cap in product(
            (-0.001, 0.001),
            (0.594, 0.606),
            (0, 20),
            (-2.05e-6, 2.05e-6),
            (0.999, 1.001),
            (0.95, 1.05),
        ):
            upper = 6810 * (1 + sign)
            for bit in [1, 2]:
                step = 1780 * (1 + sign)
                upper += step * ron / (step + ron) if mask & bit else step
            lower = 2550 * lo
            v = fb + upper * (fb / lower + sink)
            volts.append(v)
            e.append(100 * abs(4.7e-9 * cap * lower / 12e-6 - 1))
            # Application eq.6 at typical 2.2 MHz only. Include permanent feedback and bleed.
            peak.append(
                v / 1.3 + 0.004 + v * (1 - v / 4.2) / (2 * 0.47e-6 * 0.70 * 2.2e6)
            )
        rows.append(
            {
                "mask": mask,
                "min_V": min(volts),
                "max_V": max(volts),
                "socket_min_V": min(volts) * 1.3 / (1.3 + 0.020 + 0.0606),
                "error_pct": max(e),
                "peak_A": max(peak),
            }
        )
    return rows
