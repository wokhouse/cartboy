"""Derive two rewires from the checked 08E pin contract. Nothing here emits CAD."""

import collections
import json
import sys
from decimal import Decimal as D
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = HERE.with_name("lean-08")
ROUTE = ROOT / "layout/stage-2a/lean-08"
sys.path[:0] = [str(BASE), str(ROUTE)]
try:
    import budget
    import contract
    import model as old
finally:
    del sys.path[:2]
for mod, path in [(budget, BASE), (contract, ROUTE), (old, BASE)]:
    if Path(mod.__file__).resolve().parent != path:
        raise ImportError(mod.__file__)

VERSIONS = ("08E", "select", "mcu")


def candidate(version):
    if version not in VERSIONS:
        raise ValueError(version)
    rows = {k: r.copy() for k, r in contract.parts.items()}
    # The 08E pin contract says DBV0006A; keep the catalog spelling for the price join.
    rows["U14"]["package"] = "SOT-23-6"
    if version == "08E":
        return rows
    for ref in ("R2", "R3", "U2", "C5"):
        del rows[ref]
    rows["R1"].update(
        code="C861536",
        mpn="RT0603BRD076K65L",
        rating="6.65 kΩ ±0.1%",
        pins_by_number="out fb",
        purpose="fixed upper leg, parallel C4",
    )
    rows["RN1"].update(
        pins_by_number="want window a b fb fb 0 0",
        purpose="off pulls on both actuators; two selectable FB legs to PB8/PB7",
    )
    rows["U3"].update(
        pins_by_number=rows["U3"]["pins_by_number"].replace("nc2", "spent_n"),
        purpose="PC16 reads inverted B; PB8/7 float or low only; PB12 high cancels",
    )
    if version == "select":
        # A tap must not let a misconfigured port directly fight cancellation.
        rows["RN10"].update(
            pins_by_number="lead lead_s spent_n hot_b 0 sense_n 0 lead_s",
            purpose="output sense; isolated arm 3:6 limits latch readback; hot reference",
        )
        rows["U3"]["pins_by_number"] = rows["U3"]["pins_by_number"].replace(
            "spent_n", "sense_n"
        )
        return rows
    del rows["U11"], rows["C22"]
    rows["U3"].update(
        pins_by_number=rows["U3"]["pins_by_number"].replace("kill", "permit"),
        purpose="PC16 reads inverted B; PB8/7 float or low only; PB12 low cancels",
    )
    rows["RN8"].update(
        pins_by_number="permit feed_req age bus_hw 0 bleed feed 0",
        purpose="default no permit; feed drive; timer discharge; bus return",
    )
    rows["RN10"].update(
        pins_by_number="lead lead_s gate hot_b 0 accept 0 lead_s",
        purpose="output sense, pressure to B clear via 3:6, hot feed reference",
    )
    rows["Q3"] = dict(
        rows["Q2"],
        ref="Q3",
        pins_by_number="deny 0 accept",
        purpose="A denied clamps B clear, even under held pressure",
    )
    rows["U8"].update(
        pins_by_number="clear v33 gate v33 armed deny 0 spent_n window v33 want armed accept v33",
        purpose="pressure clocks A, request clocks A into B; veto clears A then B via Q3",
    )
    return rows


