"""Reprice all sites for five identical boards; stored catalog evidence only."""

import json
import sys
from decimal import Decimal as D

from check import BASE, HERE, PRIOR, rows
from tables import serialize


def catalog():
    evidence = (BASE / "evidence/catalog.jsonl").read_text().splitlines()
    evidence.append((HERE.with_name("rearm-01") / "C42406136.json").read_text())
    archive = BASE.parent / "r02/evidence/catalog.jsonl"
    evidence += [
        line
        for line in archive.read_text().splitlines()
        if json.loads(line)["query"] in ("C2680319", "C3235557", "C5217079")
    ]
    (old,) = [line for line in evidence if json.loads(line)["query"] == "C352969"]
    evidence.remove(old)
    for revision, code in [("r03", "C304388"), ("r05", "C133954")]:
        rows_here = (
            (BASE.parent / revision / "evidence/added.jsonl").read_text().splitlines()
        )
        (match,) = [x for x in rows_here if json.loads(x)["query"] == code]
        evidence.append(match)
    data = {}
    for raw in evidence:
        item = json.loads(raw, parse_float=D)
        key = item["query"]
        if key in data:
            raise ValueError("duplicate catalog record: " + key)
        (search,) = item["rows"]
        detail = item["detail"]
        for k in (
            "componentCode",
            "componentModelEn",
            "componentBrandEn",
            "componentSpecificationEn",
            "componentLibraryType",
            "componentProductType",
            "tiers",
        ):
            if search[k] != detail[k]:
                raise ValueError(f"{key}: {k}")
        if key != detail["componentCode"] or not item["page_model"]:
            raise ValueError(key)
        if key in (
            "C42406136",
            "C3235557",
            "C2680319",
            "C5217079",
            "C133954",
            "C304388",
        ) and (
            detail["assemblyProcess"] != "SMT" or "SMT Assembly" not in item["service"]
        ):
            raise ValueError("unexpected assembly process")
        data[key] = item
    return data


def price(tiers, n, stock):
    matches = [p for lo, hi, p in tiers if lo <= n and (hi == -1 or n <= hi)]
    if n <= 0 or n > stock or len(matches) != 1:
        raise ValueError("not covered by one available price tier")
    return n * D(matches[0])


def quotes(parts, data):
    out = []
    for k, obj in data.items():
        (a,) = obj["rows"]
        b = obj["detail"]
        refs = [p["ref"] for p in parts if p["code"] == k]
        q = len(refs) * 5
        stock = min(a["stockCount"], b["stockCount"])
        m, l, h = b["leastNumber"], b["lossNumber"], b["leastPatchNumber"]
        row = {
            "code": k,
            "refs": " ".join(refs),
            "qty5": q,
            "stock": stock,
            "minimum": m,
            "loss": l,
            "patch": h,
            "conditional": int(k == "C49230424"),
            "service": " / ".join(obj["service"]),
            "asof_PT": obj["searchPT"],
        }
        for label, n in [
            ("consumed", q),
            ("pooled", max(m, q + l)),
            ("after", max(m, q) + l),
            ("with_patch", max(m, h, q + l)),
            ("purchase", max(m, b["minPurchaseNum"], q + l)),
        ]:
            row[label + "_n"] = n
            row[label + "_USD"] = price(b["tiers"], n, stock)
        row["unit_USD"] = row["consumed_USD"] / q
        out.append(row)
    return out


def tables(parts):
    data = catalog()
    previous = rows(PRIOR / "parts.csv")
    expected = {x["ref"]: x["code"] for x in previous}
    if len(previous) != len(expected):
        raise ValueError("duplicate prior reference")
    from check import IDENTITY

    expected.update({ref: code for ref, (_, code) in IDENTITY.items()})
    if len(parts) != len(expected) or {x["ref"]: x["code"] for x in parts} != expected:
        raise ValueError("incomplete or duplicate population")
    if set(expected.values()) != data.keys():
        raise ValueError("unpriced package or surplus code")
    for x in parts:
        d = data[x["code"]]["detail"]
        if (x["qty"], x["mpn"], x["maker"], x["package"]) != (
            "1",
            d["componentModelEn"],
            d["componentBrandEn"],
            d["componentSpecificationEn"],
        ):
            raise ValueError("catalog mismatch: " + x["ref"])
    price_rows = quotes(parts, data)
    by_code = {r["code"]: r["unit_USD"] for r in price_rows}
    nonpass = [
        {**p, "unit_USD": by_code[p["code"]]}
        for p in parts
        if p["ref"].startswith(("U", "Q", "D", "J", "SW"))
    ]
    blocks = []
    for name in ("levels", "controls", "draw", "charge", "logic", "stop"):
        group = [p for p in parts if p["block"] == name]
        blocks.append(
            {
                "block": name,
                "positions": len(group),
                "cost_USD": sum(by_code[p["code"]] for p in group),
            }
        )
    if sum(x["positions"] for x in blocks) != len(parts):
        raise ValueError("unassigned block")
    return {
        "non-passive-bom.csv": nonpass,
        "budget.csv": blocks,
        "pricing.csv": price_rows,
    }


def totals(result):
    pricing = result["pricing.csv"]
    return tuple(
        sum(row[k + "_USD"] for row in pricing) / 5 for k in ("consumed", "pooled")
    )


def pretty(rows):
    use = ["ref", "block", "mpn", "code", "purpose", "status"]
    text = "# rearm-07 · non-passives · review only\n\n[all placements](parts.csv) · [outside the board](../../../bom/stage-2a/minimum-04/external.csv) · [pooled pricing](pricing.csv)\n\n"
    text += "| " + " | ".join(use) + " |\n|" + "---|" * len(use) + "\n"
    return text + "".join("| " + " | ".join(x[k] for k in use) + " |\n" for x in rows)


def reports():
    result = tables(rows(HERE / "parts.csv"))
    return {
        **{k: serialize(v) for k, v in result.items()},
        "non-passive-bom.md": pretty(result["non-passive-bom.csv"]),
    }


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    assembled = reports()
    if len(sys.argv) == 3 and sys.argv[1] == "--stdout":
        print(assembled[sys.argv[2]], end="")
    elif len(sys.argv) > 1:
        raise SystemExit("expected no args or --stdout FILENAME")
    else:
        for name, text in assembled.items():
            if (HERE / name).read_text() != text:
                raise ValueError("stale: " + name)
        parts = rows(HERE / "parts.csv")
        t = tables(parts)
        print(
            "placements, non-passives, packages, codes:",
            len(parts),
            len(t["non-passive-bom.csv"]),
            sum(p["ref"].startswith(("U", "Q")) for p in parts),
            len(t["pricing.csv"]),
        )
        print("per board, consumed and pooled USD:", *totals(t))
