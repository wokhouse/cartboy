"""Replay the .35 stock snapshot; no account, network, price estimate or release."""

import csv
import json
import math
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

folder = Path(__file__).resolve().parent
stage = folder.parent
parts = [
    p
    for p in csv.DictReader((stage / "pocket-33/parts.csv").read_text().splitlines())
    if p["fit"] == "fit"
]
assert len(parts) == len({p["ref"] for p in parts}) == 142
assert (stage / "pocket-33/parts.csv").read_bytes() == (
    stage / "pocket-34/parts.csv"
).read_bytes()
rows = []
stock = [
    json.loads(s) for s in (folder / "reports/catalog.jsonl").read_text().splitlines()
]
book = {s["code"]: s for s in stock}
assert len(book) == len(stock)
assert set(book) <= {r["code"] for r in parts}
for k in sorted({r["code"] for r in parts}):
    items = [p for p in parts if p["code"] == k]
    n = 5 * len(items)
    mpn = items[0]["mpn"]
    maker = items[0]["maker"]
    assert all(
        p["qty"] == "1" and (p["mpn"], p["maker"]) == (mpn, maker) for p in items
    )
    row = {
        "code": k,
        "mpn": mpn,
        "refs": " ".join(p["ref"] for p in items),
        "need": n,
        "loss_screen": "",
        "search_qty": "",
        "detail_qty": "",
        "time_pt": "",
        "package": "",
        "process": "",
        "page_process": "",
        "decision": "not checked",
    }
    if k in book:
        q = book[k]
        a, b, p = q["search"], q["detail"], q["page"]
        assert (
            q["query"]["keyword"]
            == a["componentCode"]
            == b["componentCode"]
            == p["JLCPCB Part #"]
            == k
        )
        take = max(
            n + b["lossNumber"] + math.ceil(n * b["largeUsageLossRatio"]),
            b["leastPatchNumber"],
            b["leastNumber"],
        )
        flags = []
        if not (
            a["componentBrandEn"] == b["componentBrandEn"] == p["Manufacturer"] == maker
            and a["componentModelEn"] == b["componentModelEn"] == p["MFR.Part #"] == mpn
        ):
            flags.append("identity")
        if not (
            a["componentLibraryType"] == b["componentLibraryType"]
            and a["componentSpecificationEn"]
            == b["componentSpecificationEn"]
            == p["Package"]
        ):
            flags.append("package or library")
        if q["search_prices"] != q["detail_prices"] or not q["detail_prices"]:
            flags.append("price tiers")
        if min(a["stockCount"], b["stockCount"]) < take:
            flags.append("short")
        if not (
            "Standard" in p["PCBA Type"]
            and b["assemblyProcess"] == "SMT"
            and p["Assembly Type"] == "SMT Assembly"
        ):
            flags.append("process")
        t = datetime.fromisoformat(q["sources"][1]["time_utc"]).astimezone(
            ZoneInfo("America/Los_Angeles")
        )
        row.update(
            loss_screen=take,
            search_qty=a["stockCount"],
            detail_qty=b["stockCount"],
            time_pt=t.isoformat(),
            package=p["Package"],
            process=b["assemblyProcess"],
            page_process=p["Assembly Type"],
            decision=";".join(flags) or "catalog only",
        )
    rows.append(row)
with open(sys.argv[1], "w") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
assert len(rows) == 62 and sum(int(str(r["need"])) for r in rows) == 710
print(
    "read",
    len(book),
    "of",
    len(rows),
    "codes.",
    sum(r["decision"] == "catalog only" for r in rows),
    "catalog-only. Non-clear:",
    [(r["code"], r["decision"]) for r in rows if r["decision"] != "catalog only"],
)
