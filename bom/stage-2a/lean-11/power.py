"""Power boundary on an inert fixture. Explicit assumptions, NOT hardware timing."""

from itertools import product
from math import log

import screen as dc


def screen(n, m):
    if not __debug__:
        raise RuntimeError("assertions required")
    assert n["U7"] == "pack pack window pack 0 nc_ct drive_in drive_in 0".split()
    assert n["U1"] == "buck_en pg fb 0 sw drive_in".split() and n["C1"] == [
        "drive_in",
        "0",
    ]
    assert n["C2"] == n["C3"] == n["R18"] == ["out", "0"] and n["C16"] == ["pack", "0"]
    assert n["L1"] == ["sw", "out"] and n["R32"] == ["rsock", "0"]
    assert (
        n["U8"]
        == "clear v33 gate v33 armed deny 0 spent_n window v33 want v33 accept v33".split()
    )
    assert (
        n["U11"]
        == "lost want spent_n permit kill lost 0 gate gate ngate ngate deny accept v33".split()
    )
    assert (
        n["U15"]
        == "clear feed_ok v33 ts cold_b ramp floor_v off_sum third third usb_s 0 feed_ok buck_en".split()
    )
    assert n["U12"][:7] == "clear clear v33 age two bus_hw trip".split()
    assert (
        n["U10"][:9] == "clear clear v33 cc1 trip cc2 trip rsock trip".split()
        and n["U10"][13] == "clear"
    )
    assert (
        n["R21"] == ["want", "buck_en"]
        and n["R19"] == ["out", "floor_v"]
        and n["R20"] == ["v33", "floor_v"]
    )
    assert n["RN14"][2:6] == ["window", "ramp", "0", "ramp"] and n["C37"] == [
        "ramp",
        "0",
    ]
    assert n["RN7"] == "v33 two third permit clear 0 third two".split()
    assert (
        n["R38"] == ["armed", "age"]
        and n["C32"] == ["age", "0"]
        and n["Q2"] == ["deny", "0", "bleed"]
    )
    assert m["R38"] == "0603WAF1003T5E" and m["R18"] == "0603WAF1001T5E"
    assert m["R19"] == m["R21"] == "0603WAF1002T5E" and m["R20"] == "0603WAF1003T5E"
    assert (
        m["C32"] == "CL32B226KAJNNNE"
        and m["C1"] == m["C16"] == "CL21A106KAYNNNE"
        and m["C37"] == "CL21A475KAQNNNE"
    )
    # Only a component envelope. Leakage, effective C, output levels and delays require tests.
    trips = []
    width = []
    blank = []
    assert n["R23"] == ["spent_n", "off_sum"] and n["R24"] == ["trip", "off_sum"]
    assert m["R23"] == m["R24"] == "0603WAF2703T5E"
    # 1/3 reference is the mid node of RN7's three-section ladder; taps at
    # comparator inputs only. Sweep the loading of both R14 and a failed-open R14.
    refs = {
        "R14_open_inhibit_V": [],
        "Q_high_inhibit_V": [],
        "normal_run_margin_V": [],
        "cc_margin_V": [],
    }
    for v, a, b, x, y, c, io, dr in product(
        (3.267, 3.333),
        (0.99, 1.01),
        (0.999, 1.001),
        (0.99, 1.01),
        (0.99, 1.01),
        (-0.01, 0.01),
        (-0.1e-6, 0.1e-6),
        (0, 0.1),
    ):
        ref = v * (1 + c) / (3 - c)
        hi = 1e5 * a
        lo = 2550 * b
        ra = 270000 * x
        rb = 270000 * y

        def taps(q, connected):
            trip = (v / hi + q / (ra + rb) + io * ra / (ra + rb)) / (
                1 / hi + 1 / (ra + rb) + (1 / lo if connected else 0)
            )
            sense = (trip * ra + q * rb + io * ra * rb) / (ra + rb)
            return trip, sense

        refs["R14_open_inhibit_V"].append(taps(dr, False)[1] - ref - 0.003)
        idle, inhibit = taps(v - dr, True)
        refs["Q_high_inhibit_V"].append(inhibit - ref - 0.003)
        refs["cc_margin_V"].append(0.25 - idle - 0.003)
        for q in (dr, v - dr):
            threshold, stop = taps(q, True)
            if q == dr:
                refs["normal_run_margin_V"].append(ref - stop - 0.003)
                trips.extend(
                    [(threshold - 0.003) / 0.0303, (threshold + 0.003) / 0.0297]
                )
    for v, j in product((3.267, 3.333), (-1, 1)):
        r = 100000 * (1 + 0.01 * j)
        c = 26.4e-6 if j == 1 else 15e-6
        drive = v - 0.1 - r * 5.1e-6 if j == 1 else v + r * 0.1e-6
        threshold = v * (2 + 0.02 * j) / (3 + 0.01 * j) + 0.003 * j
        width.append(
            r * c * log((drive - (0 if j == 1 else 0.05)) / (drive - threshold))
        )
    for v, r1, r2, a, b, c, vo, h, err, residue in product(
        (3.267, 3.333),
        (0.99, 1.01),
        (0.99, 1.01),
        (0.99, 1.01),
        (0.99, 1.01),
        (3.0e-6, 5.64e-6),
        (0, 0.04),
        (0, 0.2),
        (-0.003, 0.003),
        (0, 0.05),
    ):
        aim = (v - h) * b / (a + b)
        floor = vo + (v - vo) * r1 / (r1 + 10 * r2) + err
        blank.append(
            1000 * c * 10000 * a * b / (a + b) * log((aim - residue) / (aim - floor))
        )
    vh = max(q["max_V"] for q in dc.levels(n, m))
    off = 3.333 * 1010 / (99000 + 9900 + 1010)
    result = {
        "off_V": off,
        "timing_headroom_V": 3.267
        - 0.1
        - 101000 * 5.1e-6
        - (3.267 * 2.02 / 3.01 + 0.003),
        "reset_to_50mV_s": 10101 * 26.4e-6 * log(3.333 / (0.05 - 0.01)),
        "credited_physical_interrupt": False,
        "trip_min_A": min(trips),
        "trip_max_A": max(trips),
        "load_max_A": vh / 1.3,
        "timeout_min_s": min(width),
        "timeout_max_s": max(width),
        "blank_min_ms": min(blank),
        "blank_max_ms": max(blank),
        "tail_to_50mV_ms": 1000 * 1010 * 24e-6 * log((vh - off) / (0.05 - off)),
        "uJ_output": 0.5 * 24 * vh**2,
        "uJ_input": 0.5 * 12 * 4.2**2,
        "uJ_inductor_at_6A": 0.5 * 0.47 * 1.2 * 6**2,
        "restarts": 0,
        "positive": 0,
    }
    result.update({key: min(vals) for key, vals in refs.items()})
    # Each stimulus enters a different real comparator input or the release chain.
    for event in ["gate", "cc1", "cc2", "bus_hw", "rsock", "age", "floor_v"]:
        a = b = g = w = False

        def edge(gate, want, trip=False):
            nonlocal a, b, g, w
            levels = {
                "cc1": 0,
                "cc2": 0,
                "trip": 0.082,
                "rsock": 0.06,
                "age": 0,
                "two": 2.2,
                "bus_hw": 0,
                "floor_v": 2.1,
                "ramp": 1.65,
            }
            if trip:
                if event == "gate":
                    gate = False
                else:
                    levels[event] = 0 if event == "floor_v" else 3
            veto = any(
                n[ref][out - 1] == "clear"
                and levels[n[ref][minus - 1]] >= levels[n[ref][minus]]
                for ref in ("U10", "U12", "U15")
                for out, minus in [(1, 6), (2, 4), (13, 10), (14, 8)]
            )
            if veto or (b and not want):
                a = False
            elif gate and not g:
                a = True
            if not (gate and a):
                b = False
            elif want and not w:
                b = True
            w, g = want, gate
            # U7, U1 commands respectively, after comparator and grant settle.
            complement = 0 if b else 3.3
            trip_level = (3.3 / 100000 + complement / 540000) / (
                1 / 100000 + 1 / 540000 + 1 / 2550
            )
            return b, want and (complement + trip_level) / 2 < 1.1

        assert edge(False, False) == edge(True, False) == (False, False)
        assert edge(True, True) == (True, True)
        assert edge(True, True, True) == (False, False)
        result["restarts"] += int(any(edge(True, True)))
        edge(False, False)
        edge(True, False)
        result["positive"] += int(all(edge(True, True)))
    return result


def bank(r, step, cap=24, v=3.02):
    """Isolated output bank with assumed 30 nH loop. Does NOT model continued drive."""
    from thermal import old

    if r < 0.03 or step <= 0:
        raise ValueError("invalid loop")
    sim = old.engine().run(f"""isolated loop
Cout out 0 {cap}u ic={v}
Lloop out tap 30n ic=0
Rtotal tap 0 {r}
.tran {step}n 40u 0 {step}n uic
.end""")
    t = sim.vector("time")
    i = sim.vector("lloop#branch")
    assert t[-1] >= 39.999e-6 and len(i) == len(t)
    ii = sum(
        (x * x + y * y) * (b - a) / 2
        for x, y, a, b in zip(i[:-1], i[1:], t[:-1], t[1:], strict=True)
    )
    return {
        "peak_A": max(i),
        "min_V": min(sim.vector("out")),
        "Joule_uJ": ii * r * 1e6,
        "initial_uJ": 0.5 * cap * v**2,
        "integral_A2s": ii,
    }
