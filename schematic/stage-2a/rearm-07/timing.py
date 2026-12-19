"""Screen the actual networks, not a qualified time, energy or temperature limit.

Times in ms except the independent pressure ramp (s). An offset endpoint
is a sensitivity, not an LM339LV guarantee at the test rail. TI's 0.7RC
example is at 4.5 V, not an HC221 model at the board supply.
"""

import json
import math
import sys
from bisect import bisect_left
from itertools import product

from analog import reference
from charge import ntc
from check import HERE, rows


def require(parts):
    codes = {p["ref"]: p["code"] for p in parts}
    for code, group in {
        "C23178": "R20 R36 R38 R39",
        "C15850": "C2 C3 C21 C32",
        "C25803": "R13 R24 R25 R26 R27 R34 R41 R42",
        "C95204": "R31",
        "C15849": "C26 C33",
        "C1525": "C23 C31",
        "C326728": "R14 R33 R37 R40",
        "C861207": "R35",
        "C304388": "R32",
        "C874126": "RN5 RN6",
        "C133954": "U9",
        "C19269772": "U17 U10 U12",
    }.items():
        for name in group.split():
            if codes.get(name) != code:
                raise ValueError("screen requires " + name)


def par(a, b):
    return 1 / (1 / a + 1 / b)


def corners(parts=None):
    require(rows(HERE / "parts.csv") if parts is None else parts)
    result = {}
    latest = 0.0
    for n, s in enumerate(product((-1, 1), repeat=15), 1):

        def vary(i, r, tol=0.01, s=s):
            return r * (1 + tol * s[i])

        ladder = [vary(i, 1e5 if i == 0 else 1e4) for i in range(5)]
        hot, cold = (
            3.3 * sum(ladder[-i:]) / sum(ladder) + 0.003 * s[i + 4] for i in (1, 2)
        )
        bias = par(vary(8, 1e5), vary(9, 470000))
        pre = bias + vary(10, 2550, 0.001) + 1
        drive = 3.1 + 0.2 * s[11]
        clamp = 0.15 + 0.15 * s[12]
        current = (38 + 1.5 * s[13]) * 1e-6
        cap = vary(14, 1e-6, 0.10)
        latest = max(latest, -1000 * cap * pre * math.log1p(-cold / drive))
        values = {}
        for temp in (10, 25, 45):
            sensor = vary(7, ntc(temp))
            z = par(sensor, bias)
            prime = drive * sensor / (pre + sensor)
            both = prime + current * par(sensor, pre)  # fault: clamp didn't sink
            run = z * (current + clamp / bias)
            if temp == 25:
                values["room_mV"] = 1000 * min(
                    prime - hot, cold - prime, run - hot, cold - run
                )
                # Worst falling gap: ideal zero clamp, adapter not yet sourcing.
                values["gap_ms"] = 1000 * cap * z * math.log(prime / hot)
                values["clamp_missed_ms"] = (
                    1000
                    * cap
                    * par(sensor, pre)
                    * math.log((both - prime) / (both - cold))
                )
                continue
            side, limit, sign = ("cold", cold, 1) if temp == 10 else ("hot", hot, -1)
            for label, val in (("prime", prime), ("clamped", run), ("both", both)):
                values[side + "_" + label + "_mV"] = 1000 * sign * (val - limit)
        for key, v in values.items():
            result[key] = min(v, result.get(key, math.inf))
    return dict(cases=n, open_latest_ms=latest, **result)


def currents():
    low = []
    high = []
    delay = []
    for s in product((-1, 1), repeat=11):

        def vary(i, r, t=0.01, s=s):
            return r * (1 + s[i] * t)

        sh = vary(0, 0.03)
        a = vary(1, 2550, 0.001)
        b = vary(2, 1e5)
        c = vary(3, 1780, 0.001)
        d = vary(4, 2550, 0.001)
        floor = 3.3 * d / (d + vary(5, 470000)) + 0.003 * s[6]
        e = vary(7, 2550, 0.001)
        ceiling = 3.3 * e / (e + vary(8, 1e5)) + 0.003 * s[9]
        # Current enters P2. R35/R34/R33 provide a parallel load on R32.
        low.append(floor * (1 + (c + sh) / (b + a)) / sh)
        high.append(ceiling / par(sh, c + b + a))
        initial = 3.3 * (c + sh) / (a + b + c + sh)
        delay.append(
            1000 * vary(10, 1e-6, 0.10) * par(a, b + c + sh) * math.log(initial / floor)
        )
    return {
        "cases": len(low),
        "nominal_top_A": 3.3 * 2550 / 102550 / 0.03,
        "min_floor_A": min(low),
        "max_floor_A": max(low),
        "min_top_A": min(high),
        "max_top_A": max(high),
        "allow_min_ms": min(delay),
        "allow_max_ms": max(delay),
    }


def pressure(gate, threshold, r=470000, c=10e-6, initial=0):
    if initial >= threshold:
        return 0.0
    if gate <= threshold:
        return None
    return r * c * math.log((gate - initial) / (gate - threshold))


