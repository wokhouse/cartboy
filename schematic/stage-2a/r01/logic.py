"""Settled gate replay from the KiCad terminal partition. Analog inputs are stimuli.
Clocks sample after combinational settlement. Not propagation or pulse evidence.
"""

import csv
import json
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path


class Circuit:
    def __init__(self, folder):
        self.pins = defaultdict(dict)
        self.out = defaultdict(list)
        self.gates = []
        self.ff = []
        with (folder / "terminals.csv").open() as f:
            for r in csv.DictReader(f):
                ref, num = r["ref.pin"].split(".")
                self.pins[ref][int(num) if num.isdigit() else num] = r["net"]
                if r["type"] == "output" and r["net"] != "-":
                    self.out[ref].append(r["net"])
        with (folder / "positions.csv").open() as f:
            for r in csv.DictReader(f):
                m = r["MPN"]
                ref = r["ref"]
                p = self.pins[ref]
                if not m.startswith("SN74HC"):
                    continue
                assert p[16 if "157" in m or "153" in m else 14] == "V33"

                def gate(kind, y, *xx, p=p):
                    if p[y] != "-":
                        self.gates.append((kind, p[y], [p[k] for k in xx]))

                if "74HCS74" in m:
                    for clr, d, clk, pre, q, nq in [
                        (1, 2, 3, 4, 5, 6),
                        (13, 12, 11, 10, 9, 8),
                    ]:
                        assert p[pre] == "V33"
                        self.ff.append(tuple(p[i] for i in (clr, d, clk, q, nq)))
                elif "153" in m:
                    gate("mux", 7, 1, 14, 2, 6, 5, 4, 3)
                    gate("mux", 9, 15, 14, 2, 10, 11, 12, 13)
                elif "157" in m:
                    for y, lo, hi in [(4, 2, 3), (7, 5, 6), (9, 11, 10), (12, 14, 13)]:
                        gate("mux", y, 15, 1, 8, lo, hi)
                elif "HCS14" in m:
                    for y, x in [(2, 1), (4, 3), (6, 5), (8, 9), (10, 11), (12, 13)]:
                        gate("not", y, x)
                elif "HCS21" in m:
                    gate("and", 6, 1, 2, 4, 5)
                    gate("and", 8, 9, 10, 12, 13)
                elif "HCS11" in m:
                    gate("and", 12, 1, 2, 13)
                    gate("and", 6, 3, 4, 5)
                    gate("and", 8, 9, 10, 11)
                else:
                    op = {"08": "and", "32": "or", "86": "xor"}[m[7:9]]
                    for y, l, h in [(3, 1, 2), (6, 4, 5), (8, 9, 10), (11, 12, 13)]:
                        gate(op, y, l, h)
        self.drivers = {y for _, y, _ in self.gates} | {
            y for *_, q, nq in self.ff for y in [q, nq] if y != "-"
        }
        self.external = (
            {x for _, _, ins in self.gates for x in ins}
            | {x for c, d, k, _, _ in self.ff for x in (c, d, k)}
        ) - self.drivers
        order = []
        known = set(self.external) | {y for *_, q, nq in self.ff for y in (q, nq)}
        left = self.gates[:]
        while left:
            ready = [z for z in left if set(z[2]) <= known]
            assert ready, ("combinational loop", [z[1] for z in left])
            for z in ready:
                order.append(z)
                known.add(z[1])
                left.remove(z)
        self.gates = order

    def init(self, **kw):
        self.state = [0] * len(self.ff)
        self.prev = [0] * len(self.ff)
        self.force = {}
        lo = [
            "GND",
            "DRAW_REQ",
            "PRE_REQ",
            "REARM",
            "SESSION",
            "CHG_REQ",
            "SVKEY",
            "GATE",
            "RESET_N",
            "RAW0",
            "RAW1",
            "SETTLED",
            "RAW_OK",
            "DC_OK",
            "INLET_PG",
            "TS_DELAY",
            "TS_COLD_OK",
            "TS_HOT_OK",
            "CC1LA",
            "CC1LB",
            "CC2LA",
            "CC2LB",
            "ABOVE_MIN",
            "W0L",
            "W1L",
            "W2L",
        ]
        hi = [
            "D2_EMPTY",
            "P2_EMPTY",
            "D_ALT",
            "P_ALT",
            "V33",
            "ALERT_N",
            "AMB1",
            "AMB2",
            "BELOW_MAX",
            "B_UP",
            "B_DOWN",
            "CASE_C",
            "CASE_H",
            "CC1HA",
            "CC1HB",
            "CC2HA",
            "CC2HB",
            "CELL1",
            "CELL2",
            "DC_REST",
            "FREE_A",
            "FREE_B",
            "HIGH_ROOM",
            "IN_REST",
            "LONG_OK",
            "OUT_TMP",
            "PERSIST",
            "PORT_C",
            "PORT_H",
            "PR_ABOVE",
            "PR_BELOW",
            "REG_REST",
            "REST_D",
            "REST_P",
            "SOC_REST",
            "TIME_D",
            "TIME_P",
            "W0H",
            "W1H",
            "W2H",
        ]
        self.env: dict[str, int] = {**dict.fromkeys(lo, 0), **dict.fromkeys(hi, 1)}
        assert set(self.env) == self.external, set(self.env) ^ self.external
        self.step(**kw)
        self.step(RESET_N=1)
        return self

    def step(self, **kw):
        assert kw.keys() <= self.external, kw.keys() - self.external
        self.env.update(kw)
        for _ in range(20):
            v = self.env.copy()
            for state, (_, _, _, q, nq) in zip(self.state, self.ff):
                for name, b in [(q, state), (nq, 1 - state)]:
                    if name != "-":
                        v[name] = self.force.get(name, b)
            for kind, y, ins in self.gates:
                xs = [v[k] for k in ins]
                if kind == "not":
                    val = not xs[0]
                elif kind == "or":
                    val = any(xs)
                elif kind == "and":
                    val = all(xs)
                elif kind == "xor":
                    val = xs[0] != xs[1]
                elif kind == "mux":
                    val = 0 if xs[0] else xs[3 + xs[1] + 2 * xs[2]]
                else:
                    raise ValueError(kind)
                v[y] = self.force.get(y, int(val))
            next_state = []
            for i, (clear, d, clk, q, nq) in enumerate(self.ff):
                rise = v[clk] and not self.prev[i]
                self.prev[i] = v[clk]
                next_state.append(
                    0 if not v[clear] else v[d] if rise else self.state[i]
                )
            if next_state == self.state:
                self.v = v
                return self.bits("DRIVE_A DRIVE_B ISO_ON")
            self.state = next_state
        raise ValueError("nonsettling gate model")

    def bits(self, names):
        return "".join(str(self.v[s]) for s in names.split())

    def armed(self, code=0, **kw):
        self.init(**kw)
        self.step(SESSION=1, RAW0=code & 1, RAW1=code >> 1)
        self.step(REARM=1)
        self.step(REARM=0)
        return self

    def start(self, mode="draw"):
        if mode == "draw":
            self.step(GATE=1)
            return self.step(DRAW_REQ=1)
        return self.step(PRE_REQ=1)


