"""Build a review ledger, or compare with it in memory (default)."""

import argparse
import json
from itertools import product

import limits
import replay
from design import BASE, HERE, VERSIONS, budget, candidate, check, cost
from host import ALLOW, CANCEL, FIRE, HIGH, LOW, MID, OFF, UNLOCK


def faults():
    result = []
    for v, event in product(("select", "mcu", "level", "cpu"), sorted(replay.EVENTS)):
        hw = replay.Guard(v)
        hw.edge(False, ALLOW)
        hw.edge(True, ALLOW)
        active = hw.edge(True, FIRE)
        trip = hw.edge(event != "release", FIRE, event)
        held = hw.edge(True, FIRE)
        hw.edge(True, 2)
        hw.edge(True, OFF)
        hw.edge(False, OFF)
        hw.edge(False, ALLOW)
        hw.edge(True, ALLOW)
        fresh = hw.edge(True, FIRE)
        result.append(
            {
                "version": v,
                "event": event,
                "active": active,
                "trip": trip,
                "clear_held": held,
                "held_load_V": round(replay.socket(held, 0)["load_V"], 6),
                "fresh": fresh,
            }
        )
    return result


def traces():
    for v in ("select", "mcu"):
        sim = replay.Driver(v)

        def tick(label, action=0, sim=sim, **args):
            return dict(label=label, **sim.sample(action, **args))

        yield tick("boot")
        yield tick("unlock", UNLOCK)
        yield tick("rest")
        for op in (LOW, MID, HIGH):
            if op == HIGH:
                yield tick("unavailable", op, pack=3.75)
            yield tick("level", op)
            yield tick("select", gate=True)
            yield tick("draw", gate=True)
            yield tick("held", gate=True)
            if op == LOW:
                yield tick("release")
            if op == MID:
                yield tick("cancel", CANCEL, gate=True)
                yield tick("held-no-restart", gate=True)
            if op == HIGH:
                yield tick("live-usb", gate=True, event="bus")
            yield tick("rest")
        for _ in range(25):
            sim.sample()
        yield tick("unlock2", UNLOCK)
        yield tick("idle")
        yield tick("low", LOW)
        yield tick("select", gate=True)
        yield tick("wrong-first", gate=True, forced=3)
        yield tick("wrong-sampled", gate=True, forced=3)
        sim.cpu.boot(sim.cpu.state.severe)
        yield tick("reset-with-record")


def charge_traces():
    for fault, early, cold, r in [
        ("none", False, False, 22897),
        ("none", False, True, 22897),
        ("U12.14", False, False, 22897),
        ("CE-ground", False, False, 22897),
        ("CE-ground", True, False, 22897),
        ("U10.13", False, False, 4700),
        ("U12.13", False, False, 4700),
        ("feed-weld", False, False, 4700),
    ]:
        for phase, row in replay.charging(
            fault, early=early, cold_start=cold, trip=r
        ).items():
            yield dict(
                fault=fault,
                from_start=early,
                cold_start=cold,
                demand_ohms=r,
                phase="held-demand" if phase == "cold" else phase,
                **row,
            )


def mapping():
    for n, row in enumerate(budget.read(BASE / "risks.csv"), 1):
        if n == 7:
            row.update(
                refs="U1 U3 R1 R4 RN1 RN10 R32 RN4",
                decision="conditional selector",
                next_evidence="Bound GPIO leakage, common ground motion, compensation and the first wrong pulse. Verify corner false refusals, ADC and connector voltage.",
            )
        if n == 11:
            row.update(
                refs="U3 U8 U11 RN8 RN10 SW1",
                behavior="Withdraw permit first; U11 catches a lost request. Inverted B is feedback, not current. Retention caller-supplied.",
            )
        yield dict(id=n, **row)


def tables():
    designs = {v: candidate(v) for v in VERSIONS}
    for v, x in designs.items():
        check(x, v)
    designs["linear"] = limits.linear()
    chosen = designs["select"]
    cost_rows = []
    for version, items in designs.items():
        for basis in ("pool", "consumed", "patch", "after_min", "purchase"):
            summary, _ = cost(items, basis)
            cost_rows.append(dict(version=version, basis=basis, **summary))
    delta = []
    for ref in sorted(set().union(*designs.values())):
        r = {"ref": ref}
        for name, x in designs.items():
            r[name] = x[ref]["code"] if ref in x else "-"
        r["status_select"] = (
            "not fitted"
            if ref not in chosen
            else "unchanged"
            if chosen[ref] == designs["08E"].get(ref)
            else "change"
        )
        r["select_nets"] = chosen[ref]["pins_by_number"] if ref in chosen else "-"
        delta.append(r)
    sites = []
    for src in budget.read(BASE / "sites.csv"):
        related = src.pop("related")
        if src["site"] == "14":
            related = "U1 RN1 U3 U7 U8 U10 U11 U12 Q2 R32"
            src["reason"] = (
                "GPIO-selectable feedback legs, regulated load, timed hardware stop"
            )
        sites.append(dict(**src, refs=related))
    pins = []
    names = [
        "PC19",
        "PC16",
        "PC17",
        "PA12",
        "PA13",
        "VDD",
        "GND",
        "PC3",
        "PA0",
        "PA1",
        "PA2",
        "PA3",
        "PA6",
        "PB0",
        "PA4",
        "PA5",
        "PA7",
        "PB3",
        "PB4",
        "PB1",
        "PB6",
        "PB7",
        "PB8",
        "PB9",
        "PB10",
        "PB11",
        "PB12",
        "PC18",
    ]
    for i, port in enumerate(names, 1):
        rows = {v: designs[v]["U3"]["pins_by_number"].split()[i - 1] for v in VERSIONS}
        pins.append(dict(pin=i, pad=port, **rows))
    corners = [
        dict(version=v, **r)
        for v, rows in [("08E", limits.legacy()), ("select", limits.sweep())]
        for r in rows
    ]
    summary = limits.supplies() | {"thresholds": limits.thresholds(limits.sweep())}
    csvs = {
        "parts": chosen.values(),
        "delta": delta,
        "pins": pins,
        "sites": sites,
        "coverage": list(mapping()),
        "budget": cost_rows,
        "prices": cost(chosen)[1],
        "corners": corners,
        "sensitivity": limits.sensitivity(),
        "stops": faults(),
        "gaps": [
            replay.gap(v, k) for v, k in product(("select", "mcu"), (False, True))
        ],
        "controller": list(traces()),
        "charge": list(charge_traces()),
    }
    return {name + ".csv": budget.table(list(rows)) for name, rows in csvs.items()} | {
        "power.json": json.dumps(summary, indent=2, sort_keys=True) + "\n"
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--write",
        action="store_true",
        help="regenerate 09 tables only in a disposable checkout",
    )
    args = parser.parse_args()
    for filename, body in tables().items():
        target = HERE / filename
        if args.write:
            target.write_text(body)
        elif target.read_bytes() != body.encode():
            raise SystemExit("stale " + filename)
    for version in VERSIONS:
        print(version, cost(candidate(version))[0])
