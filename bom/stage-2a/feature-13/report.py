"""Reconcile dated JLC search/detail/page observations; reproduce feature 13 desk evidence."""

import csv
import io
import json
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path

import inputs
import levels
import limits
import logic
import thermal

HERE = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("checks require assertions")


def snapshot():
    by_code = {}
    for line in (HERE / "catalog.jsonl").read_text().splitlines():
        q = json.loads(line, parse_float=D)
        k = q["search"]["componentCode"]
        assert k not in by_code
        by_code[k] = q
    return by_code


def price(rows, source):
    assert len({v["ref"] for v in rows}) == len(rows) == 80
    grouped = defaultdict(list)
    for v in rows:
        assert v["qty"] == "1"
        grouped[v["code"]].append(v)
    assert grouped.keys() == source.keys()
    out = []
    for k, sites in sorted(grouped.items()):
        a, d, p = [source[k][key] for key in ("search", "detail", "page")]
        assert p["model"] is True and p["url"] == "https://jlcpcb.com/partdetail/" + k
        for x in (
            a["stockCount"],
            d["stockCount"],
            a["minPurchaseNum"],
            a["leastPatchNumber"],
            d["leastNumber"],
            d["lossNumber"],
        ):
            assert type(x) is int and x >= 0
        for low, high, amount in a["tiers"]:
            assert (
                type(low) is int
                and type(high) is int
                and low >= 0
                and (high == -1 or high >= low)
            )
            assert D(amount).is_finite() and D(amount) > 0
        assert ("Economic and Standard" in p["services"]) != (
            "Standard Only" in p["services"]
        )
        assert ("Standard Only" in p["services"]) == (d["componentProductType"] == 2)
        assert d["componentCode"] == k
        for key in (
            "componentCode",
            "componentModelEn",
            "componentProductType",
            "componentLibraryType",
            "componentBrandEn",
            "componentSpecificationEn",
            "tiers",
        ):
            assert a[key] == d[key], (k, key)
        for item in sites:
            assert (item["mpn"], item["package"], item["maker"]) == (
                d["componentModelEn"],
                d["componentSpecificationEn"],
                d["componentBrandEn"],
            )
        demand = 5 * len(sites)
        loss = d["lossNumber"]
        minimum = max(
            d["leastNumber"], a["leastPatchNumber"] or 0, a["minPurchaseNum"] or 0
        )
        qty = max(minimum, demand + loss)
        assert demand <= qty <= min(a["stockCount"], d["stockCount"]), k

        def unit(n, a=a):
            (v,) = [D(z) for x, y, z in a["tiers"] if x <= n and (y == -1 or y >= n)]
            assert v.is_finite() and v > 0
            return v

        out.append(
            {
                "code": k,
                "refs": " ".join(sorted(v["ref"] for v in sites)),
                "mpn": d["componentModelEn"],
                "service": " / ".join(p["services"]),
                "process": d["assemblyProcess"],
                "library": d["componentLibraryType"],
                "demand": demand,
                "loss": loss,
                "minimum": minimum,
                "quantity": qty,
                "unit": str(unit(qty)),
                "usd": str(unit(qty) * qty),
                "loaded_usd": str(unit(demand) * demand),
                "search_stock": a["stockCount"],
                "detail_stock": d["stockCount"],
                "checked_PT": p["time"],
            }
        )
    return out


def produce():
    with (HERE / "parts.csv").open(newline="") as f:
        parts = list(csv.DictReader(f, strict=True))
    M = {x["ref"]: x["mpn"] for x in parts}
    N = {x["ref"]: x["pins_by_number"].split() for x in parts}
    assert len(N) == 80

    ledger = price(parts, snapshot())
    nonpass = {k for k in M if k.startswith(("D", "J", "Q", "SW", "U"))}
    with (HERE / "schematic-parts.csv").open(newline="") as f:
        sch = list(csv.DictReader(f, strict=True))
    assert len(sch) == len(parts) and {v["Reference"] for v in sch} == M.keys()
    for row in sch:
        ref = row["Reference"]
        assert M[ref] == row["MPN"] and row["ModelRef"] == ref and row["Footprint"]
        assert row["CandidateCode"] == next(i["code"] for i in parts if i["ref"] == ref)
        assert row["QUANTITY"] == "1" and not row["DNP"]
    tally = {
        "semiconductors": sum(k.startswith(("Q", "U")) for k in M),
        "non_passives": len(nonpass),
        "fitted": len(M),
        "codes": len(ledger),
        "extended": sum(x["library"] == "expand" for x in ledger),
        "five_usd": sum(D(x["usd"]) for x in ledger),
        "fitted_only_each_usd": sum(D(x["loaded_usd"]) for x in ledger) / 5,
        "np_each_usd": sum(
            D(x["usd"]) for x in ledger if x["refs"].split()[0] in nonpass
        )
        / 5,
    }
    tally["each_usd"] = tally["five_usd"] / 5
    a = io.StringIO()
    w = csv.DictWriter(a, ledger[0].keys(), lineterminator="\n")
    w.writeheader()
    w.writerows(ledger)
    bounds = limits.screen(N, M)
    tests = {
        "budget": tally,
        "limits": bounds,
        "inputs": inputs.inputs(N, M),
        "ranges": levels.levels(N, M),
        "dc": levels.dc(N),
        "modes": logic.challenge(N),
        "thermal_margin_V": thermal.corners(N, M),
        "pulses": [
            limits.bank(0.0594, dt, v=bounds["load_max_A"] * 1.30) for dt in (5, 1)
        ],
        "charge": {},
        "release": False,
    }
    for fault in thermal.FAULTS:
        before, cycle = thermal.trace(N, M, fault, 18410)
        tests["charge"][fault] = {
            "denied_start_into_mA": [round(x["into_mA"], 5) for x in before],
            "sequence": [
                {
                    k: (round(x[k], 6) if k != "grants" else x[k])
                    for k in (
                        "grants",
                        "ts_mr",
                        "ce_n",
                        "vinchg",
                        "feed_stage_mA",
                        "into_mA",
                    )
                }
                for x in cycle
            ],
        }
    return {
        "results.json": json.dumps(tests, indent=2, sort_keys=True, default=str) + "\n",
        "prices.csv": a.getvalue(),
    }


if __name__ == "__main__":
    for name, doc in produce().items():
        assert (HERE / name).read_text() == doc, name
    print(json.loads((HERE / "results.json").read_text())["budget"])
