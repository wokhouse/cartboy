"""First-order component screens on 05b. Times in ms; no device delay credit."""

import json
import math
import sys
from itertools import product

from charge import ntc
from check import HERE, rows


def ladder(parts=(100000, 10000, 10000, 10000, 10000), offsets=(0.0, 0.0)):
    return tuple(
        3.3 * sum(parts[-i:]) / sum(parts) + off for i, off in enumerate(offsets, 1)
    )


def preflight(temp):
    # R27 drives C26 from zero. Open means no thermistor conductance.
    parallel = 1 / (1 / 100000 + (0 if temp == "open" else 1 / ntc(temp)))
    final = 3.3 * parallel / 100000
    return [
        -(parallel * 0.001) * math.log1p(-v / final) if final > v else None
        for v in ladder()
    ]


def transfer(res=10000, drive=3.3, rp=100000, source=38e-6, cap=1e-6, thresholds=None):
    hot, cold = thresholds or ladder()
    z = 1 / (1 / rp + 1 / res)
    initial = z * drive / rp
    run = source * res
    both = initial + source * z
    assert hot < initial < cold and hot < run < cold < both
    return {
        "pre_V": initial,
        "run_V": run,
        "both_V": both,
        # Separate trial with PB9 sinking an assumed 2 µA after release.
        "gap_leak_ms": res
        * cap
        * 1000
        * math.log((initial + res * 2e-6) / (hot + res * 2e-6)),
        "gap_ms": res * cap * 1000 * math.log(initial / hot),
        "overlap_ms": z * cap * 1000 * math.log((both - initial) / (both - cold)),
    }


def corners():
    # Fixed 3.3 V and beta. Independent 1% resistor endpoints, ±3 mV
    # comparative offsets (sensitivity, not guaranteed at this supply),
    # ±10% C26, two PB9 levels, and U5 adapter current endpoints.
    result = {}
    n = 0
    for signs in product((-1, 1), repeat=12):
        n += 1

        def vary(index, nominal, signs=signs):
            return nominal * (1 + signs[index] * 0.01)

        r = [vary(i, 1e5 if i == 0 else 1e4) for i in range(5)]
        hot, cold = ladder(r, (0.003 * signs[5], 0.003 * signs[6]))
        drive = 3.1 + signs[7] * 0.2
        rp = vary(8, 1e5)
        source = 38e-6 + 1.5e-6 * signs[9]
        cap = 1e-6 * (1 + 0.1 * signs[10])
        x = transfer(vary(11, 1e4), drive, rp, source, cap, (hot, cold))
        margins = {k: x[k] for k in ("gap_ms", "gap_leak_ms", "overlap_ms")}
        for name, temp, edge, polarity in [("cold", 10, cold, 1), ("hot", 45, hot, -1)]:
            res = vary(11, ntc(temp))
            levels = {
                "prime": drive * res / (rp + res),
                "run": source * res,
                "both": (source + drive / rp) / (1 / rp + 1 / res),
            }
            for mode, voltage in levels.items():
                margins[f"{name}_{mode}_mV"] = 1000 * polarity * (voltage - edge)
        for k, v in margins.items():
            result[k] = min(v, result.get(k, math.inf))
    return dict(cases=n, **result)


def collapse(lead):
    # Start from half the loaded lead voltage with spent_n low. Both are simulated steps, not transfer guarantees.
    cold = ladder()[1]
    return {
        "lead_V": lead,
        "proof_1ms_V": lead / 2 * math.exp(-1 / 5),
        "trip_ms": 5 * math.log(lead / 2 / cold),
    }


