"""Three present selections plus the duplicate middle code. DC only."""

from itertools import product

import thermal


def levels(n, m):
    assert m["R4"] == "RT0603BRD072K67L" and m["R1"] == "RT0603BRD0710K2L"
    assert n["R1"] == ["out", "fb"] and n["R4"] == ["fb", "0"]
    assert n["RN9"] == ["a", "b", "v33", "usb", "bus_hw", "trip", "fb", "fb"]
    assert m["RN9"] == "4D03WGF1003T5E" and m["C2"] == "CL32B226KAJNNNE"
    assert n["RN10"][:2] + n["RN10"][-2:] == ["lead", "lead_s", "0", "lead_s"]
    assert n["R22"] == ["out", "lead"] and n["R32"] == ["rsock", "0"]
    assert m["R22"] == m["R32"] == "LR2512-22R030F4"
    rail = (3.267, 3.333)
    levels = []
    rcs = []
    peak = []
    # Both MCU pins driven (high/high, high/low, low/low), never floating during regulation.
    for a, b in ((1, 1), (1, 0), (0, 0)):
        states = []
        for v, fb, r1, r4, ra, rb, da, db, leak in product(
            rail,
            (0.594, 0.606),
            (0.999, 1.001),
            (0.999, 1.001),
            (0.99, 1.01),
            (0.99, 1.01),
            (0, 0.1),
            (0, 0.1),
            (-0.05e-6, 0.05e-6),
        ):
            va, vb = (v - da if a else da), (v - db if b else db)
            g = 1 / (2670 * r4) + 1 / (1e5 * ra) + 1 / (1e5 * rb)
            out = fb + 10200 * r1 * (fb * g - va / (1e5 * ra) - vb / (1e5 * rb) + leak)
            states.append(out)
            peak.append(
                out / 1.3 + 0.004 + out * (1 - out / 4.2) / (2 * 0.47e-6 * 0.70 * 2.2e6)
            )
            rcs.extend(4.7e-9 * c / g * 1e6 for c in (0.95, 1.05))
        levels.append([min(states), max(states)])
    z = {
        "drive_V": levels,
        "effective_RC_us": [min(rcs), max(rcs)],
        "peak_at_typ_freq_A": max(peak),
        "max_resistive_A": max(max(x) for x in levels) / 1.3,
    }
    z["illustrative_load_V"] = [
        [a * 1.3 / (1.3 + 0.0606 + 0.020), b * 1.3 / (1.3 + 0.0594 + 0.020)]
        for a, b in levels
    ]
    return z


def dc(n):

    def r(ref, ohms, j=None):
        a, b = n[ref] if j is None else (n[ref][j - 1], n[ref][-j])
        return f"{ref}_{j or 0} {a} {b} {ohms}"

    def op(lines, names):
        x = thermal.old.engine().run(
            "feature 13 settled test\n" + "\n".join(lines) + "\n.op\n.end"
        )
        return [x.vector(key)[0] for key in names.split()]

    def drive(a, b):
        # This amplifier assumes a valid, already running regulator with enough input headroom.
        deck = [
            f"Va a 0 {3.3 * a}",
            f"Vb b 0 {3.3 * b}",
            "Vtarget ref 0 .6",
            "Ereg out 0 ref fb 1e6",
            r("R1", 10200),
            r("R4", 2670),
            r("RN9", 1e5, 1),
            r("RN9", 1e5, 2),
            r("R18", 1000),
            "Vdd v33 0 3.3",
            r("R19", 10000),
            r("RN15", 1e5, 2),
            r("R22", 0.03),
            r("R32", 0.03),
            "Rwire lead tip 0.02",
            "Rinert tip rsock 1.3",
            r("RN10", 10000, 1),
            r("RN10", 10000, 2),
        ]
        out, tip, ret, fb = op(deck, "out tip rsock fb")
        assert (
            abs(fb - 0.6) < 1e-5
            and abs(out - (0.6 + 10200 * (0.6 / 2670 + (1.2 - 3.3 * (a + b)) / 100000)))
            < 1e-4
        )
        return {
            "code": f"{a}{b}",
            "out_V": round(out, 6),
            "load_V": round(tip - ret, 6),
            "shunt_V": round(ret, 6),
        }

    return [drive(a, b) for a, b in ((1, 1), (1, 0), (0, 0))]
