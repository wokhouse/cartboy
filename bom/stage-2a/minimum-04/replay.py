"""Reproducible MVP scenarios. No hardware I/O or production firmware."""

import csv
import io
import json
import math
import sys
from collections import Counter
from itertools import product

import board
import control as c
import faults
import inventory as inv
import supply as s


def grid():
    combinations = product(c.stage.PACK, (0.0, 0.10, 0.20), c.stage.LOADS, c.LEVELS)
    return [exercise(*point) for point in combinations]


def exercise(voc, rs, r, level):
    unit = c.Controller()
    puff = c.Puff()
    q = c.Outputs("wait", "low")

    def tick(button=False, pressure=0):
        nonlocal q
        bit = puff.sample(pressure)
        p = s.solve(voc, rs, r, q, button=button, gate=bit)
        if p.rail:
            q = unit.step(c.adc(p.pack / 2, p.rail), button=button, gate=bit)
        else:
            q = c.Outputs("depleted", "low")
        return s.solve(voc, rs, r, q, button=button, gate=bit)

    tick()
    for _ in range(c.LEVELS.index(level)):
        for _ in range(4):
            tick(button=True)
        tick()
    for _ in range(6):
        p = tick(pressure=-170)
    if p.rail and q.level != level:
        raise ValueError("wrong selection")
    row = {
        "voc": voc,
        "rs": rs,
        "ohms": r,
        "level": level,
        "bits": q.bits,
        "enable": int(q.en),
        "cause": q.mode,
        "loaded": p.pack,
        "sys_V": p.sys_v,
        "battery_A": p.battery_A,
        "watts": p.load_W,
    }
    if tick().load_W:
        raise ValueError("release")
    return row


def probes():
    rows = []
    for pa, transfer in product((-80, -110, -130, -170, -220), (0.4, 0.6, 0.8, 1.0)):
        sensor = c.Puff()
        values = [sensor.sample(pa, transfer) for _ in range(6)]
        rows.append(
            {
                "pressure_Pa": pa,
                "transfer": transfer,
                "sensor_Pa": pa * transfer,
                "detected": any(values),
                "onset_ms": (values.index(True) + 1) * c.TICK_MS if any(values) else "",
                "released": not sensor.sample(0, transfer),
            }
        )
    return rows


def timing():
    out = []
    for label, rate in [
        ("low", s.ICC * 0.90 / 1.01),
        ("nominal", s.ICC),
        ("high", s.ICC * 1.10 / 0.99),
    ]:
        for rs in (0.10, 0.20):
            h = s.cycle(rate, rs)
            out.append(
                {
                    "case": label,
                    "rs": rs,
                    "current_A": rate,
                    "peak_usb_A": max(x["usb_A"] for x in h),
                    "end": h[-1]["phase"],
                    "minutes": h[-1]["minutes"],
                    "pre_minutes": next(r["minutes"] for r in h if r["phase"] == "cc"),
                    "to_cv_minutes": next(
                        r["minutes"] for r in h if r["phase"] == "cv"
                    ),
                }
            )
    return out


def table(rows):
    f = io.StringIO()
    writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    for line in rows:
        writer.writerow(
            {
                k: (round(v, 7) or 0.0)
                if isinstance(v, float)
                else int(v)
                if isinstance(v, bool)
                else v
                for k, v in line.items()
            }
        )
    return f.getvalue()


def pretty(rows):
    use = ["ref", "block", "mpn", "code", "purpose", "status"]
    text = "# minimum-04 · non-passives\n\n[all placements](parts.csv) · [outside the board](external.csv) · [pooled pricing](pricing.csv)\n\n"
    text += "| " + " | ".join(use) + " |\n|" + "---|" * len(use) + "\n"
    return text + "".join("| " + " | ".join(x[k] for k in use) + " |\n" for x in rows)