def deadlines():
    results = []
    for a, b, d, e, f, g in product((-1, 1), repeat=6):
        bottom = 2 + 0.01 * (a + b)
        threshold = 3.3 * bottom / (bottom + 1 + 0.01 * d) + 0.003 * e
        results.append(
            pressure(3.3, threshold, 470000 * (1 + 0.01 * f), 10e-6 * (1 + 0.1 * g))
        )
    return {
        "early_4V5_ms": 0.7 * 1e4 * 100e-9 * 1000,
        "main_4V5_ms": 0.7 * 470000 * 10e-6 * 1000,
        "pressure_3V3_s": [min(results), max(results)],
        "pressure_2V5_s": pressure(2.5, 2.2),
        "pressure_2V1_s": pressure(2.1, 2.2),
        "pressure_half_charged_s": pressure(3.3, 2.2, initial=1.65),
        "qualified_ms": None,
    }


def transient(step_us):
    # Isolated copies; one delayed but valid start, open from t=0,
    # then a disappearance during a settled run. Ideal current steps at P2.
    sp = reference().sp.Spice()
    deck = ["rearm-06 / passive response", "Vrail rail 0 3.3"]
    for key, trace in [
        ("ok", "PWL(0 0 .25m 0 1.25m 1.4 1.31m 1.45)"),
        ("lag", "PWL(0 0 .75m 0 1.75m 1.4 1.81m 1.45)"),
        ("none", "0"),
        ("early", "PWL(0 0 .25m 0 1m 1.45 1.001m 0 4.1m 0 4.101m 1.45)"),
        ("gap", "PWL(0 1.45 8m 1.45 8.001m 0 9.1m 0 9.101m 1.45)"),
    ]:
        deck.extend(
            [
                f"I{key} 0 r{key} {trace}",
                f"R32{key} r{key} 0 .03",
                f"R35{key} r{key} y{key} 1780",
                f"R34{key} y{key} b{key} 100k",
                f"R33{key} b{key} 0 2550",
                f"C33{key} b{key} 0 1u ic={3.3 * 101780.03 / 104330.03}",
            ]
        )
    deck.extend(
        [
            "R40 rail p 2551",
            "R27 p tsopen 100k",
            "R39 p tsopen 470k",
            "C26 tsopen 0 1u ic=0",
            "Rg1 tsdrop 0 100k",
            "Rg2 tsdrop 0 470k",
            "Rntc tsdrop 0 10k",
            "Cgap tsdrop 0 1u ic=.3473423",
            ".options method=gear maxord=1 reltol=1e-7",
            f".tran 1u 12m 0 {step_us}u uic",
            ".end",
        ]
    )
    sp.run("\n".join(deck))
    times = sp.vector("time")
    assert times[-1] >= 0.011999

    def sample(node, ms):
        seq = sp.vector(node)
        assert len(times) == len(seq) and min(seq) >= -1e-7 and max(seq) < 3.300001
        i = bisect_left(times, ms / 1000)
        a = (ms / 1000 - times[i - 1]) / (times[i] - times[i - 1])
        return seq[i - 1] + a * (seq[i] - seq[i - 1])

    return {
        "healthy_min_mV": 1e3 * min(sp.vector("yok")),
        "delayed_min_mV": 1e3 * min(sp.vector("ylag")),
        "open_1ms_mV": 1e3 * sample("ynone", 1),
        "open_5ms_mV": 1e3 * sample("ynone", 5),
        "return_2ms_mV": 1e3 * sample("yearly", 2),
        "return_4ms_mV": 1e3 * sample("yearly", 4),
        "lost_9ms_mV": 1e3 * sample("ygap", 9),
        "lost_10ms_mV": 1e3 * sample("ygap", 10),
        "ts_open_10ms_V": sample("tsopen", 10),
        "gap_4ms_V": sample("tsdrop", 4),
    }


def discharge(uf, loop):
    # Known initial voltage only. An ideal instantaneous short, no L or source.
    if loop <= 0.03 or uf <= 0:
        raise ValueError("positive loop in addition to the shunt required")
    sp = reference().sp.Spice()
    sp.run(f"""06 / stored bank only
Cbank out 0 {uf}u ic=2.1326602
Rrest out rsock {loop - 0.03}
R32 rsock 0 .030
.options method=gear maxord=1 reltol=1e-7
.tran 1n 32u 0 1n uic
.end""")
    t = [0] + sp.vector("time")
    i = [2.1326602 / loop] + [v / 0.03 for v in sp.vector("rsock")]
    assert t[-1] >= 31.99e-6 and len(t) == len(i) and min(i) >= -1e-7
    i2t = sum((b - a) * (x * x + y * y) / 2 for a, b, x, y in zip(t, t[1:], i, i[1:]))
    return {
        "uf": uf,
        "loop_ohm": loop,
        "peak_A": max(i[1:]),
        "initial_uJ": 0.5 * uf * 2.1326602**2,
        "shunt_uJ": i2t * 0.03 * 1e6,
        "I2t_A2s": i2t,
        "final_V": sp.vector("out")[-1],
    }


def evaluate():
    return {
        "worst": corners(),
        "current": currents(),
        "limits": deadlines(),
        "passive": transient(1),
        "bank": [discharge(c, r) for c in (10, 20) for r in (0.07, 0.15)],
    }


if __name__ == "__main__":
    data = evaluate()
    text = json.dumps(data, indent=2, allow_nan=False) + "\n"
    if sys.argv[1:] == ["--stdout"]:
        print(text, end="")
    elif sys.argv[1:] or (HERE / "timing.json").read_text() != text:
        raise SystemExit("stale timing screen")
    else:
        print(
            "temperature, contact, pressure and bank screens reproduced; no guaranteed deadline"
        )
