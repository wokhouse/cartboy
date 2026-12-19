"""Read-only offline replay by default. Use --emit only in a new working copy."""

import csv
import hashlib
import io
import json
import sys
from collections import Counter
from decimal import Decimal as D
from itertools import pairwise
from pathlib import Path

from study import loads, logic_trials, summary, traces, transients, trials

P = Path(__file__).resolve().parent
R = P.parent / "r02"
if not __debug__:
    raise SystemExit("assertions required")


def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def table(rows):
    f = io.StringIO()
    wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    wr.writeheader()
    wr.writerows(rows)
    return f.getvalue()


def source():
    inv = read(P / "inventory.csv")
    refs = {x["id"] for x in inv}
    assert len(refs) == len(inv) and all(v["quantity"] == "1" for v in inv)
    old = read(R / "inventory.csv")
    assert sum(v["quantity"] == "1" for v in old) == 112
    assert [r["mpn"] for r in old[:9]] == [r["mpn"] for r in inv[:9]]
    assert {r["id"] for r in old[:29]} == {r["id"] for r in inv[:29]}
    matrix = read(P / "coverage.csv")
    assert len(matrix) == 12
    assert [int(x["gap"]) for x in matrix] == list(range(1, 13))
    assert all(set(m["parts"].split()) <= refs for m in matrix)
    assert {m["outcome"] for m in matrix} == {
        m["id"] for m in read(P.parent / "requirements-01" / "matrix.csv")
    }
    assert [int(m["pin"]) for m in read(P / "pins.csv")] == list(range(1, 29))
    xo = P / "evidence" / "xo.csv"
    assert (
        hashlib.sha256(xo.read_bytes()).hexdigest()
        == read(P / "evidence" / "sources.csv")[-1]["sha256"]
    )
    pads = {
        p["TQFP100"]: p
        for p in csv.DictReader(xo.read_text().splitlines()[3:])
        if p["TQFP100"].isdigit()
    }
    chosen = read(P / "guard.csv")
    assert [int(p["pin"]) for p in chosen] == list(range(1, 101))
    assert all(
        (p["ball"], p["alternate"])
        == (pads[p["pin"]]["Pin/Ball Function"], pads[p["pin"]]["Dual Function"])
        for p in chosen
    )
    assert len(pads) == 100
    evidence = {}
    for f in (R / "evidence" / "catalog.jsonl", P / "evidence" / "added.jsonl"):
        for s in f.read_text().splitlines():
            obj = json.loads(s)
            code = obj["query"]
            assert code not in evidence
            evidence[code] = obj
    for r in inv:
        o = evidence[r["code"]]
        assert len(o["rows"]) == 1 and o["page_model"] and o["service"]
        a = o["rows"][0]
        d = o["detail"]
        assert all(
            a[k] == d[k]
            for k in (
                "componentCode",
                "componentModelEn",
                "componentProductType",
                "componentLibraryType",
                "tiers",
            )
        )
        assert (
            d["componentCode"],
            d["componentModelEn"],
            d["componentSpecificationEn"],
            d["componentBrandEn"],
        ) == (r["code"], r["mpn"], r["package"], r["manufacturer"])
        assert d["assemblyProcess"] == "SMT" or r["id"] == "U3"
    by = {r["id"]: r["code"] for r in inv}
    # Bind the model values to exact codes, not just the number of items.
    critical = {
        "R35": "C667093",
        "R36": "C95204",
        "R37": "C861510",
        "R38": "C861510",
        "R49": "C705746",
        "R50": "C304388",
        "Rbat": "C188070",
        "RNt": "C872198",
        "Rov": "C705767",
        "Rovb": "C95204",
        "Ruv": "C23356",
        "Ruvb": "C25804",
        "RpA": "C17976",
        "RpB": "C17976",
        "Rga": "C22962",
        "Rgb": "C22962",
        "U17": "C2865523",
        "U17B": "C2865523",
        "U15": "C471062",
        "Ubat": "C2870223",
        "Umem": "C38647",
        "Yg": "C32540",
        "Ug": "C1521632",
        "Cslow": "C1621",
    }
    assert all(by[k] == v for k, v in critical.items())
    return inv, old, evidence