def transient(step_us):
    """Independent ngspice copies of the passive networks, not latch dynamics."""
    from bisect import bisect_left

    from analog import reference

    sp = reference().sp.Spice()
    sp.run(f"""05b / isolated capacitor checks at ideal steps
Vrail rail 0 3.3
Ropen rail openpin 100k
Copen openpin 0 1u ic=0
Rcold rail coldpin 100k
Rntc coldpin 0 {ntc(10)}
Ccold coldpin 0 1u ic=0
Rgap unbiased 0 10k
Cgap unbiased 0 1u ic=.3
Rsource rail overlap 100k
Rboth overlap 0 10k
Cbias overlap 0 1u ic=.3
Ibias 0 overlap 38u
R24 0 proof 100k
R25 0 proof 100k
C23 proof 0 100n ic=1.5
* Discharge after a valid draw. 2.5 V hypothetical lead, then the low-preset
* lead from the DC circuit. Both assume an immediate fall to zero.
Rrev review 0 50k
Crev review 0 100n ic=1.25
Rlo preset 0 50k
Clo preset 0 100n ic=1.0515199
.options method=gear maxord=1 reltol=1e-6
.tran 1u 13m 0 {step_us}u uic
.end""")
    times = sp.vector("time")
    assert times[-1] >= 0.01299

    def sample(node, when):
        values = sp.vector(node)
        assert (
            len(values) == len(times)
            and min(values) >= -1e-6
            and max(values) <= 3.300001
        )
        i = bisect_left(times, when)
        fraction = (when - times[i - 1]) / (times[i] - times[i - 1])
        return round(values[i - 1] + fraction * (values[i] - values[i - 1]), 6)

    return {
        "ts_open_12ms": sample("openpin", 0.012),
        "ts_cold_12ms": sample("coldpin", 0.012),
        "proof_1ms": sample("proof", 0.001),
        "proof_review_3ms": sample("review", 0.003),
        "proof_low_3ms": sample("preset", 0.003),
        "proof_low_7ms": sample("preset", 0.007),
        "gap_3ms": sample("unbiased", 0.003),
        "overlap_7ms": sample("overlap", 0.007),
    }


def ramp(step_us):
    """Loaded lead sensitivities, not a switch, regulator or contact model.

    Idealized linear ramp from 250 us to 95% at 1.25 ms; sensitivity
    adds 500 us of lag without changing slope. These are not maximums.
    C23 has the settled idle charge before EN; R25 then sees 0. Separate
    loss decks start at a settled loaded voltage and force lead to zero.
    """
    from analog import reference

    sp = reference().sp.Spice()
    deck = ["05b / acquisition vs loss"]
    for name, k in (("current", 100), ("fast", 10)):
        for suffix, delay in (("", 0.25), ("_delayed", 0.75)):
            n = name + suffix
            deck.extend(
                [
                    f"V{n} l{n} 0 pwl(0 0 {delay}m 0 {delay + 1 / 0.95}m 2.1030398)",
                    f"Ra{n} l{n} {n} {k}k",
                    f"Rb{n} {n} 0 {k}k",
                    f"C{n} {n} 0 100n ic=1.65",
                ]
            )
        deck.extend(
            [
                f"Rloss{name} {name}_loss 0 {k / 2}k",
                f"Closs{name} {name}_loss 0 100n ic=1.0515199",
            ]
        )
    sp.run(
        "\n".join(
            [
                *deck,
                ".options method=gear maxord=1 reltol=1e-6",
                f".tran 1u 3m 0 {step_us}u uic",
                ".end",
            ]
        )
    )
    time = sp.vector("time")
    assert time[-1] >= 0.002999
    result = {}
    for name in ("current", "fast"):
        for suffix in ("", "_delayed", "_loss"):
            n = name + suffix
            samples = sp.vector(n)
            assert (
                len(samples) == len(time) and 0 <= min(samples) <= max(samples) <= 1.651
            )
            if suffix == "_loss":
                from bisect import bisect_left

                i = bisect_left(time, 0.001)
                u = (0.001 - time[i - 1]) / (time[i] - time[i - 1])
                result[name + "_after_loss_V"] = round(
                    samples[i - 1] * (1 - u) + u * samples[i], 6
                )
            else:
                result[n + "_min_V"] = round(min(samples), 6)
    return result


def report():
    p = {r["ref"]: r["code"] for r in rows(HERE / "parts.csv")}
    for refs, code in [
        ("R24 R25 R26 R27", "C25803"),
        ("RN6", "C874126"),
        ("C23", "C1525"),
        ("C26", "C15849"),
        ("C10", "C1779"),
    ]:
        assert all(p[k] == code for k in refs.split())
    data = {
        "thresholds_V": ladder(),
        "cold_ms": preflight(10),
        "open_ms": preflight("open"),
        "reference": transfer(),
        "worst": corners(),
        "collapse": collapse(3.0),
        "acquisition": ramp(1),
        "input_bank_uJ": 0.5 * 4.7 * 5**2,
    }
    data["sample_V"] = transient(1)
    return json.dumps(data, indent=2, allow_nan=False) + "\n"


if __name__ == "__main__":
    output = report()
    if sys.argv[1:] == ["--stdout"]:
        print(output, end="")
    elif sys.argv[1:] or output != (HERE / "timing.json").read_text():
        raise SystemExit("stale timing results")
    else:
        print("timing sensitivity reproduced")