def check(items, version):
    canonical = candidate(version)
    if items != canonical or budget.index(items.values()) != items:
        raise ValueError("inventory or terminal mismatch")
    pins = collections.defaultdict(list)
    for ref, row in items.items():
        for pin, signal in enumerate(row["pins_by_number"].split(), 1):
            pins[signal].append((ref, str(pin)))
    for ref, signal in contract.bare.items():
        pins[signal].append((ref, "1"))
    unexpected = {
        name
        for name, group in pins.items()
        if len(group) == 1 and not name.startswith("nc")
    }
    if unexpected != {"pg"}:
        raise ValueError(unexpected)
    if set(pins["window"]) != {("U7", "3"), ("U8", "9"), ("RN1", "2")}:
        raise ValueError("switch drive or bias lost")
    if set(pins["clear"]) != {
        ("U8", "1"),
        ("RN7", "5"),
        ("U10", "1"),
        ("U10", "2"),
        ("U10", "14"),
        ("U12", "1"),
        ("U12", "2"),
    }:
        raise ValueError("veto changed")
    if version != "08E":
        for name, paths in {
            "a": {"U3.23", "RN1.3"},
            "b": {"U3.22", "RN1.4"},
            "fb": {"U1.3", "R1.2", "R4.1", "C4.2", "RN1.5", "RN1.6"},
        }.items():
            if {".".join(x) for x in pins[name]} != paths:
                raise ValueError("feedback bridge")
    return pins


@lru_cache(maxsize=1)
def catalog():
    products = budget.catalog()
    for code in ("C861536", "C2681320", "C20917", "C404027"):
        data = json.loads(
            (HERE / "catalog" / (code + ".json")).read_text(), parse_float=D
        )
        (row,) = data["rows"]
        d = data["detail"]
        if (
            not data["page_model"]
            or data["query"] != code
            or d["componentCode"] != code
            or any(
                d[key] != row[key]
                for key in (
                    "componentCode",
                    "componentModelEn",
                    "componentBrandEn",
                    "componentSpecificationEn",
                    "componentProductType",
                    "componentLibraryType",
                    "tiers",
                )
            )
        ):
            raise ValueError("unconfirmed identity or tiers " + code)
        if (
            set(data["service"]) != {"Economic and Standard", "SMT Assembly"}
            or d["assemblyProcess"] != "SMT"
        ):
            raise ValueError("unconfirmed process " + code)
        products[code] = data
    return products


def price(q, stock, tiers):
    matches = [p for lo, hi, p in tiers if lo <= q and (hi == -1 or q <= hi)]
    if q <= 0 or q > stock or len(matches) != 1:
        raise ValueError("stock or tier")
    return matches[0]


def cost(items, scenario="pool"):
    products = catalog()
    groups = collections.defaultdict(list)
    for ref, row in items.items():
        groups[row["code"]].append(ref)
    quotes = []
    for code, refs in sorted(groups.items()):
        source = products[code]
        d = source["detail"]
        search = source["rows"][0]
        for ref in refs:
            row = items[ref]
            if (row["mpn"], row["maker"], row["package"]) != (
                d["componentModelEn"],
                d["componentBrandEn"],
                d["componentSpecificationEn"],
            ):
                raise ValueError("part/price mismatch " + ref)
        n = 5 * len(refs)
        m = d["leastNumber"]
        loss = d["lossNumber"]
        pooled = max(n + loss, m)
        q = {
            "pool": pooled,
            "consumed": n,
            "after_min": max(n, m) + loss,
            "patch": max(pooled, d["leastPatchNumber"]),
            "purchase": max(pooled, d["minPurchaseNum"]),
        }[scenario]
        a = search["stockCount"]
        b = d["stockCount"]
        unit = price(q, min(a, b), d["tiers"])
        flags = {ref.startswith(budget.NONPASSIVE) for ref in refs}
        (nonpassive,) = flags
        quotes.append(
            {
                "code": code,
                "refs": " ".join(refs),
                "np": int(nonpassive),
                "demand": n,
                "minimum": m,
                "loss": loss,
                "quantity": q,
                "unit": unit,
                "usd": q * unit,
                "search": a,
                "detail": b,
                "service": " / ".join(source["service"]),
                "as_of_PT": source["pagePT"],
            }
        )
    chips, np, placements = budget.counts(items.values())
    return {
        "chips": chips,
        "nonpassives": np,
        "placements": placements,
        "np_each": sum(r["usd"] * r["np"] for r in quotes) / 5,
        "each": sum(r["usd"] for r in quotes) / 5,
    }, quotes