def quote(inv, data, mode):
    out = []
    for code, n in sorted(Counter(i["code"] for i in inv).items()):
        obj = data[code]
        a = obj["rows"][0]
        d = obj["detail"]
        q = n * 5
        mn = max(d["leastNumber"] or 0, d["leastPatchNumber"] or 0)
        loss = d["lossNumber"] or 0
        p = d["minPurchaseNum"] or 0
        k = {
            "consumed": q,
            "pooled": max(q + loss, mn),
            "after_min": max(q, mn) + loss,
            "purchase": max(q + loss, p, mn),
        }[mode]
        prices = [
            D(str(rate))
            for lo, hi, rate in d["tiers"]
            if k >= lo and (hi in (-1, None) or k <= hi)
        ]
        assert len(prices) == 1 and prices[0] > 0
        ids = [x for x in inv if x["code"] == code]
        fam = {x["family"] for x in ids}
        assert len(fam) == 1
        out.append(
            {
                "case": mode,
                "code": code,
                "mpn": d["componentModelEn"],
                "family": fam.pop(),
                "refs": " ".join(x["id"] for x in ids),
                "consumption": q,
                "minimum": mn,
                "loss": loss,
                "purchase_min": p,
                "units": k,
                "rate": prices[0],
                "five": prices[0] * k,
                "search": a["stockCount"],
                "detail": d["stockCount"],
                "enough": min(a["stockCount"], d["stockCount"]) >= k,
                "service": " / ".join(obj["service"]),
                "process": d["assemblyProcess"],
                "PT": obj["pagePT"],
                "link": "https://jlcpcb.com/partdetail/" + code,
            }
        )
    return out


def cost(q):
    return sum(x["five"] for x in q) / 5


def simplify(inv, data):
    # Trade studies over named subsets. Missing functions forbid selecting the fantasy bounds.
    lookup = {z["id"]: z for z in inv}

    def estimate(label, removed, add, why):
        assert set(removed) <= set(lookup)
        items = [v for v in inv if v["id"] not in removed]
        for i, (family, code) in enumerate(add):
            items.append({"id": "compare" + str(i), "family": family, "code": code})
        q = quote(items, data, "consumed")
        return {
            "case": label,
            "removed": " ".join(sorted(removed)),
            "added_codes": " ".join(t[1] for t in add),
            "placements": len(items),
            "chips": sum(i["family"] == "S" for i in items),
            "nonpassives": sum(i["family"] != "P" for i in items),
            "priced_each": cost(q),
            "disposition": why,
        }

    # 11 pins, 4 sense, 2 isolator, 4 gates; unbundled version retains every bypass.
    caps = ["CA" + str(i) for i in range(1, 7)]
    loose = [("P", "C1525")] * 21
    quads = ["Ub1", "Ub2"]
    duals = [("S", "C398355")] * 4 + [("P", "C1525")] * 2
    therm = ["RNt"]
    single = [("P", "C23003")] * 4
    guard = [i["id"] for i in inv if i["group"] == "08 enforcement"]
    monitors = [i["id"] for i in inv if i["group"] == "06 monitoring"]
    return [
        estimate("present conditional allocation", [], [], "not released"),
        estimate(
            "individual decoupling only",
            caps,
            loose,
            "split where loop geometry forces it",
        ),
        estimate(
            "dual buffers instead of quads",
            quads,
            duals,
            "fewer shared analog faults, more packages",
        ),
        estimate(
            "individual 33.2k bias instead of array",
            therm,
            single,
            "recalculate thresholds for 33.2k; substrate split",
        ),
        estimate(
            "unpacked implementation comparison",
            caps + quads + therm,
            loose + duals + single,
            "counterfactual, NOT r02; 33.2k requires recalculation",
        ),
        estimate(
            "CE plus single feed",
            ["U5A", "Cmid"],
            [],
            "reject: CE before bias or with welded feed not bounded",
        ),
        estimate(
            "one post-cap pole",
            ["U17B", "Qb", "Rdb", "Rgb", "Rmid"],
            [],
            "reject: one short connects C19/C20 through qualification",
        ),
        estimate(
            "raw CC only",
            ["Ucc", "Ccc", "Rvbus"],
            [("P", "C23186")] * 2,
            "reject: no independent source-class path for A",
        ),
        estimate(
            "free zero-size guard",
            guard,
            [],
            "optimistic bound, misses entire independent enforcement",
        ),
        estimate(
            "free guard and analog block",
            guard + monitors,
            [],
            "optimistic bound only, NOT a design",
        ),
    ]