def outputs():
    parts = inv.read_parts()
    term = inv.terminals(parts)
    area = inv.budget(parts)
    quotes = inv.quotes(parts)
    priced = {r["code"]: r["unit_USD"] for r in quotes}
    nonpass = [
        dict(**p, unit_USD=priced[p["code"]])
        for p in parts
        if p["ref"].startswith(("U", "Q", "SW", "J", "D"))
    ]
    costs = {
        key: str(sum(row[key + "_USD"] for row in quotes) / 5)
        for key in ("consumed", "pooled", "after", "with_patch", "purchase")
    }
    blocks = []
    for b in ("levels", "controls", "draw", "charge", "logic", "stop"):
        group = [p for p in parts if p["block"] == b]
        blocks.append(
            {
                "block": b,
                "positions": len(group),
                "cost_USD": str(sum(priced[p["code"]] for p in group)),
                "zones_mm2": round(sum(x["mm2"] for x in area if x["block"] == b), 2),
            }
        )
    zones = round(sum(x["mm2"] for x in area), 2)
    dummy = grid()
    tests = board.execute()
    charge = s.cycle()
    dry = probes()
    times = timing()
    sampled = {x["name"]: x for x in tests}
    idle = c.Outputs("idle", "low")

    def error(metric, reference):
        return round(max(abs(x[metric] - x[reference]) for x in tests), 9)

    area_summary = {
        "zones": zones,
        "contacts": 48,
        "planning": math.ceil((zones + 48) / 0.60),
        "dense": math.ceil((zones + 48) / 0.70),
        "loose": math.ceil((zones + 48) / 0.50),
    }
    summary = {
        "scope": "minimum functional design / simulated only",
        "placements": len(parts),
        "codes": len(quotes),
        "nonpassives": len(nonpass),
        "semiconductor_packages": sum(x["ref"].startswith(("U", "Q")) for x in parts),
        "terminals": Counter(x["kind"] for x in term),
        "blocks": blocks,
        "cost_per_board": costs,
        "area_mm2": area_summary,
        "conditional": [r["code"] for r in quotes if r["conditional"]],
        "grid": Counter(x["cause"] for x in dummy),
        "levels": Counter(x["level"] for x in dummy if x["enable"]),
        "first_open_V": {
            k: min(x["voc"] for x in dummy if x["enable"] and x["level"] == k)
            for k in c.LEVELS
        },
        "loaded_min_V": {
            k: round(
                min(x["loaded"] for x in dummy if x["enable"] and x["level"] == k), 5
            )
            for k in c.LEVELS
        },
        "max_pack_A": round(max(x["battery_A"] for x in dummy), 5),
        "standby_uA": round(
            s.solve(3.7, 0.10, 1.4, idle, sleep=True).battery_A * 1e6, 2
        ),
        "awake_idle_mA": round(s.solve(3.7, 0.10, 1.4, idle).battery_A * 1000, 3),
        "charge_mA": round(s.ICC * 1000, 3),
        "pre_mA": round(0.2 * s.ICC * 1000, 3),
        "termination_mA": round(0.10 * s.ICC * 1000, 3),
        "cc_margin_mA": round((0.995 - 0.015 - s.ICC * 1.1 / 0.99) * 1000, 3),
        "cv_max_V": round(s.CV * 1.005, 5),
        "typical_curve_minutes": round(charge[-1]["minutes"], 3),
        "slowest_curve_minutes": round(max(x["minutes"] for x in times), 3),
        "ngspice": {
            "states": len(tests),
            "normal_dc_solves": len(tests) * 3,
            "pack_error_V": error("pack_V", "want_pack_V"),
            "output_error_V": error("tip_V", "want_V"),
            "battery_error_A": error("cell_A", "want_A"),
            "input_error_A": error("usb_A", "want_usb_A"),
            "levels_W": {k: round(sampled[k + "-draw"]["watts"], 4) for k in c.LEVELS},
        },
    }
    rows = {
        "trace": tests,
        "grid": dummy,
        "area": area,
        "budget": blocks,
        "pricing": quotes,
        "terminals": term,
        "non-passive-bom": nonpass,
        "charge": charge,
        "charge-corners": times,
        "discharge": s.discharge(),
        "pressure": dry,
        "faults": faults.execute(),
    }
    return {
        **{name + ".csv": table(data) for name, data in rows.items()},
        "results.json": json.dumps(summary, indent=2, allow_nan=False) + "\n",
        "non-passive-bom.md": pretty(nonpass),
        "system.cir": board.deck(
            board.Stimulus(pa=-170),
            c.Outputs("draw", "middle", "01", True),
            True,
            (True, True, True),
        )
        + "\n",
    }


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--emit"]):
        raise SystemExit("replay.py [--emit]")
    files = outputs()
    for name, text in files.items():
        path = inv.HERE / name
        if sys.argv[1:] and not path.exists():
            with path.open("xb") as f:
                f.write(text.encode())
        if path.read_bytes() != text.encode():
            raise SystemExit("changed: " + name)
    print(len(files), "simulator and accounting outputs reproduced")
