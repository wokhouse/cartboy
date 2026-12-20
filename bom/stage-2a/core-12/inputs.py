"""Numerical screens for the static component and wiring contract. No target I/O."""

from itertools import product
from math import ceil, floor


def inputs(n, m):
    assert m["RN13"] == "4D03WGF1003T5E" and m["RN11"] == "YC164-FR-075K1L"
    assert (
        m["RN5"] == "TC164-FR-0710KL"
        and m["RN8"] == "TC164-FR-0710KL"
        and n["RN8"][1:7:5] == ["v33", "supply_ok"]
    )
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
    return {
        "off_V": bleed * 2e-6,
        "release_margin_V": vmin - 3.07 * 1.015 * 1.025,
        "effective_rd_ohm": [min(ratios), max(ratios)],
        "cc_code": bounds,
        "on_R_ohm": 5151 + r_on,
        "adc_max_V": max(max(raw), 5.5 * max(scales) + leakage * (5050 + r_on)),
        "divider": [min(scales), max(scales)],
    }
