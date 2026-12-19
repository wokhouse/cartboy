"""Verify the single register against the circuit and the frozen catalog rows."""

import csv
import io
import itertools
import json
import sys
from decimal import Decimal as D
from pathlib import Path

import simulate
import study as m

HERE = Path(__file__).resolve().parent


def catalog():
    with (HERE / "evidence/catalog.jsonl").open() as f:
        return {o["query"]: o for o in (json.loads(line, parse_float=D) for line in f)}


def check_parts(rows):
    records = catalog()
    lines = [
        s.split()
        for s in simulate.SOURCE.split(".subckt")[0].splitlines()
        if s and s[0] in "RLCX" and not s.startswith(("Rdcr", "Rloop", "Rdummy"))
    ]
    pins = {
        s[0].removeprefix("X"): " ".join(s[1:-1]).replace("end_l", "out") for s in lines
    }
    if (
        len(rows) != len(pins)
        or {x["ref"] for x in rows} != set(pins)
        or len(pins) != len(lines)
    ):
        raise ValueError("missing or duplicate package")
    if set(records) != {x["code"] for x in rows}:
        raise ValueError("unmatched catalog")
    # A catalog match alone does not tell us the part belongs at this position.
    model_part = {
        "buck": "C3189972",
        "shunts": "C2651913",
        "pulls": "C874126",
        "470n": "C2045043",
        "100n": "C1525",
        "10u": "C15850",
        "4.7n": "C85980",
        "{RT}": "C861534",
        "{STEP_R}": "C861207",
        "{RB}": "C326728",
    }
    by_ref = {s[0].removeprefix("X"): model_part[s[-1]] for s in lines}
    for row in rows:
        k = row["code"]
        if by_ref[row["ref"]] != k:
            raise ValueError("wrong part at " + row["ref"])
        obj = records[k]
        (a,) = obj["rows"]
        d = obj["detail"]
        if not (
            row["qty"] == "1"
            and row["status"] == "simulation"
            and row["pins_by_number"] == pins[row["ref"]]
            and (k, row["mpn"], row["maker"], row["package"])
            == tuple(
                d[s]
                for s in (
                    "componentCode",
                    "componentModelEn",
                    "componentBrandEn",
                    "componentSpecificationEn",
                )
            )
            and all(
                a[s] == d[s]
                for s in (
                    "componentCode",
                    "componentModelEn",
                    "componentBrandEn",
                    "componentSpecificationEn",
                    "tiers",
                    "componentLibraryType",
                )
            )
            and d["assemblyProcess"] == "SMT"
            and obj["page_model"]
            and {"Economic and Standard", "SMT Assembly"} <= set(obj["service"])
        ):
            raise ValueError(row["ref"])


def parts():
    with (HERE / "parts.csv").open() as f:
        rows = list(csv.DictReader(f))
    check_parts(rows)
    quotes = []
    for k, obj in catalog().items():
        d = obj["detail"]
        (a,) = obj["rows"]
        refs = [row["ref"] for row in rows if row["code"] == k]
        count = 5 * len(refs)
        (rate,) = [
            v for lo, hi, v in d["tiers"] if lo <= count and (hi == -1 or count <= hi)
        ]
        quotes.append(
            {
                "code": k,
                "refs": " ".join(refs),
                "qty5": count,
                "unit_USD": rate,
                "consumed_USD": rate * count,
                "stock": min(a["stockCount"], d["stockCount"]),
                "category": d["componentLibraryType"],
                "min_place": d["leastPatchNumber"],
                "minimum": d["leastNumber"],
                "loss": d["lossNumber"],
                "search_PT": obj["searchPT"],
                "detail_PT": obj["detailPT"],
                "page_PT": obj["pagePT"],
            }
        )
    return rows, quotes


def table(rows):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
    w.writeheader()
    for row in rows:
        w.writerow(
            {k: round(v, 7) if isinstance(v, float) else v for k, v in row.items()}
        )
    return f.getvalue()


def outputs():
    inv, quotes = parts()
    sim = simulate.execute()
    power = m.sweep()
    for x, v in zip(power, sim["dc"], strict=True):
        x.update(spice_V=v, spice_W=v**2 / x["ohms"])
    grid = m.source_grid()
    limits = []
    for k, bits in m.BITS.items():
        nominal = m.load(m.bus(k), 1.4, m.NOM_PATH)
        limits.append(
            dict(
                level=k,
                shunts=bits,
                first_pack_V=m.floor_voltage(k),
                bus_V=m.bus(k),
                load_V=nominal.volts,
                load_A=nominal.amps,
                load_W=nominal.watts,
                **m.conditions(k)._asdict(),
            )
        )
    enabled = sum(x["enable"] for x in power)
    summary = {
        "status": "inert electrical simulation only",
        "placements": len(inv),
        "codes": len(quotes),
        "parts_per_board_USD": str(sum(x["consumed_USD"] for x in quotes) / 5),
        "load_points": len(m.envelope()),
        "pack_points": len(m.PACK),
        "enabled": enabled,
        "declined": len(power) - enabled,
        "enabled_by_level": {
            k: sum(x["enable"] for x in power if x["level"] == k) for k in m.BITS
        },
        "nominal_max_error_V": max(abs(x["spice_V"] - x["load_V"]) for x in power),
        "corner_max_error_V": max(
            abs(x["volts"] - x["expected"]) for x in sim["corners"]
        ),
        "forced_high_at_2V75_V": sim["clipped_V"],
        "transient": sim["transient"],
        "gap_W": [
            round(b["min_w"] - a["max_w"], 6) for a, b in itertools.pairwise(limits)
        ],
        "high_margin_at_3V30_V": 3.30 - m.conditions("high").min_pack,
        "rejected_trial_min_V": m.conditions("high", parts=m.FIRST).min_pack,
        "sag_admitted": sum(x["admit"] for x in grid),
        "sag_total": len(grid),
        "min_open_V_for_all_by_R": {
            str(rs): min(
                v
                for v in m.PACK
                if all(
                    q["admit"]
                    for q in grid
                    if q["source_ohms"] == rs and q["open_V"] == v
                )
            )
            for rs in (0, 0.1, 0.2)
        },
        "fixed_duty_power_ratio": (4.2 / 3.3) ** 2,
        "target_ff_pF": 12e6 / 2550,
    }
    # Limit simulator output precision for repeatable desktop replay.
    for trace in summary["transient"]:
        for name in ("before", "on", "after"):
            trace[name] = round(abs(trace[name]), 7)
    summary = {
        k: round(v, 9) if isinstance(v, float) else v for k, v in summary.items()
    }
    rows = {
        "cartridge": m.envelope(),
        "power": power,
        "limits": limits,
        "corners": sim["corners"],
        "source": grid,
        "pricing": quotes,
    }
    return {
        **{k + ".csv": table(v) for k, v in rows.items()},
        "results.json": json.dumps(summary, indent=2) + "\n",
    }


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--emit"]):
        raise SystemExit("reports.py [--emit]")
    files = outputs()
    for name, text in files.items():
        path = HERE / name
        if sys.argv[1:] and not path.exists():
            with path.open("xb") as f:
                f.write(text.encode())
        if path.read_bytes() != text.encode():
            raise SystemExit("report differs: " + name)
    print(len(files), "reports reproduced including ngspice. No powered tests.")
