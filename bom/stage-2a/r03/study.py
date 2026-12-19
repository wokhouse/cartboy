"""r03: executable design calculations and transition contracts, not firmware or a device model."""

from dataclasses import dataclass
from itertools import product
from math import exp, log

MODES = ("draw", "preheat", "charge")
LEVELS = {"00": 2.559, "01": 2.865, "11": 3.171}
CORNERS = (0.99, 1.01)


def bounds(a):
    a = list(a)
    return min(a), max(a)


def source(c1, c2, grant, pg, v):
    # Restricted known source. Windows intentionally narrower than the attach bands.
    strong = lambda v: 0.78 <= v <= 1.10 or 1.44 <= v <= 1.92
    vacant = lambda v: 0 <= v <= 0.12
    return bool(
        grant
        and pg
        and 4.75 <= v <= 5.05
        and ((strong(c1) and vacant(c2)) or (strong(c2) and vacant(c1)))
    )


@dataclass
class InletLatch:
    blocked: bool = False
    present: bool = False

    def sample(self, v, pg, empty):
        if v < 0.2 and empty:
            self.blocked = self.present = False
            return False
        if v > 5.1 or (self.present and not pg):
            self.blocked = True
        if pg:
            self.present = True
        return bool(pg and 4.75 <= v <= 5.05 and not self.blocked)


def power():
    def limits(top, up, ib=(-1e-7, 1e-7), tol=CORNERS):
        return bounds(
            v * (1 + top * a / (10000 * b)) + i * top * a
            for v, a, b, i in product(
                (1.183, 1.223) if up else (1.076, 1.116), tol, tol, ib
            )
        )

    # 150 mA = proposed total V33 peak, including configuration; not measured.
    # 4.5 V protected minimum trial; 75% U6 efficiency floor as a requirement.
    # Housekeeping includes the protected-node ramp and an input-side reserve.
    aux = 0.150 * 3.333 / (0.75 * 4.5) + 0.020
    slew = 2000 / 4700
    startup = aux + 60e-6 * 2 * slew * 1000
    normal = aux + 0.498 + 0.045  # includes switched input inrush allowance
    vin = 4.75 - 0.045 * normal - 0.498 * (0.10 + 0.10) - 0.05
    return {
        "uv_up": limits(26100, True),
        "uv_down": limits(26100, False),
        "ov_up": limits(33200, True, tol=(0.996, 1.004)),
        "ov_down": limits(33200, False, tol=(0.996, 1.004)),
        "good_up": limits(26100, True, (-1e-7, 3e-7)),
        "after_trip_guarantee_V": limits(33200, False, tol=(0.996, 1.004))[0],
        "trip_overshoot_room_V": 5.5 - limits(33200, True, tol=(0.996, 1.004))[1],
        "pregrant_A": startup,
        "active_A": normal,
        "logic_min_V": 4.75 - 0.045 * startup - 0.10,
        "v33_min_V": 3.267,
        "reset_margin_V": 3.267 - 3.07 * 1.015 * 1.025,
        "slew_typ_V_ms": slew,
        "vin_min_V": vin,
        "tracking_headroom_V": vin - 4.1205 - 0.33,
        "charge_setting_hi_A": 330 / (680 * 0.99),
        "static_cv_margin_V": 4.2 - 4.1205,
        "bias_ideal_V": bounds(
            v * a / (a + b) for v, a, b in product([3.6, 5.5], CORNERS, CORNERS)
        ),
        "c6_stored_uJ": 0.5 * 4.7 * 1.2 * 5.5**2,
        "charge_shunt_signal_at_0p45_V": 0.45 * 0.01 * 50,
        "charge_shunt_offset_equivalent_A": 0.000015 / 0.01,
        "pack_logic_allowance_A": 0.15 * 3.333 / (0.75 * 3.30),
        "high_charge_loss_trial_W": (5.05 - 3.0) * 330 / (680 * 0.99),
    }


# NCP18XH103F03RB. Absolute R/T not guaranteed by B25/50 over the whole interval.
def nt(t, b=3380, r25=10000):
    return r25 * exp(b * (1 / (273.15 + t) - 1 / 298.15))


def nt_ratio(t):
    return nt(t) / (nt(t) + 33000)


TLO, THI = round(4095 * nt_ratio(38)), round(4095 * nt_ratio(17))