HERE = Path(__file__).resolve().parent


def run(folder=HERE):
    assert __debug__
    a = Circuit(folder)
    log: dict = {"modeled_DFFs": len(a.ff), "modeled_gates": len(a.gates)}
    a.armed()
    a.step(PR_ABOVE=0, PERSIST=0)
    assert a.start() == "000", "contact lost after arm"
    for mode in ["draw", "preheat"]:
        a.armed()
        a.force = {"WATCH": 0}
        assert a.start(mode) == "111"
        assert a.v["WATCH_ALT"], "stalled timer must have independent drive"
        assert a.step(**{("D_ALT" if mode == "draw" else "P_ALT"): 0}) == "000"
        assert a.v["HARD"]
        log[mode] = a.armed().start(mode)
        assert log[mode] == "111"
        for signal in [
            "FREE_A",
            "FREE_B",
            "RESET_N",
            "CELL1",
            "PORT_H",
            "ALERT_N",
            "B_UP",
            "TIME_D",
            "LONG_OK",
            "BELOW_MAX",
            "SESSION",
        ] + (["TIME_P"] if mode == "preheat" else []):
            a.armed().start(mode)
            assert a.step(**{signal: 0}) == "000", signal
            log["held_on_recovery"] = a.step(**{signal: 1})
            assert log["held_on_recovery"] == "000", signal
        a.armed().start(mode)
        assert a.step(DRAW_REQ=0, PRE_REQ=0, GATE=0) == "000"
        assert a.start(mode) == "000"
        a.step(DRAW_REQ=0, PRE_REQ=0, GATE=0)
        a.step(REARM=1)
        a.step(REARM=0)
        assert a.start(mode) == "111"
    log["expiry"] = a.step(TIME_P=0)
    assert a.v["HARD"] and not a.v["TRIP"]
    assert a.step(TIME_P=1) == "000" and a.v["HARD"]
    assert a.armed().start("preheat") == "111"
    assert a.step(GATE=1) == "000"
    assert a.step(GATE=0) == "000"
    for code in range(4):
        for mode in ["draw", "preheat"]:
            expect = (
                "111" if code == 0 or (mode == "draw" and code in (1, 3)) else "000"
            )
            assert a.armed(code).start(mode) == expect, (
                code,
                mode,
                a.bits("DRIVE_A DRIVE_B"),
            )
    assert a.armed(3, HIGH_ROOM=0).start() == "000"
    assert a.step(HIGH_ROOM=1) == "000"
    a.armed().start()
    assert a.step(RAW_OK=1) == "000" and a.step(RAW_OK=0) == "000"
    a.armed().start("preheat")
    assert a.step(PRE_REQ=0, GATE=1, DRAW_REQ=1) == "000", "direct handoff"
    a.armed().start()
    assert a.step(DRAW_REQ=0, GATE=0, PRE_REQ=1) == "000", "reverse handoff"
    a.armed().start()
    assert a.step(ABOVE_MIN=1, SETTLED=1, W0L=1) == "111"
    assert a.step(W0H=0) == "000"
    assert a.v["TRIP"] and a.v["WP"]
    assert a.step(W0H=1) != "111"
    a.init(SVKEY=1)
    log["service_held"] = a.v["SERVICING"]
    a.step(SVKEY=0)
    a.step(SVKEY=1)
    log["fresh_service"] = a.v["SERVICING"]
    for orient in [1, 2]:
        for loss in [
            "RAW_OK",
            "DC_OK",
            "PORT_H",
            "CASE_C",
            "CELL2",
            "AMB1",
            "TS_HOT_OK",
            "INLET_PG",
            "RESET_N",
            f"CC{orient}LA",
            f"CC{orient}LB",
        ]:
            a.init(
                FREE_A=0,
                FREE_B=0,
                RAW_OK=1,
                DC_OK=1,
                INLET_PG=1,
                **{f"CC{orient}L{k}": 1 for k in "AB"},
            )
            a.step(SESSION=1)
            a.step(CHG_REQ=1)
            assert a.bits("CE_GATE CHG_EN") == "01"
            a.step(TS_HOT_OK=1, TS_COLD_OK=1, TS_DELAY=1)
            log["charge"] = a.bits("CE_GATE CHG_EN")
            assert log["charge"] == "11"
            a.step(**{loss: 0})
            assert a.bits("CE_GATE CHG_EN") == "00", (loss, a.bits("CE_GATE CHG_EN"))
            a.step(**{loss: 1})
            log["charge_after_loss"] = a.bits("CE_GATE CHG_EN")
            assert log["charge_after_loss"] == "00", loss
    log["held_charge_restore"] = {}
    for bad in ("B_READY", "CHG_ARM", "CHG_CLR", "FEED_ARM", "FEED_CLR"):
        a.init(FREE_A=0, FREE_B=0, RAW_OK=1, DC_OK=1, INLET_PG=1, CC1LA=1, CC1LB=1)
        a.step(SESSION=1)
        a.step(CHG_REQ=1)
        a.step(TS_HOT_OK=1, TS_COLD_OK=1, TS_DELAY=1)
        assert a.bits("CE_GATE CHG_EN") == "11"
        a.force = {bad: 1}
        a.step(CC1LA=0, CC1LB=0)
        assert a.bits("CE_GATE CHG_EN") != "11"
        a.step(CC1LA=1, CC1LB=1)
        bits = a.bits("CE_GATE CHG_EN")
        assert bits != "11", bad
        log["held_charge_restore"][bad] = bits
    # After arming, freeze all active gate outputs of one package at a time.
    # Do not count a held stop as a second failure. Independent sensors are external.
    a.armed()
    log["idle_dual_command"] = []
    count = 0
    for ref, names in a.out.items():
        if not set(names) <= a.drivers:
            continue
        for vector in product([0, 1], repeat=len(names)):
            a.armed()
            a.force = dict(zip(names, vector))
            bits = a.step()
            count += 1
            if bits[:2] == "11":
                log["idle_dual_command"].append([ref, "".join(map(str, vector)), bits])
    log["idle_vectors"] = count
    # Only one package forced all high at a time. Contacts, sensors, rails and
    # the event are stimuli. 10/01 are recorded even if the socket is denied.
    from collections import Counter

    counts = Counter()
    failed = []
    for mode in ("draw", "preheat"):
        for event in (
            "FREE_A",
            "FREE_B",
            "TIME_D",
            "ALERT_N",
            "OUT_TMP",
            "CELL1",
            "RESET_N",
            "SESSION",
            "B_UP",
            "BELOW_MAX",
            "PORT_H",
            "LONG_OK",
        ):
            for ref, names in a.out.items():
                if not set(names) <= a.drivers:
                    continue
                a.armed().start(mode)
                a.force = dict.fromkeys(names, 1)
                a.step()
                bits = a.step(**{event: 0})
                counts[bits] += 1
                if bits[:2] == "11":
                    failed.append([mode, event, ref, bits])
    log["stop_all_high_counts"] = dict(counts)
    log["stop_dual_command"] = failed
    charges = Counter()
    failed = []
    for loss in (
        "PORT_H",
        "PORT_C",
        "CASE_H",
        "CASE_C",
        "CELL1",
        "AMB2",
        "TS_HOT_OK",
        "TS_COLD_OK",
        "ALERT_N",
        "RESET_N",
        "SESSION",
        "DC_OK",
        "INLET_PG",
        "CHG_REQ",
        "CC",
    ):
        for ref, names in a.out.items():
            if not set(names) <= a.drivers:
                continue
            a.init(FREE_A=0, FREE_B=0, RAW_OK=1, DC_OK=1, INLET_PG=1, CC1LA=1, CC1LB=1)
            a.step(SESSION=1)
            a.step(CHG_REQ=1)
            a.step(TS_HOT_OK=1, TS_COLD_OK=1, TS_DELAY=1)
            a.force = dict.fromkeys(names, 1)
            a.step()
            a.step(**({"CC1LA": 0, "CC1LB": 0} if loss == "CC" else {loss: 0}))
            bits = a.bits("CE_GATE CHG_EN")
            charges[bits] += 1
            if bits == "11":
                failed.append([loss, ref])
    log["charge_all_high_counts"] = dict(charges)
    log["charge_dual_command"] = failed
    return log


if __name__ == "__main__":
    print(
        json.dumps(
            run(
                Path(sys.argv[1])
                if len(sys.argv) > 1
                else Path(__file__).resolve().parent
            ),
            indent=2,
        )
    )
