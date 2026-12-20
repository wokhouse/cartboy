"""Sensitivity tests, not component guarantees or an operating envelope."""

from functools import lru_cache
from itertools import product

import design
import replay
from design import old
from host import Policy


def linear():
    items = design.candidate("select")
    del items["C14"], items["L2"]
    items["U6"].update(
        mpn="TLV75533PDBVR",
        code="C404027",
        package="SOT-23-5",
        rating="3.3 V LDO; REJECT unchanged firmware",
        pins_by_number="aux 0 aux nc_ldo v33",
        purpose="cost-only alternative; cannot maintain reference below dropout",
    )
    return items


def supplies():
    # Sensitivity, not predicted voltage drop across SYS, mux and regulator.
    pack = 3.18
    q = replay.socket("11", 0, 1.4, pack=pack)

    def run(rail):
        application = Policy()
        application.draw()
        values = [old.control.adc(v, rail) for v in [pack / 2, q["lead_s"], q["sh_s"]]]
        request = application.tick(
            gate=1, pack=values[0], lead=values[1], shunt=values[2], window_n=0
        )
        return request, *values

    observed, code, lead, shunt = run(pack - 0.04)
    normal_request, normal, _, _ = run(3.3)

    def boot(with_mux):
        # Topological reachability only: battery protector open, charge feed
        # defaults off, external USB available. No ramp or brownout simulation.
        feed = False
        usb = True
        cell = False
        for _ in range(3):
            sys = cell or (usb and feed)
            aux = sys or (with_mux and usb)
            feed = aux and usb  # even granting a perfect MCU once powered
        return aux

    return {
        "pack_V": pack,
        "lead_code": lead,
        "shunt_code": shunt,
        "dropout_code": code,
        "regulated_code": normal,
        "low_run_code": 2063,
        "dropout_request": observed,
        "regulated_request": normal_request,
        "mux_boot": boot(True),
        "sys_only_boot": boot(False),
        "supply_cases": [
            {"rail_V": v, "nominal_trip_A": round(old.TRIP * v / old.V / 0.03, 4)}
            for v in (2.75, 3.14, 3.3, 4.1)
        ],
    }


def rail(mask, sign):
    # Extremize monotone terms; GPIO Ron 0..100 ohm is a sensitivity range.
    # Each floating pin has +/-2 uA. Ignore package leakage beyond this assumption.
    n = mask.bit_count()
    ref = 0.6 + 0.006 * sign
    top = 6650 * (1 + 0.001 * sign)
    base = 2550 * (1 - 0.001 * sign)
    branch = 10000 * (1 - 0.01 * sign) + {-1: 100, 0: 10, 1: 0}[sign]
    leak = sign * (0.05e-6 + (2 - n) * 2e-6)
    return ref + top * (ref / base + n * ref / branch + leak)


def legacy():
    return sweep(True)


def sensitivity():
    results = []
    for error in range(25):
        r = sweep(error=error)
        results.append(
            {
                "error_codes": error,
                "classified": sum(row["classified"] for row in r),
                "nuisance": sum(row["nuisance"] for row in r),
                "wrong_trials": sum(row["wrong_trials"] for row in r),
                "false_match": sum(row["false_match"] for row in r),
            }
        )
    return results


@lru_cache(maxsize=32)
def sweep(baseline=False, *, error=24):
    matches = Policy().lib.level_matches
    rows = []
    for mask in range(4):
        n = mask.bit_count()
        name = ("low", "middle", "high")[n]
        typ = (old.socket("11", name) if baseline else replay.socket("11", mask))[
            "load_V"
        ]
        good = miss = wrong = 0
        voltages = []
        for side, r, rs, scale, v, da, db in product(
            (-1, 1),
            (1.3, 1.4, 1.5),
            (0.0297, 0.0303),
            (0.99, 1.01),
            (3.267, 3.333),
            (-error, error),
            (-error, error),
        ):
            out = (
                old.sim.m.bus(name, "max" if side == 1 else "min")
                if baseline
                else rail(mask, side)
            )
            amps = out / (r + 0.040 + rs)
            voltages.append(r * amps)
            lead = old.control.adc((out - 0.020 * amps) * scale / 2, v) + da
            sh = old.control.adc(rs * amps, v) + db
            for expected in range(3):
                if baseline:
                    pt = {"lead_s": (out - 0.020 * amps) / 2, "sh_s": rs * amps}
                    ok = (
                        old.observe(
                            pt,
                            ("low", "middle", "high")[expected],
                            rail=v,
                            scale=scale,
                            offset=da,
                            shunt_offset=db,
                        )
                        == "match"
                    )
                else:
                    ok = matches(expected, lead, sh)
                if expected == n:
                    good += ok
                    miss += not ok
                elif ok:
                    wrong += 1
        lower = 2550 if baseline else 1 / (1 / 2550 + n / 10010)
        lo, hi = (
            [old.sim.m.bus(name, c) for c in ("min", "max")]
            if baseline
            else [rail(mask, i) for i in (-1, 1)]
        )
        rows.append(
            {
                "mask": mask,
                "rail_low": round(lo, 7),
                "rail_high": round(hi, 7),
                "min_V": round(min(voltages), 6),
                "typ_V": round(typ, 6),
                "max_V": round(max(voltages), 6),
                "eq5_nF": round(12000 / lower, 4),
                "classified": good + miss,
                "correct": good,
                "nuisance": miss,
                "wrong_trials": 2 * (good + miss),
                "false_match": wrong,
            }
        )
    return rows


def thresholds(rows):
    ans = []
    for level, row in zip(old.sim.m.BITS, (rows[0], rows[1], rows[3]), strict=True):
        # Keep the stricter of old admission and revised loaded estimate.
        hi = max(row["rail_high"], old.sim.m.conditions(level).max_v)
        need = hi + 0.09 * (hi / 1.3 + 0.0004) + 0.030
        floor = max(
            old.control.minimum(level, True),
            next(v for v in old.sim.m.PACK if v >= need),
        )
        start = floor + 0.2 * (hi * (hi / 1.3 + 0.0004) / (0.85 * floor) + 0.015)
        ans.append(
            tuple(
                next(i for i in range(4096) if old.limits(i)[0] >= v)
                for v in (start, floor)
            )
        )
    return ans