def therm_ok(codes, bond=True):
    return bond and len(codes) == 4 and all(TLO <= c <= THI for c in codes)


def thermal():
    out = []
    thresholds = []
    # 14 counts total residual path error after calibration, incl. leakage + reference return
    for t in (10, 17, 25, 38, 45):
        low, high = bounds(
            4095 * r / (r + 33000 * y) + err
            for x, y, z, err in product(CORNERS, (0.97, 1.03), (0.98, 1.03), (-14, 14))
            for r in [nt(t, 3380 * z, 10000 * x)]
        )
        out.append((t, low, high))
    for code in (THI, TLO):
        thresholds.append(
            bounds(
                1
                / (
                    1 / 298.15
                    + log(y * 33000 * (code - err) / (4095 - code + err) / (10000 * x))
                    / (3380 * z)
                )
                - 273.15
                for x, y, z, err in product(
                    CORNERS, (0.97, 1.03), (0.98, 1.03), (-14, 14)
                )
            )
        )
    return {
        "code_lo": TLO,
        "code_hi": THI,
        "corners": out,
        "thresholds_C": thresholds,
        "accept_25": TLO < out[2][1] < out[2][2] < THI,
        "reject_at_10_45": out[0][1] > THI and out[-1][2] < TLO,
        "max_operating_excitation_uA": 3.333
        / (33000 * 0.97 + nt(45, 3380 * 1.03, 9900))
        * 1e6,
        "max_self_heating_C": 3.333**2 / (4 * 33000 * 0.97) / 0.001,
        "mapping_budget_C": min(thresholds[0][0] - 10, 45 - thresholds[1][1]),
    }


def window(code, measured):
    # +/-1% of nominal total error allocation (use 0.8% allocation for proof), +/-4% digital admission.
    return code in LEVELS and abs(measured - LEVELS[code]) <= LEVELS[code] * 0.04


def loads():
    out = []
    for pack, r, code in product(
        (3.30, 3.60, 4.10), (1.30, 1.40, 1.50), (*LEVELS, "10")
    ):
        vreg = bounds(
            ref
            * (1 + 34800 * a * (1 / (10000 * b) + code.count("1") / (64900 * d + sw)))
            + 34800 * a * leak
            for ref, a, b, d, sw, leak in product(
                (0.594, 0.606),
                (0.997, 1.003),
                (0.997, 1.003),
                (0.997, 1.003),
                (0, 50),
                (-0.25e-6, 0.25e-6),
            )
        )
        v = tuple(v * r / (r + loss) for v, loss in zip(vreg, (0.085, 0.055)))
        nominal = 0.6 * (1 + 3.48 + code.count("1") * 34800 / 64900) * r / (r + 0.070)
        room = pack - vreg[1] - (v[1] / r + 0.050) * 0.140
        eligible = code in LEVELS and room >= 0.050 and window(code, nominal)
        out.append(
            {
                "pack": pack,
                "ohm": r,
                "code": code,
                "reg_min": vreg[0],
                "reg_max": vreg[1],
                "terminal_min": v[0],
                "terminal_max": v[1],
                "typ": nominal,
                "high_A": v[1] / r,
                "room_V": room,
                "eligible": eligible,
                "all_corners_in_inner_window": eligible
                and all(
                    window(code, x + e * LEVELS[code])
                    for x, e in product(v, (-0.008, 0.008))
                ),
            }
        )
    return out


def probe():
    # Injection switches upstream of two series 68-ohm limiters. At the connector, not via the buck.
    def span(rmin, rmax):
        return bounds(
            v * r / (r + 136 * k + sw) + e
            for v, r, k, sw, e in product(
                (3.267, 3.333), (rmin, rmax), CORNERS, (0, 0.4), (-0.005, 0.005)
            )
        )

    low, high = span(1.30, 1.50)
    w = (0.024, 0.043)
    return {
        "range_V": (low, high),
        "window_V": w,
        "accept_range": w[0] <= low <= high <= w[1],
        "reject_short": span(0, 0.5)[1] < w[0],
        "reject_open": span(10, 1e6)[0] > w[1],
        "accepted_possible_ohm": (
            (w[0] - 0.005) * 136 * 0.99 / (3.333 - w[0] + 0.005),
            (w[1] + 0.005) * (136 * 1.01 + 0.4) / (3.267 - w[1] - 0.005),
        ),
        "worst_one_R_short_mA": 3333 / (68 * 0.99),
        "max_load_uJ_one_R_short": 0.002
        * 1.50
        * (3.333 / (68 * 0.99 + 1.50)) ** 2
        * 1e6,
        "remaining_R_W": 3.333**2 / (68 * 0.99),
    }


