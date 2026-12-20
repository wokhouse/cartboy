"""Thermal window and retained grants. Edges separated by settled ngspice .op points.
Not a transient model or a bound on the time to stop charging.
"""

import sys
from functools import cache
from itertools import product
from pathlib import Path

OLD = Path(__file__).resolve().parents[1] / "lean-08"
sys.path.insert(0, str(OLD))
try:
    import model as old
finally:
    sys.path.pop(0)
if Path(old.__file__).resolve().parent != OLD:
    raise ImportError(old.__file__)

FAULTS = (
    "none",
    "CE-ground",
    "U12.14",
    "U15.2",
    "feed-weld",
    "sense-bridge",
    "U12.13",
    "U10.13",
)
SINKS = {"U10.13": 10, "U12.13": 10, "U12.14": 8, "U15.2": 4, "U15.13": 10}


def contract(n, m):
    if not __debug__:
        raise RuntimeError("assertions required")
    for ref in ("RN4", "RN5", "RN6", "RN7", "RN8", "RN10", "RN12", "RN14"):
        assert m[ref] == "TC164-FR-0710KL"
    assert m["R13"] == m["R15"] == "0603WAF3321T5E" and m["R17"] == "RT0603BRD072K55L"
    assert n["RN6"] == [
        "v33",
        "high_a",
        "hot",
        "chg_arm",
        "ce_ok",
        "0",
        "cold",
        "high_a",
    ]
    assert n["RN12"] == [
        "v33",
        "high_b",
        "hot_b",
        "chg_arm",
        "feed_ok",
        "0",
        "cold_b",
        "high_b",
    ]
    assert n["RN14"][:2] + n["RN14"][6:] == ["v33", "ts", "ts_mr", "ts"]
    assert (
        n["R17"] == ["ts_mr", "0"]
        and n["U5"][5] == "ts_mr"
        and n["J2"] == ["pack", "ts", "0"]
    )
    assert n["U16"] == [
        "feed_ok",
        "v33",
        "feed_clk",
        "v33",
        "feed_q",
        "nc_fbar",
        "0",
        "nc_cbar",
        "ce_q",
        "v33",
        "ce_clk",
        "v33",
        "ce_ok",
        "v33",
    ]
    assert [n["U3"][i - 1] for i in (4, 21, 24)] == ["feed_clk", "ce_clk", "chg_arm"]
    assert n["U15"][1] == "feed_ok" and n["U12"][13] == "ce_ok"
    assert n["U14"] == ["usb", "0", "feed", "nc_slew", "vinchg", "vinchg"]
    assert m["U16"] == "SN74HCS74DYYR" and m["U14"] == "TPS22917DBVR"
    assert all(m[q] == "LM339LVDYYR" for q in ("U10", "U12", "U15"))
    assert n["R13"] == ["cold_b", "hot_b"] and n["R15"] == ["cold", "hot"]
    assert m["R11"] == "0603WAF1303T5E" and m["R12"] == "0603WAF8200T5E"
    assert n["RN8"][1:2] + n["RN8"][6:7] == ["feed_q", "feed"] and n["RN3"][3:5] == [
        "ce_q",
        "ce_gate",
    ]


def corners(n, m):
    contract(n, m)
    margins = {}
    # Both networks have the same limits. Sweep extremes separately, not statistically.
    for label, rt, side in [
        ("hot", 4850, -1),
        ("room", 10000, 0),
        ("boundary", 18410, 1),
        ("cold", 22897, 1),
    ]:
        margins[label] = 10.0
        for v, i, leak, a, b, c, x, y, z, t in product(
            (3.267, 3.333),
            (0, 36.5e-6, 39.5e-6),
            (-2.05e-6, 2.05e-6),
            (0.99, 1.01),
            (0.99, 1.01),
            (0.999, 1.001),
            (0.99, 1.01),
            (0.99, 1.01),
            (0.99, 1.01),
            (0.99, 1.01),
        ):
            s = 1e4 * b + 2550 * c
            vt = (v / (1e4 * a) + (i + leak) * 2550 * c / s) / (
                1 / (1e4 * a) + 1 / (rt * t) + 1 / s
            )
            total = 20000 * x + 3320 * y + 10000 * z
            lo = v * 10000 * z / total
            hi = v * (3320 * y + 10000 * z) / total
            margin = (
                lo - vt if side < 0 else vt - hi if side > 0 else min(vt - lo, hi - vt)
            )
            margins[label] = min(margins[label], margin - 0.003)
    return margins