def main(emit=False):
    inv, old, data = source()
    a = {i["id"]: i for i in inv}
    b = {i["id"]: i for i in old if i["quantity"] == "1"}
    delta = []
    for r in sorted(set(a) | set(b)):
        action = (
            "add"
            if r not in b
            else "retire"
            if r not in a
            else "resolve"
            if b[r]["code"] == "?"
            else "change"
            if b[r]["code"] != a[r]["code"]
            else "same code"
        )
        delta.append(
            {
                "id": r,
                "r02": b.get(r, {}).get("code", ""),
                "r03": a.get(r, {}).get("code", ""),
                "action": action,
                "delta": int(r in a) - int(r in b),
            }
        )
    assert sum(d["delta"] for d in delta) == len(inv) - 112
    costs = []
    prices = []
    budgets = []
    for group in sorted({x["group"] for x in inv}):
        items = [x for x in inv if x["group"] <= group]
        q = quote(items, data, "consumed")
        n = sum(x["family"] != "P" for x in items)
        semi = sum(x["family"] == "S" for x in items)
        budgets.append(
            {
                "through": group,
                "add": sum(x["group"] == group for x in items),
                "chips": semi,
                "nonpassive": n,
                "placements": len(items),
                "non_USD": cost([x for x in q if x["family"] != "P"]),
                "all_USD": cost(q),
            }
        )
    for mode in ("consumed", "pooled", "after_min", "purchase"):
        q = quote(inv, data, mode)
        prices.extend(q)
        costs.append(
            {
                "case": mode,
                "codes": len(q),
                "parts": sum(x["units"] for x in q),
                "non_USD": cost([x for x in q if x["family"] != "P"]),
                "each_USD": cost(q),
                "five_USD": cost(q) * 5,
                "short_codes": " ".join(x["code"] for x in q if not x["enough"]),
            }
        )
    stats = summary()
    stats["gate_input_vectors"] = logic_trials()
    stats["r02_diff"] = dict(Counter(d["action"] for d in delta))
    stats["r02_unquantified"] = [v["id"] for v in old if v["quantity"] != "1"]
    stats["groups"] = budgets[-1]
    levels = list(stats["levels"].values())
    assert all(x["outer"][1] < y["outer"][0] for x, y in pairwise(levels))
    assert (
        stats["valid"] == stats["corners_proved"] == 18 and stats["gate2_V_min"] >= 2.5
    )
    assert all(t["ok"] for t in trials()) and all(stats["mutations_detected"].values())
    assert not any(t["pole_path_after_cut"] for t in transients())
    assert stats["journal"]["proposed_cs_margin_us"] > 0
    assert stats["rc_6A_exceed"] == stats["rc_trials"]
    out = {
        name + ".csv": table(rows)
        for name, rows in {
            "alternatives": simplify(inv, data),
            "prices": prices,
            "costs": costs,
            "counts": budgets,
            "delta": delta,
            "levels": loads(),
            "shorts": transients(),
            "challenges": trials(),
            "paths": traces(),
        }.items()
    }
    out["results.json"] = json.dumps(stats, indent=2, default=str) + "\n"
    for name, content in out.items():
        if emit:
            (P / name).write_text(content)
        else:
            assert (P / name).read_bytes() == content.encode(), name
    print("count", budgets[-1])
    print("five-board parts", costs[0])
    print("r02", stats["r02_diff"])
    print(
        f"PASS: {len(trials())} control trials, {stats['gate_input_vectors']} gate vectors, "
        f"{stats['journal']['cases']} record cases, {len(transients())} RC cases, "
        f"{len(stats['mutations_detected'])} negative controls"
    )
    print("HOLD: design study only. No schematic, assembly or powered release.")


if __name__ == "__main__":
    main(sys.argv[1:] == ["--emit"])