def timing():
    # Use one crystal oscillator, not a frequency claim for the -4 internal oscillator.
    lo = 12e6 * (1 - 0.001)
    hi = 12e6 * (1 + 0.001)
    return {
        "earliest_s": 6000000 / hi,
        "latest_s": 6000000 / lo,
        "scan_us": 1000000 * 16 * 48 / lo,
        "slow_bank_us": 1000000 * 16 * 48 * 8 / lo,
        "heartbeat_ms": 24000 / lo * 1000,
        "fram_byte_us": 8 * 6 / lo * 1e6,
        "settle_12bit_ns": log(8192) * 600 * 30e-12 * 1e9,
        "track_ns": 3e9 / hi,
        "max_sw_pull_V": (309 + 10 + 1) * 1e-6 * 1000 * 1.01,
    }


def shorts():
    # Assumptions beyond TI's specified test points are pass/fail requirements.
    # Includes 2% total shunt and limit-resistance budgets, 0.2% gain, 0.3mV RTI.
    rng = bounds(
        ((i * 20500 * rl + cmp) / (20 * g) + offset) / (0.030 * rs)
        for i, rl, cmp, g, offset, rs in product(
            (79.2e-6, 80.8e-6),
            (0.996, 1.004),
            (-0.0035, 0.0035),
            (0.998, 1.002),
            (-0.00030, 0.00030),
            (0.98, 1.02),
        )
    )
    # Proposed allocation ONLY. No substitution of a steady trip point for prospective fault current.
    times = (3, 2, 15)
    peak = 10
    ceiling = 50
    return {
        "trip_A": rng,
        "valid_A_max": max(a["high_A"] for a in loads()),
        "candidate_stop_us": sum(times),
        "proposed_ceiling_us": ceiling,
        "hardware_pass": False,
        "worst_shunt_W_at_trip": rng[1] ** 2 * 0.0306,
        "input_screen_A": peak,
        "cap_bank_uJ": 0.5 * 24 * 4.2**2,
        "mid_uJ": 0.5 * 0.1 * 4.2**2,
        "tail_uJ": 0.5 * 0.10 * 4.2**2,
        "magnet_uJ": 0.5 * 0.47 * 1.2 * peak**2,
        "trial_converter_A": peak,
        "capacitive_peak_envelope_A": 4.2 / 0.0294,
        "gate_charge_us": 14.1e-3 * 220 * 1.01 / 0.65,
        "gate_pull_W": 4.2**2 / (220 * 0.99),
        "cap_only_I2t_A2s": 0.5 * 24.2e-6 * 4.2**2 / 0.0294,
        "trial_total_uJ": 4.2 * peak * ceiling
        + 0.5 * (24 + 0.1 + 0.10) * 4.2**2
        + 0.5 * 0.47 * 1.2 * peak**2,
        "bank_to_50mV_ms": 1.01 * 1000 * 24e-3 * log(4.2 / 0.05),
        "socket_to_50mV_ms": 1.01 * 10000 * 0.1e-3 * log(4.2 / 0.05),
    }


# Each lane can remove current. These are Boolean conduction paths, not current readings.
def commands(mode, go, weld_a=False, weld_b=False, ce_low=False):
    a, b = bool(go or weld_a), bool(go or weld_b)
    if mode == "charge":
        # feed A, feed B, requested CE_N, sustained power opportunity
        ce_n = not (go or ce_low)
        return a, b, ce_n, a and b and not ce_n
    return a, b, not go, a and b


# All records must agree. A sole valid or old record cannot grant boot.
CLEAN = bytes.fromhex("c33c6996 5aa50ff0")
DIRTY = bytes(x ^ 255 for x in CLEAN)


def acceptable(j):
    return j == CLEAN


