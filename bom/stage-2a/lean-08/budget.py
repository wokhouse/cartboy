"""One candidate inventory. Count actual packages, not values, nets or array arms."""

import csv
import argparse
import io
import json
from decimal import Decimal as D
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = ROOT / "schematic/stage-2a/rearm-07"
ROUTED = HERE.parent / "minimum-04"
SEMI = ("U", "Q")
NONPASSIVE = SEMI + ("D", "SW", "J")
LIMITS = ((10, 15), (15, 20), (50, 65), (5, 8), (8, 12))


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def index(items):
    out = {}
    for r in items:
        ref = r["ref"]
        if not ref or ref in out or r["qty"] != "1" or not all(r.values()):
            raise ValueError("invalid reference, field or quantity: " + ref)
        out[ref] = r
    return out


def counts(items):
    ids = index(items)
    return (
        sum(k.startswith(SEMI) for k in ids),
        sum(k.startswith(NONPASSIVE) for k in ids),
        len(ids),
    )


def band(value, target, review):
    return "review" if value > review else "explain" if value > target else "target"


def baseline(path):
    src = index(read(path / "parts.csv"))
    terms = read(path / "terminals.csv")
    seen = set()
    groups = {}
    for r in terms:
        pair = r["ref"], r["pin"]
        if pair in seen or r["kind"] not in ("bare", "board"):
            raise ValueError(pair)
        seen.add(pair)
        if r["kind"] == "board":
            groups.setdefault(r["ref"], []).append(r["net"])
    if {k: r["pins_by_number"].split() for k, r in src.items()} != groups:
        raise ValueError("numbered population drift: " + str(path))
    return src


def reconcile(items):
    routed, old, proposed = baseline(ROUTED), baseline(OLD), index(items)
    # The immutable input seal covers the single inventory, not just its totals.
    if proposed != index(read(HERE / "parts.csv")) or any(
        r["status"] != "candidate" for r in items
    ):
        raise ValueError("not the reviewed proposal")
    drops = index(read(HERE / "retired.csv"))
    if set(drops) != (routed.keys() | old.keys()) - proposed.keys():
        raise ValueError("unexplained removal or overlapping retirement")
    nets = Counter(n for p in items for n in p["pins_by_number"].split())
    singles = {n for n, c in nets.items() if c == 1 and not n.startswith("nc")}
    if singles != {"pg", "clk", "dio", "tx", "rx"}:
        raise ValueError("unexplained single terminal")

    def delta(k, prior):
        if k not in prior:
            return "add" if k in proposed else "-"
        if k not in proposed:
            return "retire"
        if prior[k]["code"] != proposed[k]["code"]:
            return "replace"
        return (
            "rewire"
            if prior[k]["pins_by_number"] != proposed[k]["pins_by_number"]
            else "local match"
        )

    return [
        dict(
            ref=k,
            route03c=routed.get(k, {}).get("code", "-"),
            r07=old.get(k, {}).get("code", "-"),
            lean=proposed.get(k, {}).get("code", "-"),
            vs03c=delta(k, routed),
            vs07=delta(k, old),
            why=(proposed.get(k) or drops[k])["purpose"],
        )
        for k in sorted(routed.keys() | old.keys() | proposed.keys())
    ]


def catalog():
    # Keep the exact search/detail/page snapshots used by both comparison boards.
    data = {}
    for file, codes in [
        (ROUTED / "evidence/catalog.jsonl", None),
        (OLD.with_name("rearm-01") / "C42406136.json", {"C42406136"}),
        (
            HERE.parent / "r02/evidence/catalog.jsonl",
            {"C2680319", "C3235557", "C173315", "C5217079", "C22795"},
        ),
        (HERE.parent / "r03/evidence/added.jsonl", {"C304388"}),
        (HERE.parent / "r05/evidence/added.jsonl", {"C133954"}),
    ]:
        for line in file.read_text().splitlines():
            obj = json.loads(line, parse_float=D)
            code = obj["query"]
            if codes and code not in codes:
                continue
            if code in data or not obj["page_model"]:
                raise ValueError(code)
            (row,) = obj["rows"]
            d = obj["detail"]
            if d["componentCode"] != code or any(
                d[k] != row[k]
                for k in (
                    "componentCode",
                    "componentModelEn",
                    "componentBrandEn",
                    "componentSpecificationEn",
                    "componentLibraryType",
                    "tiers",
                )
            ):
                raise ValueError(code)
            data[code] = obj
    return data