def deck(n):
    def chip(k, sub):
        return "X" + k + " " + " ".join(n[k]) + " " + sub

    items = [
        ".param vopen=3.6 rsrc=.1",
        "Vrail v33 0 3.3",
        "Vport usb 0 5",
        "Vcell oc 0 {vopen}",
        "Rcell oc pack {rsrc}",
        "Rleak pack 0 7.2meg",
        ".model drain sw(ron=40 roff=1e12 vt=0)",
        chip("U5", "linear"),
        old.subckt(old.BLOCKS, "linear")
        .replace("min(.995,", "min(.450,")
        .replace(
            "100k ILIM/VSET selection and 680-ohm",
            "130k ILIM/VSET selection and 820-ohm",
        ),
        chip("Q1", "sink"),
        old.subckt(old.BLOCKS, "sink"),
    ]
    for ref, r in {
        "R11": 130000,
        "R12": 820,
        "R13": 3320,
        "R15": 3320,
        "R17": 2550,
    }.items():
        items.append(ref + " " + " ".join(n[ref]) + " " + str(r))
    for k, legs in [
        ("RN3", [4]),
        ("RN4", [1, 2, 3]),
        ("RN5", [1, 2, 3, 4]),
        ("RN6", range(1, 5)),
        ("RN7", [1, 2, 3]),
        ("RN8", [2]),
        ("RN10", [4]),
        ("RN12", range(1, 5)),
        ("RN14", [1, 2]),
    ]:
        for j in legs:
            items.append(
                f"{k}_{j} {n[k][j - 1]} {n[k][-j]} {1000 if k == 'RN3' else 10000}"
            )
    # Settled enabled ADC load. Clock pulldowns are immaterial with ideal voltage stimuli.
    return tuple(items + ["Rpa bat_s 0 100002", "Rua usb_s 0 100002"])


@cache
def point(circuit, fault, rt, arm, a, b, active):
    lines = [
        *circuit,
        f"Varm chg_arm 0 {arm * 3.3}",
        f"Vq1 feed_q 0 {a * 3.3}",
        f"Vq2 ce_q 0 {b * 3.3}",
        f"Rntc ts 0 {rt}",
        f"Rforced ce_n 0 {0.10 if fault == 'CE-ground' else 1e12}",
        f"Rfeed usb vinchg {0.08 if active else 1e12}",
        f"Rqod vinchg 0 {1e12 if active else 150}",
    ]
    q = old.op(lines, "feed_ok ce_ok feed ce_gate ts ts_mr ce_n vinchg vcell#branch")
    q["into_mA"] = 1000 * q.pop("vcell#branch")
    return q


def trace(n, m, fault, rt):
    if fault not in FAULTS:
        raise ValueError(fault)
    contract(n, m)
    assert (
        n["U3"][13] == "ts_mr"
        and n["U3"][14] == "sh_s"
        and n["RN4"][3:5] == ["rsock", "sh_s"]
    )
    lines = list(deck(n))
    if fault == "sense-bridge":
        lines.extend(
            ["Rbridge ts_mr sh_s 0.01", "Rtap sh_s rsock 10000", "Rlow rsock 0 .03"]
        )
    for k, neg in SINKS.items():
        ref, idx = k.split(".")
        if fault == k:
            continue
        p = n[ref]
        lines.append(f"S{ref}_{idx} {p[int(idx) - 1]} 0 {p[neg - 1]} {p[neg]} drain")

    def run(start):
        a = b = lastf = lastc = 0
        active = fault == "feed-weld"
        states = []
        for temp, arm, f, c in [
            (start, 0, 0, 0),
            (start, 1, 0, 0),
            (start, 1, 1, 1),
            (rt, 1, 1, 1),
            (10000, 1, 1, 1),
            (10000, 0, 0, 0),
            (10000, 1, 0, 0),
            (10000, 1, 1, 1),
        ]:
            # Feed edge precedes CE edge; record each state only after drain overrides settle.
            def settle(temp=temp, arm=arm):
                nonlocal a, b, active
                for _ in range(6):
                    q = point(tuple(lines), fault, temp, arm, a, b, active)
                    ena, enb = [q[k] > 2.4 for k in ("feed_ok", "ce_ok")]
                    assert all(q[k] < 0.3 or q[k] > 2.4 for k in ("feed_ok", "ce_ok"))
                    assert q["feed"] <= 0.35 or q["feed"] >= 1
                    new = a and ena, b and enb, q["feed"] >= 1 or fault == "feed-weld"
                    if new == (a, b, active):
                        return q, ena, enb
                    a, b, active = new
                raise ValueError("no fixed point")

            _, en, _ = settle()
            if f and not lastf:
                a = int(en)
            intermediate, _, en = settle()
            if c and not lastc:
                b = int(en)
            lastf, lastc = f, c
            q, _, _ = settle()
            states.append(
                dict(
                    q, feed_stage_mA=intermediate["into_mA"], grants=f"{int(a)}{int(b)}"
                )
            )
        return states

    return run(rt)[:5], run(10000)