@dataclass
class Guard:
    journal: bytes = CLEAN
    state: str = "locked"
    mode: str = ""
    released: bool = False
    elapsed: int = 0
    service_seen: bool = False
    code: str = "00"
    bug: str = ""

    def __post_init__(self):
        if not acceptable(self.journal):
            self.state = "service"

    @property
    def locked_out(self):
        return self.state == "service"

    @property
    def live(self):
        return self.state == "running"

    def idle(self, at_rest=True, low=True):
        self.released = bool(at_rest and low and self.state in ("locked", "wait"))
        return self.released

    def commit(
        self,
        mode,
        code="00",
        contact=True,
        room=True,
        valid=True,
        edge=True,
        proof=True,
    ):
        # edge = fresh unlock/grant at rest. Not supplied by a continuously high request.
        if not (
            self.released
            and edge
            and self.state in ("locked", "wait")
            and acceptable(self.journal)
        ):
            return False
        self.released = False
        if not (
            valid
            and mode in MODES
            and code in LEVELS
            and room
            and (mode != "preheat" or code == "00")
        ):
            return False
        if self.bug != "late":
            self.journal = DIRTY
        if not proof:
            self.state = "service"
            return False
        self.mode = mode
        self.code = code
        self.elapsed = 0
        self.state = "armed"
        if mode != "charge" and not contact:
            self.stop("normal")
            return False
        return True

    def start(
        self,
        mode,
        edge=True,
        contact=True,
        pressure=None,
        source_ok=True,
        empty=True,
        room=True,
        permit=True,
    ):
        if pressure is None:
            pressure = mode == "draw"
        if self.state != "armed":
            return False
        if not (
            edge
            and mode == self.mode
            and permit
            and (
                source_ok and not empty
                if mode == "charge"
                else empty
                and room
                and (contact or self.bug == "blind")
                and pressure == (mode == "draw")
            )
        ):
            self.stop("normal")
            return False
        self.state = "running"
        return True

    def check(
        self,
        overcurrent=False,
        thermal=True,
        bond=True,
        readable=True,
        level=None,
        contact=True,
        room=True,
        cable1=False,
        cable2=False,
        grant=True,
        cc=True,
        pg=True,
        req=None,
        pressure=None,
        peer=True,
        cancel=False,
        home=True,
        sense=True,
        clock=True,
        reset=False,
        selector=None,
    ):
        if self.state not in ("running", "armed"):
            if self.journal == DIRTY and (
                overcurrent
                or reset
                or not (thermal and bond and readable and sense and clock)
            ):
                self.stop("severe")
            return
        heat = self.mode != "charge"
        if (
            overcurrent
            or not (thermal and bond and readable and sense and clock)
            or reset
        ):
            self.stop("severe")
            return
        if heat and (
            (
                level is not None
                and self.bug != "pgonly"
                and not window(self.code, level)
            )
            or (selector is not None and selector != self.code)
        ):
            self.stop("severe")
            return
        if not heat and (not (grant and cc and pg) or not home):
            self.stop("detach")
            return
        if heat and (
            cable1 or cable2 or not room or (not contact and self.bug != "blind")
        ):
            self.stop("locked")
            return
        if (
            (req is not None and req != self.mode and self.bug != "transfer")
            or cancel
            or (self.mode == "preheat" and not peer)
            or (
                self.live
                and heat
                and pressure is not None
                and pressure != (self.mode == "draw")
            )
        ):
            self.stop("normal")

    def observe(self, a, b, miss="none", ticks=1):
        # Non-reloadable deadline starts on first internal attempt, earlier than either tap.
        watching = (a and miss != "A") or (b and miss != "B")
        if self.bug == "single":
            watching = a and miss != "A"
        else:
            watching = watching or self.live
        if self.live and watching:
            self.elapsed += ticks
            if self.elapsed >= (
                6_000_000 if self.mode != "charge" else 12_000_000 * 5 * 3600
            ):
                self.stop("timeout")

    def stop(self, why):
        if self.state == "service":
            return
        if why == "severe":
            self.state = "service"
            self.journal = DIRTY
        elif self.state in ("running", "armed"):
            self.state = why
        self.released = False

    def finish(self, off, low=True, detached=False):
        # off is independent physical feedback, sustained for the whole dwell, not EN.
        if self.state not in ("normal", "timeout", "locked", "detach") or (
            self.state == "detach" and not detached
        ):
            return False
        if not (off and low) and self.bug != "early":
            return False
        self.journal = CLEAN
        self.state = (
            "wait" if self.state == "normal" and self.mode != "charge" else "locked"
        )
        self.released = self.bug == "reuse"
        return True

    def reboot(self):
        return Guard(self.journal, bug=self.bug)

    def service(self, pressed, safe, local=True):
        if not self.locked_out or not local or not safe:
            self.service_seen = False
            return False
        if not pressed:
            self.service_seen = True
            return False
        if not self.service_seen and self.bug != "strap":
            return False
        self.journal = CLEAN
        self.state = "locked"
        self.service_seen = False
        return True


