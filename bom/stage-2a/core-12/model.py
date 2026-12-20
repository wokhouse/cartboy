"""Core 12: settled, powered commands and conditional analog ranges, not safety proof."""

from dataclasses import dataclass
from itertools import product
from math import exp, log


# Functional pin contract. Anonymous contacts are separate from placed components.
def check(n):
    for line in WIRES.splitlines():
        r, *pins = line.split()
        assert n[r] == pins, (r, n[r], pins)
    assert len(n) == len(WIRES.splitlines())


@dataclass
class State:
    fire: bool = False
    ce: bool = False
    window: bool = False
    charge: bool = False

    def edge(
        self,
        *,
        gate=False,
        permit=False,
        want=False,
        fire=False,
        cc1=False,
        cc2=False,
        usb=False,
        over=False,
        expiry=False,
        arm=False,
        ce=False,
        temp=False,
        freeze=False,
    ):
        # High denotes an asserted input or a detected stop, not a comparator pin voltage.
        # No implicit ordering of an asynchronous clear and a clock: clear wins here.
        clear = permit and gate and not (cc1 or cc2 or usb or over or expiry)
        ce_ok = arm and temp  # temp means a valid TS window, not just room air
        if not freeze:
            self.window = bool(
                clear and (self.window or (fire and not self.fire and gate))
            )
            self.charge = bool(ce_ok and (self.charge or (ce and not self.ce)))
        self.fire, self.ce = fire, ce
        return f"{int(self.window)}{int(want and self.window)}"


def challenge():
    active = {"gate": True, "permit": True, "want": True, "fire": True}
    s = State()
    checks = {"no_pressure": s.edge(**(active | {"gate": False})), "interrupt": {}}
    for k in ("gate", "cc1", "cc2", "usb", "over", "expiry", "permit", "reset"):
        s = State()
        start = s.edge(**active)
        fault = {} if k == "reset" else active | {k: k not in ("gate", "permit")}
        stopped = s.edge(**fault)
        # For reset the controller must hold all requests at zero until release.
        recovered = s.edge(gate=True) if k == "reset" else s.edge(**active)
        s.edge()
        fresh = s.edge(**active)
        checks["interrupt"][k] = [start, stopped, recovered, fresh]
    s = State()
    s.edge(**active)
    s.edge(**(active | {"expiry": True}))
    s.edge(**(active | {"fire": False}))
    checks["reclock_with_held_pressure"] = s.edge(**active)
    checks["package_freeze_after_release"] = s.edge(want=True, freeze=True)
    # At this cold stimulus the TS voltage never reaches even the smallest IC cold threshold.
    # A short on CE_N bypasses both Q1 and the cleared command. Not a measured current.
    checks["ce_short_at_cold"] = 18410 * 39.5e-6 < 0.9575
    p = State()
    q = {"arm": True, "ce": True, "temp": True, "usb": True}
    grant = []
    for x in [q, q | {"temp": False}, q, q | {"ce": False}, q]:
        p.edge(**x)
        grant.append(int(p.charge))
    assert grant == [1, 0, 0, 0, 1]
    checks["ce_grant"] = grant
    return checks


