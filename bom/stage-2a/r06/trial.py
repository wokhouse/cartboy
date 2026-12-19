"""r06: two physical veto paths. No schematic, firmware or timing guarantee.

The variable observations are inputs to a contract, not measured voltages. Vetoes
are deliberately evaluated even if neither processor makes another instruction.
"""

import csv
from dataclasses import dataclass
from itertools import product
from math import exp, log
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "r05"
CODES = ("00", "01", "11")
# Loaded dummy targets, NOT product settings. GPIO bit 0 chooses the 51k1 leg.
GOAL = dict(zip(CODES, (2.491, 2.868, 3.282)))
BOUNDS = (145, 179, 205, 235)
SIDES = "AB"
CPU = {"A": "U1", "B": "Uv"}


def read(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def bits(seq):
    return "".join("1" if x else "0" for x in seq)


def ratio(b, t, s, tol=0.003):
    return b * (1 + s * tol) / (b * (1 + s * tol) + t * (1 - s * tol))


def threshold(n, s=0, error=0.025):
    # COMP DAC (tested codes only). +/-20mV comparator plus a required
    # 5mV for DAC, input error, leakage and hysteresis; not a DAC spec.
    return ((2.5 + s * 0.04) * n / 256 + s * error) / ratio(10, 5.62, -s)


def admit(mode, accepted, copy, unlocked, pressure, live_key):
    return bool(
        unlocked
        and accepted == copy
        and accepted in CODES
        and (
            (mode == "draw" and pressure)
            or (mode == "preheat" and accepted == "00" and not pressure and live_key)
        )
    )


@dataclass
class Pole:
    side: str
    active: bool = False
    spent: bool = True
    latched: bool = True

    def prepare(self, rest, denied, previously_released):
        if self.active or not (rest and denied and previously_released):
            return False
        self.spent = False
        self.latched = False
        return True

    def launch(self, ready):
        if not self.spent and not self.latched and ready:
            self.active = True
        self.spent = True

    def observe(
        self,
        *,
        faults=(),
        code="00",
        socket=2.56,
        shunt=0.056,
        live=True,
        expiry=False,
        eval_on=True,
        contacts=True,
        thermal=True,
    ):
        # y = (V_LOW or I_LOW) and EVAL. OC and OV never share that mask.
        k = self.side
        if CPU[k] in faults:
            return  # failed on while delivering current
        i = CODES.index(code)
        low = socket < threshold(BOUNDS[i])
        high = socket > threshold(BOUNDS[i + 1])
        fast = "Ufast" + k not in faults
        peak = fast and shunt > 3.1 / 32.6
        missing = fast and shunt < 3.1 / 101
        out_of_window = "Uw" + k not in faults and eval_on and (low or missing)
        no_permit = "Ux" + k not in faults and not (live and contacts and thermal)
        if expiry or high or peak or no_permit or out_of_window:
            self.latched = True
            self.active = False
            self.spent = True


def launch(mode):
    assert admit(mode, "00", "00", True, mode == "draw", mode == "preheat")
    poles = [Pole(k) for k in SIDES]
    for p in poles:
        assert p.prepare(True, True, True)
        p.launch(True)
        p.observe(socket=0, shunt=0, eval_on=False)
        p.observe()
    return poles


def pair(poles, failed=()):
    return bits(p.active or ("Q" + p.side.lower()) in failed for p in poles)


def inject(mode, fault, demand, common=False):
    poles = launch(mode)
    start = pair(poles)
    failed = {fault}
    if common:
        failed.update(
            ("U1", "Uv")
            if fault in CPU.values()
            else (fault[:-1] + "A", fault[:-1] + "B")
        )
    stimulus = {
        "wrong class": {"socket": 3.20},
        "loss_of_current": {"shunt": 0.0},
        "expiry": {"expiry": True},
    }[demand]
    for p in poles:
        p.observe(faults=failed, **stimulus)
    stop = pair(poles, failed)
    for p in poles:
        p.observe(faults=failed)
    held = pair(poles, failed)
    for p in poles:
        p.launch(True)
    return {
        "mode": mode,
        "fault": fault,
        "demand": demand,
        "start": start,
        "stop": stop,
        "held": held,
        "edge": pair(poles, failed),
    }


def injections():
    # Components that still exist, not injections against deleted reference names.
    packages = ("U1", "Uv", "UfastA", "UfastB", "UwA", "UwB", "UxA", "UxB", "Qa", "Qb")
    return [
        inject(*q)
        for q in product(
            ("draw", "preheat"), packages, ("wrong class", "loss_of_current", "expiry")
        )
    ]


def extra_demands():
    rows = []
    for mode, k, fault in product(
        ("draw", "preheat"),
        ("cable", "overcurrent", "collapse", "temperature", "short_start"),
        (
            "none",
            "U1",
            "Uv",
            "UfastA",
            "UfastB",
            "UwA",
            "UwB",
            "UxA",
            "UxB",
            "Qa",
            "Qb",
        ),
    ):
        poles = launch(mode)
        start = pair(poles)
        for p in poles:
            p.observe(
                faults={fault},
                contacts=k != "cable",
                thermal=k != "temperature",
                socket=0 if k in ("collapse", "short_start") else 2.55,
                shunt=0.16 if k in ("overcurrent", "short_start") else 0.056,
                eval_on=k != "short_start",
            )
        stop = pair(poles, {fault})
        for p in poles:
            p.observe()
            p.launch(True)
        rows.append(
            {
                "mode": mode,
                "demand": k,
                "fault": fault,
                "start": start,
                "stop": stop,
                "retry": pair(poles, {fault}),
            }
        )
    return rows


def withdraw(lane, width, shrink=0.2, autoreload=False):
    # Two independent Ux packages, each receiving BOTH raw active levels.
    # Conditional 0.50 us capture requirement, not a claim about the chip.
    poles = launch("draw")
    arm = {"A": True, "B": True}
    arm[lane] = False
    for p in poles:
        p.observe(live=all(arm.values()) or width - shrink < 0.50)
    stop = pair(poles)
    arm[lane] = True
    for p in poles:
        p.observe(live=all(arm.values()))
        if autoreload:
            p.active = True
    held = pair(poles)
    for p in poles:
        p.launch(True)
    edge = pair(poles)
    for p in poles:
        p.observe(live=False)
        p.prepare(True, True, True)
        p.launch(True)
    return {"stop": stop, "held": held, "edge": edge, "fresh": pair(poles)}


def withdrawals():
    return [
        dict(
            source=x["old_row"],
            lane=x["lane"],
            width_us=x["width_us"],
            old_edge=x["old_edge"],
            **withdraw(x["lane"], float(x["width_us"]), float(x["shrink_us"])),
        )
        for x in read(OLD / "timing.csv")
    ]


CAUSES = ("temp", "source", "authA", "authB")


@dataclass
class Feed:
    side: str
    primed: bool = False
    on: bool = False

    def pulse(self, *, ok, edge, reload_at_rest=False, bad="none", clear_credit=True):
        # Uf.1 and .13 share the local Ux.8 veto. PREP_N rising on .11
        # stores 1 on .9; a later CLK rising on .3 transfers .9 to .5.
        # Inputs below denote rising edges, not levels. Separate clocks.
        assert not (edge and reload_at_rest)
        clear = not ok and bad != "Ux" + self.side
        if clear:
            self.on = False
            if clear_credit:
                self.primed = False
        elif reload_at_rest:
            self.primed = True
        elif edge:
            self.on = self.primed
        if bad == "Uf" + self.side:
            self.on = True
        return self.on


def qualify(reason):
    assert reason in CAUSES
    return {term: term != reason for term in CAUSES}


def charge(reason, bad, *, clear_credit=True):
    ff = [Feed(k) for k in SIDES]

    def step(ok, edge=False, prep=False):
        return bits(
            f.pulse(
                ok=ok,
                edge=edge,
                reload_at_rest=prep,
                bad=bad,
                clear_credit=clear_credit,
            )
            for f in ff
        )

    step(False)
    step(True, prep=True)
    start = step(True, True)
    stop = step(all(qualify(reason).values()))
    recovered = step(True)
    extra = step(True, True)
    return {
        "reason": reason,
        "failed": bad,
        "start": start,
        "stop": stop,
        "recovered": recovered,
        "extra": extra,
    }


def charge_cases():
    return [charge(*t) for t in product(CAUSES, ("none", "UxA", "UxB", "UfA", "UfB"))]


def interrupted(reason, used, mask, miss=""):
    # Original: /CLR1 received the veto, 2Q remained spent (or unspent).
    # After a full start both old tokens were spent. Before start a late
    # .3 could clock /2Q=1 even though permission had been revoked.
    before_veto = all(qualify(reason).values())
    ff = [Feed(k) for k in SIDES]

    def step(permit=True, prep=False, clocks="", missed=""):
        return bits(
            f.pulse(
                ok=permit or f.side in missed,
                edge=f.side in clocks,
                reload_at_rest=prep,
            )
            for f in ff
        )

    step(False)
    step(prep=True)
    before = step(clocks="AB" if used else "")
    stop = step(before_veto, missed=miss)
    restored = step()
    late = step(clocks=mask)
    step(False)
    step(prep=True)
    fresh = step(clocks="AB")
    return {
        "reason": reason,
        "used": used,
        "clocks": mask,
        "miss": miss,
        "before": before,
        "stop": stop,
        "restored": restored,
        "original_late": bits(
            (not used and k in mask) or (used and k in miss and k not in mask)
            for k in SIDES
        ),
        "late": late,
        "fresh": fresh,
    }


def feed_losses(shrink=None):
    rows = []
    for x in read(OLD / "timing.csv"):
        loss = float(x["width_us"]) - (
            float(x["shrink_us"]) if shrink is None else shrink
        )
        # LVC74A §5.8. This is width AT THE RECEIVER, not source width.
        # Failure to meet the minimum gets no interruption credit.
        sees = loss * 1000 >= 3.3
        y = interrupted("auth" + x["lane"], True, "AB", miss="" if sees else "AB")
        rows.append(
            {
                "row": x["old_row"],
                "old_edge": x["old_edge"],
                "lane": x["lane"],
                "width_us": x["width_us"],
                "clear_reserve_ns": loss * 1000 - 3.3,
                "start": y["before"],
                "stop": y["stop"],
                "held": y["restored"],
                "late": y["late"],
                "fresh": y["fresh"],
            }
        )
    return rows


def occupancy(mode, stuck="", weld=""):
    # Each Ux has its own contact, both ARM votes and THERM. A welded
    # contact lies at the input. A welded pole lies after the command.
    poles = launch(mode)
    start = pair(poles)
    for p in poles:
        p.observe(contacts=p.side in stuck)
    stop = pair(poles)
    conductive = bits(
        p.active or name == weld for p, name in zip(poles, ("U17", "U17B"))
    )
    for p in poles:
        p.observe(contacts=True)
    held = pair(poles)
    for p in poles:
        p.launch(True)
    return {
        "mode": mode,
        "stuck": stuck,
        "weld": weld,
        "start": start,
        "stop": stop,
        "poles": conductive,
        "held": held,
        "late": pair(poles),
    }


def can_service(levels, *, local=True, rest=True):
    low = False
    for sample in levels:
        if not local or not rest:
            low = False
            continue
        if not sample:
            low = True
        elif low:
            return True
    return False


# Append-only flash intent contract. A 64-bit word is written once; never
# program CLEAN over DIRTY. Each writer can affect only its own flash.
DIRTY = 0xD1A0
CLEAN = 0xC1EA
HARD = 0xB10C
MASK = (1 << 32) - 1
EMPTY = (1 << 64) - 1


def record(seq, kind):
    h = seq << 16 | kind
    return (h << 32) | (h ^ MASK)


def classify(w, seq):
    if w == record(seq, CLEAN):
        return "locked"
    if w == record(seq, HARD):
        return "hard_lock"
    return "service"


def journal():
    # Sequence must agree with the expected slot and the partner's epoch.
    # Check every prefix from either side, including all 0..64 bit cuts.
    seq = 7
    word = record(seq, DIRTY)
    clean = record(seq, CLEAN)

    def torn(w, n):
        mask = (1 << n) - 1
        return (EMPTY & ~mask) | (w & mask)

    cuts = 0
    unsafe = False
    both = 0
    for n, m in product(range(65), repeat=2):
        pair_dirty = (torn(word, n), torn(word, m))
        cuts += 1
        armed = pair_dirty == (word, word)
        if armed:
            both += 1
            for image in ((clean, word), (word, clean), (word, word)):
                unsafe |= all(classify(w, seq) == "locked" for w in image)
        assert all(classify(x, seq) == "service" for x in pair_dirty)
        for q in (n, m):
            w = torn(clean, q)
            assert w == clean or classify(w, seq) == "service"
    for bit in range(64):
        assert classify(word ^ (1 << bit), seq) == "service"
    assert (
        classify(record(seq - 1, CLEAN), seq) == "service"
        and classify(EMPTY, seq) == "service"
    )
    assert classify(record(seq, HARD), seq) == "hard_lock"
    return {
        "cuts": cuts,
        "verified_pairs": both,
        "unsafe_pair": unsafe,
        "one_writer_control": classify(clean, seq) == "locked",
        "common_forged_clean": all(
            classify(w, seq) == "locked" for w in (clean, clean)
        ),
    }


def sequence(mode, cause):
    poles = launch(mode)
    start = pair(poles)
    isolated_draw = cause == "link" and mode == "draw"
    severe = cause in ("reset", "thermal", "service")
    for p in poles:
        p.observe(
            contacts=cause != "cable",
            thermal=cause != "thermal",
            expiry=cause == "expiry",
            live=isolated_draw or cause in ("expiry", "thermal", "cable"),
        )
    stop = pair(poles)
    for p in poles:
        p.observe()
    held = pair(poles)
    for p in poles:
        p.launch(True)
    stale = pair(poles)
    for p in poles:
        p.observe(live=False)
        assert not p.prepare(True, True, False)
        if severe:
            assert can_service([1, 0, 1])
        assert p.prepare(True, True, True)
        p.launch(True)
    return {
        "mode": mode,
        "event": cause,
        "start": start,
        "stop": stop,
        "held": held,
        "no_rearm": stale,
        "recovery": "service then unlock"
        if severe
        else ("locked" if cause in ("expiry", "lock", "cable") else "release"),
        "fresh": pair(poles),
    }


# Voltage, source and exposure screens, independent of the state model.
VLO, VHI = 3.1 * 0.985 - 0.030, 3.1 * 1.015 + 0.030


def grant(a, b, v, *, fresh=True):
    def strong(x):
        return 0.78 <= x <= 1.1 or 1.44 <= x <= 1.92

    return (
        fresh
        and 4.75 <= v <= 5.05
        and ((strong(a) and 0 <= b <= 0.12) or (strong(b) and 0 <= a <= 0.12))
    )


def boot(pack, vbus, *, behind=False, droop=0.030):
    # Bypass is before the two feed switches, not SYS. The 100 mV
    # covers selector, shunt and connections conditionally at logic load.
    src = vbus if not behind and 4.75 <= vbus <= 5.05 else 0.0
    vin = max(0, max(src, pack) - 0.100)
    supply = 3.1 * 0.985 - droop
    required = max(2.7, 2.79 * 1.015 * 1.025)
    return {
        "pack": pack,
        "vbus": vbus,
        "source": "inlet" if src > pack else "pack" if pack else "none",
        "input_V": vin,
        "regulation_margin_mV": (vin - 3.4) * 1e3,
        "reset_margin_mV": (supply - required) * 1e3,
        "qualified": vin >= 3.40 and supply >= required,
    }


def power(iset=1500, vset=4.10):
    # With a known elevated grant. These are imposed maxima to verify,
    # not an assertion of compliance with all default-current sources.
    charge = 330 / (iset * 0.99)
    input_A = charge + 0.100 + 0.020 + 0.045
    ceiling = vset * 1.008
    vin = 4.75 - 0.045 * input_A - 0.120 * 2 * charge - 0.050
    return {
        "charge_upper_mA": 1000 * charge,
        "active_mA": 1000 * input_A,
        "pregrant_mA": 100 + 20 + 60 * 2 * 2000 / 4700,
        "port_reserve_mA": 1000 * (0.5 - input_A),
        "cv_reserve_mV": 1000 * (4.2 - ceiling),
        "charge_reserve_mV": 1000 * (vin - ceiling - 0.425),
        "ldo_mW": (5.05 - VLO) * 100,
        "charger_at_3V_mW": (5.05 - 3) * charge * 1000,
        "cc_threshold_mV": [
            1000 * (supply * ratio(10, 31.6, s) + s * 0.006)
            for supply, s in [(VLO, -1), (VHI, 1)]
        ],
    }


def therm(values, bond=True):
    return bond and all(7.87 / 49.48 < r / (33000 + r) < 14.68 / 49.48 for r in values)


def temperature(inject=False, series=1e6):
    def corner(bottom):
        points = []
        for s, pull, rt, b in product(
            (-1, 1), (0.97, 1.03), (0.99, 1.01), (0.98, 1.03)
        ):
            v = ratio(bottom, 49.48 - bottom, s) + s * 0.006 / VLO
            for pin in (0, 1) if inject else (v,):
                # One ADC output actively drives its isolated branch. 3% aggregate resistor spread.
                conductance = (1 - v) / (33000 * pull) + (pin - v) / (series * 0.97)
                r = v / conductance
                points.append(
                    1 / (1 / 298.15 + log(r / (10000 * rt)) / (3380 * b)) - 273.15
                )
        return min(points), max(points)

    cold = corner(14.68)
    hot = corner(7.87)
    return {
        "cold_min_C": cold[0],
        "cold_max_C": cold[1],
        "hot_min_C": hot[0],
        "hot_max_C": hot[1],
        "unallocated_C": min(cold[0] - 10, 45 - hot[1]),
    }


def probe(error=1.0):
    # Switches in different ICs, two independent 220 ohm limits and a
    # 1k tap to ground. Observe the 5k62/10k ADC tap, not the shunt.
    def sample(r, sign):
        src = VLO if sign < 0 else VHI
        a = 220 * (1 - 0.02 * sign) + (10 if sign < 0 else 0)
        b = 220 * (1 - 0.02 * sign)
        bleed = 1000 * (1 + 0.02 * sign)
        # Rtail and both independent sense dividers are in parallel with
        # socket + shunt. Bound divider loading independently of tap gain.
        r = 1 / (
            1 / r + 1 / (10000 * (1 + 0.02 * sign)) + 2 / (15620 * (1 + 0.003 * sign))
        )
        eq = 1 / (1 / bleed + 1 / (b + r))
        return src * eq / (eq + a) * r / (b + r) * ratio(10, 5.62, sign) * 1000

    short = sample(0.1 + 0.0306, 1) + error
    load = sample(1.30 + 0.0294, -1) - error
    return {
        "max_dead_V": 4.2 * ratio(1000, 220, 1, 0.02),
        "one_limit_mA": 1000 * VHI / (220 * 0.98),
        "open_input_min_mV": sample(float("inf"), -1) - error,
        "short_mV": short,
        "load_min_mV": load,
        "gap_mV": load - short,
        "load_max_mV": sample(1.5 + 0.0306, 1) + error,
        "single_limit_source_uJ": VHI**2 / (220 * 0.98) * 500,
    }


def range_for(code, old=False):
    # Retain r05's buck and L2, but change spacing. Include a worst extra
    # 4mA path at the positive contact through the probe and divider taps.
    upper, leg = (34800, (64900, 64900)) if old else (34000, (51100, 46400))
    sides = []
    for s in (-1, 1):
        g = 1 / (10000 * (1 - 0.003 * s))
        g += sum(
            1 / (leg[i] * (1 - 0.003 * s) + (0 if s == 1 else 50))
            for i, b in enumerate(code[::-1])
            if b == "1"
        )
        sides.append(
            (0.6 + 0.006 * s) * (1 + upper * (1 + 0.003 * s) * g) + s * upper * 0.25e-6
        )
    return sides


def levels(old=False, error=0.025):
    out = []
    for pack, r, c in product((3.3, 3.6, 4.10), (1.3, 1.4, 1.5), (*CODES, "10")):
        lo, hi = range_for(c, old)
        # Extra 4mA after most of the path. Conservative over-drop at low end.
        dl = (lo - 0.004 * 0.096) * r / (r + 0.096)
        dh = hi * r / (r + 0.070)
        pmin = dl * (1 + 0.0294 / r)
        pmax = dh * (1 + 0.0306 / r)
        aux = 2 * hi / (75 * 0.98) + 2 * hi / 980 + hi / 9800 + 0.0045
        need = hi + (dh / r + aux) * 0.14 + 0.05
        n = c.count("1")
        low, high = BOUNDS[n : n + 2]
        cm = min(pmin - threshold(low, 1, error), threshold(high, -1, error) - pmax)
        goal = GOAL.get(c, 0)
        mm = 0.032 * goal - max(abs(dl - goal), abs(dh - goal))
        # Challenge the full positive terminal interval against every other
        # accepted code at the most permissive threshold errors.
        trip = all(
            pmax < threshold(BOUNDS[i], -1, error)
            or pmin > threshold(BOUNDS[i + 1], 1, error)
            for i in range(3)
            if i != n
        )
        allow = (
            c in CODES
            and boot(pack, 0)["qualified"]
            and need <= pack
            and min(cm, mm) > 0
            and trip
        )
        out.append(
            {
                "pack": pack,
                "dummy": r,
                "code": c,
                "goal": goal,
                "reg_min": lo,
                "reg_max": hi,
                "loaded_min": dl,
                "loaded_max": dh,
                "pos_min": pmin,
                "pos_max": pmax,
                "amps_max": dh / r,
                "pack_required": need,
                "class_mV": 1000 * cm,
                "adc_mV": 1000 * mm,
                "wrong_trip": trip,
                "admit": allow,
            }
        )
    return out


def limits(delay=2.5, skew=4):
    high_min = (VLO * ratio(1, 31.6, -1) - 0.010) / 0.0306
    high = (VHI * ratio(1, 31.6, 1) + 0.010) / 0.0294
    full = high + 0.020 / 0.0294
    low_min = VLO * ratio(1, 100, -1, 0.02) - 0.010
    low_max = VHI * ratio(1, 100, 1, 0.02) + 0.010
    allowed = [x for x in levels() if x["admit"]]
    tmax = 0
    min_sense = 1
    for x in allowed:
        sense = x["loaded_min"] * 0.0294 / x["dummy"]
        min_sense = min(min_sense, sense)
        floor = threshold(BOUNDS[x["code"].count("1")], 1)
        tau = 5.64 / (x["dummy"] + 0.070)
        tmax = max(tmax, -tau * log(1 - max(floor / x["pos_min"], low_max / sense)))
    return {
        "trip_min_A": high_min,
        "trip_max_A": high,
        "full_A": full,
        "load_max_A": max(x["amps_max"] for x in allowed),
        "peak_bound_A": full + 4.2 * delay / 3.008,
        "delay_limit_us": (8 - full) * 3.008 / 4.2,
        "gate_us": 0.0141 * 75 * 1.02 / 0.65,
        "min_current_low_mV": low_min * 1000,
        "min_current_high_mV": low_max * 1000,
        "open_max_mV": 0.001 * 30.6,
        "min_sense_mV": min_sense * 1000,
        "rise_us": tmax,
        "rise_reserve_us": 37 / 1.03 - skew - 6 - tmax,
        "abort_reserve_us": 50 - 37 / 0.97 - 6,
        "tip_uJ": 0.5 * 0.1 * 4.2**2,
        "inductor_uJ": 0.5 * 5.64 * (full + 4.2 * delay / 3.008) ** 2,
    }


def bank():
    # Same physical input vectors, including the no-feed rows. Recompute
    # overdrive, don't import r05's detection state or measured peak.
    threshold = limits()["full_A"]
    return [
        discharge(
            *(
                float(x[k])
                for k in ("v", "c_uF", "L_uH", "R_ohm", "initial_A", "feed_limit_A")
            ),
            threshold=threshold,
        )
        for x in read(OLD / "bank.csv")
    ]


# Piecewise ideal RLC model from r05/desk.py; parameterized threshold here.
def discharge(v, c, l, r, i, f, *, threshold, bypass=False):
    """Series L/R. C bank, with feed up to f clamped at v. Units V, A, us, uH, uF, uJ.
    Stop at first peak if it precedes isolation. Never count that peak as a cutoff.
    """
    from math import atan2, cos, sin, sqrt

    if bypass:
        return {"peak_A": v / r, "detected": False, "cut": False}
    assert 0 <= i < v / r and (f == 0 or i <= f < v / r)

    # While supply stays at v, i = v/r + (i0 - v/r) exp(-t*r/l).
    def reach(x):
        return -l / r * log((v - r * x) / (v - r * i))

    tc = reach(f) if f else 0
    mid = max(i, f)
    gamma = r / (2 * l)
    omega = sqrt(1 / (l * c) - gamma * gamma)
    a = mid - f
    slope = (v - r * mid) / l
    b = (slope + gamma * a) / omega
    peak_t = tc + atan2(slope, omega * a + gamma * b) / omega

    def state(t):
        if t <= tc:
            it = v / r + (i - v / r) * exp(-r * t / l)
            return it, v, v * (v * t - l * (it - i)) / r
        dt = t - tc
        cs, sn = cos(omega * dt), sin(omega * dt)
        it = f + exp(-gamma * dt) * (a * cs + b * sn)
        derivative = exp(-gamma * dt) * (slope * cs - (omega * a + gamma * b) * sn)
        vt = r * it + l * derivative
        fed = v * (v * tc - l * (mid - i)) / r + f * (
            r * (f * dt + c * (v - vt)) + l * (it - mid)
        )
        return it, vt, fed

    detected = state(peak_t)[0] >= threshold
    end = peak_t
    if detected:
        low, high = 0, peak_t
        for _ in range(52):
            h = (low + high) / 2
            if state(h)[0] >= threshold:
                high = h
            else:
                low = h
        end = min(peak_t, high + 2.5)
    it, vt, fed = state(end)
    e0 = 0.5 * (v * v * c + l * i * i)
    el = 0.5 * l * it * it
    ec = 0.5 * c * vt * vt
    dissipated = e0 + fed - el - ec
    return {
        "v": v,
        "c_uF": c,
        "L_uH": l,
        "R_ohm": r,
        "initial_A": i,
        "feed_limit_A": f,
        "detected": detected,
        "cut": end < peak_t,
        "end_us": end,
        "peak_A": it,
        "bank_V": vt,
        "start_uJ": e0,
        "fed_uJ": fed,
        "delivered_uJ": dissipated,
        "caught_uJ": el if end < peak_t else 0,
        "remaining_uJ": ec if end < peak_t else ec + el,
    }


def valid_start(
    reset_ok=True,
    ready_flag=True,
    wait_us=250,
    comp_ready=True,
    power=True,
    fault=False,
    raw_low=True,
):
    # Reject the stale READY symptom (VREF_ERR_01). Bits alone don't time a rail.
    # Inputs after off-only configuration, isolated self-test, and RIS checks.
    return all(
        (reset_ok, ready_flag, wait_us >= 200, comp_ready, power, not fault, raw_low)
    )


def contact_challenges():
    # Conditional ranges: OPA gain within 5%, input offset <=1mV,
    # post-gain residual <=8mV, lower-rail error clipped to at most 68mV.
    # These requirements, including the gain-32 range, need measurement.
    m = probe()
    ceiling = max(68, 32 * 1.05 * m["short_mV"]) + 8
    floor = 32 * 0.95 * m["load_min_mV"] - 8
    top = 32 * 1.05 * m["load_max_mV"] + 8
    jump = 2500 * 64 / 4096

    # One early short near the bottom swing, one load, one open. Recheck
    # the entire train on BOTH readers. A disagreement latches denial.
    def allowed(v):
        return 90 <= v <= 300

    def vote(a, b):
        return (
            all(all(map(allowed, q)) and max(q) - min(q) <= 16 for q in (a, b))
            and abs(sorted(a)[2] - sorted(b)[2]) <= 25
        )

    outcomes = []
    escapes = 0
    for base, side, j, s in product((68, 175, 2400), range(2), range(5), (-1, 1)):
        pair = [[base] * 5 for _ in SIDES]
        pair[side][j] = base + s * jump
        yes = vote(*pair)
        outcomes.append(yes)
        escapes += int(yes and base != 175)
    return {
        "direct_gap_mV": probe(error=5)["gap_mV"],
        "amplified_gap_mV": floor - ceiling,
        "amplified_low_mV": floor,
        "amplified_high_mV": top,
        "short_limit_mV": ceiling,
        "jump_mV": jump,
        "false_accept_single": allowed(68 + jump),
        "valid_probe": vote([175] * 5, [176] * 5),
        "coherent_jump_control": vote([68 + jump] * 5, [68 + jump] * 5),
        "single_jump_total": len(outcomes),
        "single_jump_refused": outcomes.count(False),
        "single_jump_escapes": escapes,
    }


def probe_codes(shift=64, *, stable=True, restored=True, sampled_comp=False):
    """Only while both poles, regulator and charge are inhibited. SLASEX6C p41.

    Worst 12-bit code at each reference corner, including rounding outward.
    The open test requires a separate measured 400 mV minimum (at OPA output).
    A coherent, repeated jump defeats the old per-train spread test.
    """
    from math import ceil, floor

    q = contact_challenges()

    def bounds(vmin, vmax):
        return (
            ceil(q["short_limit_mV"] * 4096 / vmin) + shift,
            floor(q["amplified_low_mV"] * 4096 / vmax),
            ceil(q["amplified_high_mV"] * 4096 / vmin),
            floor(400 * 4096 / vmax) - shift,
        )

    previous = bounds(2460, 2540)
    short, lo, hi, opened = bounds(1380, 1420)
    lower, upper = 310, 810

    def decide(train):
        return (
            stable
            and restored
            and not sampled_comp
            and len(train) == 5
            and lower <= min(train) <= max(train) <= upper
            and max(train) - min(train) <= 45
        )

    # A positive check for every nominal stable code, not necessarily for a
    # jumped healthy code. One refusal vetoes the whole attempted operation.
    return {
        "prior_gap_codes": previous[1] - previous[0],
        "short_high": short,
        "lower": lower,
        "load_low": lo,
        "load_high": hi,
        "upper": upper,
        "open_low": opened,
        "all_healthy_pass": all(decide([n] * 5) for n in range(lo, hi + 1)),
        "short_rejected": not any(decide([n] * 5) for n in range(short + 1)),
        "open_rejected": not any(decide([n] * 5) for n in range(opened, 4096)),
    }


def dual_charge():
    out = []
    for reason, weld in product(("temp", "source", "authA", "authB"), ("A", "B")):
        x = charge(reason, "none")
        conduction = bits(q == "1" or side == weld for side, q in zip(SIDES, x["stop"]))
        out.append(
            {
                "reason": reason,
                "weld": weld,
                "commands": x["stop"],
                "ideal_paths": conduction,
                "series_off": conduction != "11",
            }
        )
    return out


def substitutions():
    # Use physical socket interval endpoints, even forcing the other setting
    # at a disallowed pack voltage. No voltage claim for selector alias 10.
    good = [x for x in levels() if x["admit"] and x["pack"] == 4.1]
    rows = []
    for mode in ("draw", "preheat"):
        for accepted, wrong in product(CODES, good):
            if accepted == wrong["code"] or (mode == "preheat" and accepted != "00"):
                continue
            for loc in ("pos_min", "pos_max"):
                socket = wrong[loc]
                i = CODES.index(accepted)
                poles = (
                    launch(mode) if accepted == "00" else [Pole(side) for side in SIDES]
                )
                for p in poles:
                    if not p.active:
                        assert p.prepare(True, True, True)
                        p.launch(True)
                    p.observe(code=accepted, socket=GOAL[accepted] * 1.02)
                start = pair(poles)
                for p in poles:
                    p.observe(code=accepted, socket=socket)
                stop = pair(poles)
                for p in poles:
                    p.observe(code=accepted, socket=GOAL[accepted] * 1.02)
                    p.launch(True)
                rows.append(
                    {
                        "mode": mode,
                        "accepted": accepted,
                        "forced": wrong["code"],
                        "dummy": wrong["dummy"],
                        "sample": loc,
                        "V": socket,
                        "start": start,
                        "stop": stop,
                        "stale": pair(poles),
                        "class_cut": start == "11"
                        and stop == "00"
                        and (
                            socket < threshold(BOUNDS[i], -1)
                            or socket > threshold(BOUNDS[i + 1], 1)
                        ),
                    }
                )
    return rows