def running(mode, code="00", bug=""):
    x = Guard(bug=bug)
    assert x.idle() and x.commit(mode, code) and x.start(mode, empty=mode != "charge")
    return x


def journal_test():
    # Byte cuts + all 256 values of one torn byte. No claims about arbitrary multi-byte corruption.
    cases = 0
    clean_boot = 0
    for old, new in ((CLEAN, DIRTY), (DIRTY, CLEAN)):
        for i, v in product(range(8), range(256)):
            j = new[:i] + bytes([v]) + old[i + 1 :]
            y = Guard(j)
            cases += 1
            if not y.locked_out:
                clean_boot += 1
                assert j == CLEAN and (
                    (old == CLEAN and i == 0) or (new == CLEAN and i == 7)
                )
            assert not y.live and not y.commit("draw")
    for mask in range(256):
        j = bytes(DIRTY[i] if mask >> i & 1 else CLEAN[i] for i in range(8))
        assert acceptable(j) == (mask == 0)
        cases += 1
    for i in range(64):
        j = bytearray(DIRTY)
        j[i // 8] ^= 1 << (i % 8)
        assert Guard(bytes(j)).locked_out
        cases += 1
    for mode in MODES:
        x = running(mode)
        assert x.reboot().locked_out
        x.stop("severe")
        assert x.reboot().locked_out and not x.finish(True)
    return {
        "cases": cases,
        "clean_endpoints_in_byte_cuts": clean_boot,
        "normal_boot": not Guard().locked_out,
        "fall_us_per_V": 30 / 0.15,
        "reset_to_2p7_us": (3.07 * 0.985 - 2.7) * 30 / 0.15,
        "proposed_cs_margin_us": (3.07 * 0.985 - 2.7) * 30 / 0.15 - 40 - 2 - 0.4,
    }


def trials():
    rows = []

    def logcase(x, name, ok):
        rows.append(
            {
                "mode": x.mode,
                "code": x.code,
                "test": name,
                "state": x.state,
                "record": x.journal.hex(),
                "commands": "11" if x.live else "00",
                "ok": bool(ok),
            }
        )

    for mode, code in [("draw", c) for c in LEVELS] + [
        ("preheat", "00"),
        ("charge", "00"),
    ]:
        heat = mode != "charge"
        x = running(mode, code)
        logcase(x, "fresh", x.live)
        x.stop("normal")
        logcase(x, "command off not proof", not x.finish(False) and not x.live)
        logcase(x, "held high", not x.finish(True, False))
        logcase(x, "zero dwell", x.finish(True))
        logcase(x, "no implicit credit", not x.commit(mode))
        logcase(x, "new release and edge", x.idle() and x.commit(mode, code))
        seq = [
            ("overcurrent", True),
            ("bond", False),
            ("thermal", False),
            ("readable", False),
            ("sense", False),
            ("reset", True),
            ("clock", False),
            ("cancel", True),
            ("req", "both"),
            ("req", "none"),
        ]
        if heat:
            seq += [
                ("cable1", True),
                ("cable2", True),
                ("contact", False),
                ("room", False),
                ("pressure", mode != "draw"),
                ("req", "draw" if mode == "preheat" else "preheat"),
                ("selector", "10"),
            ]
            if mode == "preheat":
                seq.append(("peer", False))
            seq += [("level", v) for c, v in LEVELS.items() if c != code]
        else:
            seq += [("grant", False), ("cc", False), ("pg", False), ("home", False)]
        for key, value in seq:
            x = running(mode, code)
            x.check(**{key: value})
            x.check()
            logcase(
                x,
                f"{key}={value}, recover held",
                not x.live and not x.start(mode, empty=heat) and not x.commit(mode),
            )
        for a, b, f in product((0, 1), (0, 1), ("none", "A", "B")):
            x = running(mode, code)
            x.observe(a, b, f, 12_000_000 * 5 * 3600 if not heat else 6_000_000)
            logcase(x, f"taps={a}{b} lost={f}", x.state == "timeout" and not x.live)
        for side in ("A", "B"):
            x = running(mode, code)
            x.stop("severe")
            a = side == "A"
            b = not a
            logcase(
                x,
                "one permissive " + side,
                not commands(mode, 0, a, b, a)[-1] and x.reboot().locked_out,
            )
        if heat:
            x = Guard()
            x.idle()
            x.commit(mode, code)
            x.check(contact=False)
            logcase(x, "lost while armed", not x.start(mode))
            x = Guard()
            x.idle()
            x.commit(mode, code)
            logcase(x, "lost at edge", not x.start(mode, contact=False))
        else:
            x = running(mode)
            x.check(pg=False)
            logcase(
                x,
                "return without unplug",
                not x.finish(True) and not x.start(mode, empty=False),
            )
            logcase(
                x,
                "proved unplug",
                x.finish(True, detached=True) and x.state == "locked",
            )
    return rows


def mutations():
    def fails(kind, bug):
        x = Guard(bug=bug)
        x.idle()
        x.commit("draw", "01")
        if kind == "blind":
            return x.start("draw", contact=False)
        x.start("draw")
        if kind == "late":
            return not x.reboot().locked_out
        if kind == "transfer":
            x.check(req="preheat")
            return x.live
        if kind == "single":
            x.observe(True, True, "A", 6_000_000)
            return x.live
        if kind == "pgonly":
            x.check(level=LEVELS["11"])
            return x.live
        if kind == "strap":
            return x.reboot().service(True, True)
        x.stop("normal")
        if kind == "early":
            return x.finish(False)
        x.finish(True)
        return x.commit("draw")

    return {
        k: not fails(k, "") and fails(k, k)
        for k in (
            "blind",
            "late",
            "transfer",
            "single",
            "pgonly",
            "strap",
            "early",
            "reuse",
        )
    }


def transients():
    """Closed-form ideal worst-fed first-order RC step, not a SPICE model or SOA proof."""
    rows = []
    for vb, c, rg, amp, dt, defeat in product(
        (2.70, 3.42, 4.20),
        (10.0, 24.0),
        (0.0, 0.025, 0.050),
        (0.0, 6.4, 10.0),
        (20.0, 50.0),
        ("A", "B", "none"),
    ):
        r = 0.0294 + rg
        tau = r * c
        i0 = vb / r
        # C dv/dt = Iin - v/R; t and tau in us. Positive current convention.
        diff = i0 - amp
        iend = amp + diff * exp(-dt / tau)
        i2t = (
            amp**2 * dt
            + 2 * amp * diff * tau * (1 - exp(-dt / tau))
            + diff**2 * tau / 2 * (1 - exp(-2 * dt / tau))
        ) * 1e-6
        _a, _b, _, live = commands("draw", False, defeat == "A", defeat == "B")
        rows.append(
            {
                "v": vb,
                "c_uF": c,
                "other_R": rg,
                "illustrative_feed_A": amp,
                "open_us": dt,
                "weld": defeat,
                "first_A": i0,
                "before_cut_A": iend,
                "I2t_A2s": i2t,
                "shunt_uJ": 1e6 * i2t * 0.0294,
                "pole_path_after_cut": live,
                "passes_6A_screen": i0 <= 6.0,
                "exceeds_linear_sense": i0 * 0.0294 > 0.250,
                "physical_result": "unmeasured",
            }
        )
    return rows


def summary():
    rows = loads()
    rc = transients()
    eligible = [t for t in rows if t["eligible"]]
    voltage = {}
    for k, n in LEVELS.items():
        v = [t for t in rows if t["code"] == k]
        voltage[k] = {
            "inner": (0.96 * n, 1.04 * n),
            "outer": (0.95 * n, 1.05 * n),
            "terminal": (
                min(a["terminal_min"] for a in v),
                max(a["terminal_max"] for a in v),
            ),
            "room_min": min(a["room_V"] for a in v),
            "eligible": sum(r["eligible"] for r in v),
        }
    valid_reg = min(r["reg_min"] for r in eligible)
    worst_i = max(r["high_A"] for r in eligible)
    return {
        "ts_secondary": ts_secondary(),
        "schedule": schedule(),
        "integrated": integration_cases(),
        "power": power(),
        "thermal": thermal(),
        "timing": timing(),
        "journal": journal_test(),
        "probe": probe(),
        "current": shorts(),
        "levels": voltage,
        "valid": len(eligible),
        "gate2_V_min": valid_reg - (worst_i + 0.025) * 0.020 - 0.010,
        "electrical_max_W": max(r["terminal_max"] ** 2 / r["ohm"] for r in eligible),
        "load_logic_peak_trial_A": max(
            r["terminal_max"] ** 2 / (r["ohm"] * 0.80 * r["pack"])
            + power()["pack_logic_allowance_A"]
            + 0.05
            for r in eligible
        ),
        "corners_proved": sum(r["all_corners_in_inner_window"] for r in rows),
        "rc_trials": len(rc),
        "rc_6A_exceed": sum(not r["passes_6A_screen"] for r in rc),
        "rc_max_shunt_uJ": max(r["shunt_uJ"] for r in rc),
        "rc_max_I2t": max(r["I2t_A2s"] for r in rc),
        "rc_out_of_sense_range": sum(r["exceeds_linear_sense"] for r in rc),
        "transition_trials": len(trials()),
        "mutations_detected": mutations(),
    }


# independent combinational cut budget, not an HDL description or netlist
@dataclass
class Pins:
    run_a: bool = False
    run_b: bool = False
    probe_a: bool = False
    probe_b: bool = False
    reg: bool = False
    a_feed: bool = False
    b_feed: bool = False
    ce: bool = False
    empty_a: bool = True
    empty_b: bool = True
    reset_ok: bool = True
    oc_ok: bool = True
    pg: bool = False
    time_live: bool = False
    charge_live: bool = False

    def levels(self):
        return (
            self.run_a and self.empty_a and self.oc_ok and self.time_live,
            self.run_b and self.empty_b and self.oc_ok and self.reset_ok,
            self.reg and self.time_live,
            self.probe_a and self.empty_a,
            self.probe_b and self.empty_b,
            self.a_feed and self.charge_live and self.pg,
            self.b_feed and self.pg,
            not self.ce,
        )


def logic_trials():
    n = 0
    for args in product((False, True), repeat=15):
        p = Pins(*args)
        a, b, reg, x, y, f, g, _ce = p.levels()
        n += 1
        if not (p.empty_a and p.empty_b):
            assert not (a and b or x and y)
        if not p.oc_ok:
            assert not a and not b
        if not p.pg:
            assert not f and not g
        if not p.reset_ok:
            assert not b
        if not p.time_live:
            assert not a and not reg
        if not p.charge_live:
            assert not f
        # A simultaneous charge/run request is blocked by the guard protocol,
        # NOT by the bare truth table with unconstrained grant outputs.
    return n


def traces():
    rows = []

    def note(test, step, p, proof, guard):
        q = p.levels()
        a, b, _r, x, y, f, g, _c = q
        assert not ((a and b or x and y) and f and g)
        rows.append(
            {
                "test": test,
                "step": step,
                "AB_REG_PROBEab_FEEDab_CEn": "".join(str(int(i)) for i in q),
                "guard": guard.state,
                "record": "deny" if guard.journal != CLEAN else "clean",
                "observation_required": proof,
            }
        )

    for mode in MODES:
        x = Guard()
        p = Pins()
        p.empty_a = p.empty_b = mode != "charge"
        if mode == "charge":
            p.pg = True
        note(
            mode,
            "cold locked",
            p,
            "logic via protected bus if pack depleted, none via charge feed",
            x,
        )
        assert x.idle() and x.commit(mode)
        note(mode, "precommit", p, "two verified dirty reads; modes cannot overlap", x)
        if mode == "charge":
            assert x.start(mode, empty=False)
            p.a_feed = p.charge_live = True
            note(mode, "A only", p, "check isolated B does not pass current", x)
            p.b_feed = True
            note(
                mode,
                "bias",
                p,
                "verify CE high, TS band and no current before CE request",
                x,
            )
            p.ce = True
            note(
                mode, "charge", p, "positive signed current or classified completion", x
            )
            x.check(cc=False)
            p.charge_live = p.b_feed = False
            note(
                mode, "Rp loss, A and CE hung", p, "both feeds open even with low CE", x
            )
            x.check()
            note(mode, "Rp recovered requests held", p, "no pulse allowed", x)
            p.pg = p.a_feed = p.ce = False
            p.empty_a = p.empty_b = True
            assert x.finish(True, detached=True)
            note(mode, "measured zero, unplug", p, "new authorization required", x)
        else:
            assert x.start(mode)
            p.reg = p.time_live = True
            note(
                mode,
                "unloaded qualification",
                p,
                "gate off, verify Vreg and PG, no terminal voltage",
                x,
            )
            p.probe_a = p.probe_b = True
            note(mode, "contact", p, "valid resistance at both terminals", x)
            p.probe_a = p.probe_b = False
            p.run_a = p.run_b = True
            note(
                mode, "both lanes commanded", p, "check both taps and loaded window", x
            )
            x.observe(True, True, "A", 6_000_000)
            p.time_live = p.run_b = p.probe_b = False
            note(
                mode,
                "hard deadline with A held, A tap lost",
                p,
                "measure zero; one missing observer also trips discrepancy logic",
                x,
            )
            p.run_a = p.reg = False
            assert x.finish(True)
            note(
                mode, "off proof and request released", p, "locked, not a new grant", x
            )
    return rows


def off_ok(
    poles=False,
    rail=0,
    terminal=0,
    load_a=0,
    charge_a=0,
    timems=120,
    valid=True,
    vfeed=0,
    pending=False,
):
    # Tentative instrument floors. Not proof of actual zero or safe off-current.
    return (
        valid
        and not poles
        and not pending
        and timems >= 120
        and abs(rail) < 0.05
        and abs(terminal) < 0.05
        and abs(vfeed) < 0.10
        and abs(load_a) < 0.075
        and charge_a < 0.015
    )


def loaded_ok(code, selector, volts, amps):
    return (
        code == selector
        and window(code, volts)
        and 0 < amps < 2.60
        and 1.20 <= volts / amps <= 1.62
    )


def charging_ok(c1, c2, grant, pg, volts, zones, shoe, valid, ts_ok, i_before):
    return (
        valid
        and shoe
        and source(c1, c2, grant, pg, volts)
        and therm_ok(zones)
        and 0.255 <= ts_ok <= 0.510
        and i_before < 0.015
    )


def schedule():
    # 8 inputs; three overlapping priorities. Each pair discards the first sample.
    seq = []
    for aux in ("bank", "pack", "current", "slow", "feed", "cell_i", "bank", "current"):
        seq += ["plus", "plus", "return", "return", aux, aux]
    f = 12e6 * 0.999
    t = 16 / f * 1e6
    return {
        "frames": len(seq),
        "vplus_interval_us": 6 * t,
        "adc_result_extra_us": 2 * t,
        "collapse_path_us": 8 * t + 2 + 15,
        "pg_screen_us": 20 + 2 + 15,
        "slow_cycle_us": 8 * len(seq) * t,
        "bus_peak_byte_rate": f / 6 / 8,
    }


def integration_cases():
    checked = 0
    aborted = 0
    for code in LEVELS:
        for sel, v, i, pressure in product(
            (*LEVELS, "10"),
            LEVELS.values(),
            (0, 0.1, v_nom(code) / 1.4, 3.5),
            (False, True),
        ):
            x = running("draw", code)
            seen = loaded_ok(code, sel, v, i)
            x.check(selector=sel, level=v, contact=seen, pressure=pressure)
            if x.live:
                assert (
                    sel == code
                    and v == v_nom(code)
                    and i == v_nom(code) / 1.4
                    and pressure
                )
            else:
                aborted += 1
            checked += 1
    for high, low in product((False, True), repeat=2):
        x = running("charge")
        x.check(grant=high, cc=low)
        if not (high and low):
            assert not x.finish(off_ok(), detached=False)
            assert not x.start("charge", empty=False)
            aborted += 1
        else:
            assert x.live
        checked += 1
    return {"examined": checked, "denied": aborted}


def v_nom(c):
    return LEVELS[c]


def ts_secondary():
    # Biased TS is independent of the divider on J2, not independent of the ADC/scanner.
    band = (0.255, 0.510)
    limits = []
    for th in reversed(band):
        limits.append(
            bounds(
                1 / (1 / 298.15 + log((th - e) / (i * 1e-6 * 1e4 * x)) / (3380 * y))
                - 273.15
                for x, y, i, e in product(
                    CORNERS, (0.98, 1.03), (36.5, 39.5), (-0.010, 0.010)
                )
            )
        )
    return {
        "band_V": band,
        "temperature_limits_C": limits,
        "mapping_budget_C": min(limits[0][0] - 10, 45 - limits[1][1]),
    }