def screen():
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
    # One resistor at the bottom of a 100k/2.55k divider, four input loads, trial +/-3 mV.
    trips = []
    times = []
    for v, a, b, delta in product(rail, (0.99, 1.01), (0.999, 1.001), (-1, 1)):
        trip = (v / (100000 * a) + delta * 0.1e-6) / (1 / (100000 * a) + 1 / (2550 * b))
        trips.append((trip + delta * 0.003) / (0.03 * (1 - 0.01 * delta)))
    for v, j in product(rail, (-1, 1)):
        r = 1e5 * (1 + 0.01 * j)
        c = (26.4 if j > 0 else 15) * 1e-6
        drive = v - 0.1 - r * 5.1e-6 if j > 0 else v + r * 0.1e-6
        limit = v * (2 + 0.02 * j) / (3 + 0.01 * j) + j * 0.003
        assert drive > limit
        times.append(r * c * log((drive - (0 if j > 0 else 0.05)) / (drive - limit)))
    z["shunt_trip_A"] = [min(trips), max(trips)]
    z["timeout_s"] = [min(times), max(times)]
    z["ideal_off_timer_V_at_1p2s"] = 3.333 * exp(
        -1.2 / ((1 / (1 / 10100 + 1 / 101000)) * 26.4e-6)
    )
    # Controller does not bias the thermistor. U5 bias only with adapter. 3 mV comparator allowance.
    margins = {}
    for rt, kind in [(4850, "hot"), (10000, "room"), (18410, "cold")]:
        ms = []
        for v, rh, rm, rl, bias, leak, t in product(
            rail,
            (29700, 30300),
            (0.99 * 3320, 1.01 * 3320),
            (0.999 * 2550, 1.001 * 2550),
            (36.5, 39.5),
            (-0.1, 0.1),
            (0.99, 1.01),
        ):
            lo = v * rl / (rh + rm + rl)
            hi = v * (rm + rl) / (rh + rm + rl)
            pin = rt * t * (bias + leak) * 1e-6
            ms.append(
                {"hot": lo - pin, "cold": pin - hi, "room": min(pin - lo, hi - pin)}[
                    kind
                ]
                - 0.003
            )
        margins[kind] = min(ms)
    z["thermal_model_margins_V"] = margins
    z["charge_mA"] = [285000 / (820 * 1.01), 315000 / (820 * 0.99)]
    z["minimum_DPM_reserve_mA_at_50mA"] = 450 - z["charge_mA"][1] - 50
    z["default_source_margin_mA"] = (
        500 - 498 - 5.5 / 19.8
    )  # only the raw divider, other losses excluded
    z["output_uJ_at_26p4uF"] = 0.5 * 26.4 * levels[-1][-1] ** 2
    z["input_uJ_at_12uF"] = 0.5 * 12 * 4.2**2
    return z


WIRES = """U1 buck_en pg fb 0 sw drive_in
L1 sw out
C1 drive_in 0
C2 out 0
R1 out fb
R4 fb 0
C4 out fb
RN1 want window ce_clk fire_clk 0 0 0 0
U7 pack pack window pack 0 nc_ct drive_in drive_in 0
C16 pack 0
R22 out lead
R32 rsock 0
U3 clk sense_n boot fire_clk button v33 0 reset pack_adc cc1_adc cc2_adc red bus_adc charge_n sh_s lead_s want green blue gate ce_clk b a chg_arm tx rx permit dio
C6 v33 0
C7 v33 0
C8 reset 0
RN2 boot reset button gate 0 v33 v33 0
SW1 button button 0 0
RN3 red green blue ce_q ce_gate blue_a green_a red_a
D1 0 0 0 blue_a red_a green_a
U4 nc_tm gate v33 0
C9 v33 0
J1 0 usb nc_s2 cc1 nc_dm2 nc_dp1 nc_dm1 nc_dp2 nc_s1 cc2 usb 0 0 0 0 0
RN11 cc1 0 0 cc2 0 0 0 0
RN5 pack bat_s usb usb_s 0 usb_s 0 bat_s
C10 usb 0
U5 sys pack nc_stat2 ce_n 0 ts ilim iset nc_stat1 usb 0
R11 ilim 0
R12 iset 0
C11 sys 0
C12 pack 0
Q1 ce_gate 0 ce_n
J2 pack ts 0
RN4 ce_n ce_gate permit rsock sh_s 0 0 sys
U6 v33 lx2 0 lx1 sys sys sys sys 0 v33 0
C13 sys 0
C14 sys 0
C15 v33 0
L2 lx1 lx2
U8 ce_ok v33 ce_clk v33 ce_q charge_n 0 spent_n window v33 fire_clk gate clear v33
C17 v33 0
U10 clear clear v33 cc1 trip cc2 trip rsock trip third gate 0 clear clear
C19 v33 0
U12 clear clear v33 age two usb_s trip ts cold hot ts 0 ce_ok ce_ok
C24 v33 0
C32 age 0
R14 trip 0
RN6 v33 hi1 hi2 chg_arm ce_ok cold hi2 hi1
RN7 v33 two third permit clear 0 third two
RN9 a b v33 window age trip fb fb
RN10 lead lead_s spent_n chg_arm 0 sense_n 0 lead_s
U17 supply_ok cc1 cc1_adc supply_ok cc2 cc2_adc 0 pack_adc bat_s supply_ok bus_adc usb_s supply_ok v33
C35 v33 0
U18 supply_ok 0 v33 nc_delay v33 v33
C36 v33 0
RN13 cc1_adc cc2_adc pack_adc bus_adc 0 0 0 0
R18 out 0
Q2 spent_n 0 bleed
Q3 spent_n 0 buck_en
RN8 want v33 age buck_en 0 bleed supply_ok buck_en
R15 cold hot
R17 hot 0"""