def report(items):
    sem, np, n = counts(items)
    by_code = {}
    data = catalog()
    for r in items:
        k = r["code"]
        if k not in data:
            raise ValueError("unpriced " + k)
        d = data[k]["detail"]
        if (r["mpn"], r["maker"], r["package"]) != (
            d["componentModelEn"],
            d["componentBrandEn"],
            d["componentSpecificationEn"],
        ):
            raise ValueError("catalog mismatch " + k)
        by_code.setdefault(k, []).append(r["ref"])
    quotes = []
    for k, refs in sorted(by_code.items()):
        entry = data[k]
        d = entry["detail"]
        s = entry["rows"][0]
        demand = len(refs) * 5
        pool = max(d["leastNumber"], demand + d["lossNumber"])
        prices = [
            p for lo, hi, p in d["tiers"] if lo <= pool and (hi == -1 or pool <= hi)
        ]
        if len(prices) != 1 or pool > min(d["stockCount"], s["stockCount"]):
            raise ValueError("tier or stock " + k)
        kinds = {key.startswith(NONPASSIVE) for key in refs}
        if len(kinds) != 1:
            raise ValueError("mixed class " + k)
        quotes.append(
            dict(
                code=k,
                refs=" ".join(refs),
                np=int(kinds.pop()),
                demand=demand,
                minimum=d["leastNumber"],
                loss=d["lossNumber"],
                pool=pool,
                unit=prices[0],
                usd=prices[0] * pool,
                stock_search=s["stockCount"],
                stock_detail=d["stockCount"],
                process=d["assemblyProcess"],
                service=" / ".join(entry["service"]),
                library=d["componentLibraryType"],
                search_PT=entry["searchPT"],
                detail_PT=entry["detailPT"],
                page_PT=entry["pagePT"],
            )
        )
    each = sum(i["usd"] for i in quotes) / 5
    active = sum(i["usd"] * i["np"] for i in quotes) / 5
    result = dict(chips=sem, nonpassives=np, placements=n, np_each=active, each=each)
    for key, value, limits in zip(
        ("chip", "np", "placement", "np_cost", "cost"),
        list(result.values()),
        LIMITS,
        strict=True,
    ):
        result[key + "_band"] = band(value, *limits)
    return result, quotes


def table(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def publish(files, write):
    for name, s in files.items():
        path = HERE / name
        if write:
            path.write_text(s)
        elif path.read_bytes() != s.encode():
            raise ValueError("stale " + name)


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument(
        "--screen", type=Path, help="score a future inventory without changing any file"
    )
    args = parser.parse_args()
    if args.screen:
        result, _ = report(read(args.screen))
        print(result)
        return 2 if result["placement_band"] == "review" else 0
    summary = []
    for rev, folder in [("03c", ROUTED), ("07", OLD), ("lean-08", HERE)]:
        items = read(folder / "parts.csv")
        info, quotes = report(items)
        summary.append(dict(rev=rev, **info, **Counter(p["block"] for p in items)))
    audit = reconcile(items)
    publish(
        {
            "budget.csv": table(summary),
            "delta.csv": table(audit),
            "pricing.csv": table(quotes),
        },
        args.write,
    )
    print(table(summary).strip())
    if "review" in info.values():
        print("review:", ", ".join(k for k, v in info.items() if v == "review"))
    if info["placement_band"] == "review":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
