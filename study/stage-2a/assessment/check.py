#!/usr/bin/env python3
"""Five-board material screen. Read-only unless --write. Exit 0 is not a release."""

import argparse
import csv
import hashlib
import io
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOM = HERE.parent.parent.parent / "bom" / "stage-2a"
OLD, NEW = BOM / "minimum-03", BOM / "minimum-04"
SENSOR = "C49230424"
SWAP = {"C594377": "C587667"}

PINS_03 = {
    "parts.csv": "400921088519f53f7cf27c045e51c21235ffd7ed2a9417636aea469af973b0dc",
    "pricing.csv": "9a549b39f60a77b6bf3aa69aff06db3c4832279776d28f92d7f8646e3ae2ad5a",
    "evidence/catalog.jsonl": "98fcf2825a977024ae9fd0752cc2f31d1a2c0b878af1154e4a48a10dd8b37b16",
    "evidence/catalog-origin.csv": "9f33bb17ea9402525e0ed67f4293245a7fb3eabe9592e3de95a00598669e60e4",
}
PINS_04 = {
    "evidence/catalog.jsonl": "7874555d748be41acfe499ef4d69a6a98c8d11c4608846df0ac7fcf71987d69c",
    "evidence/catalog-origin.csv": "3f144da19b4667b682fd596bea73f0661295324e5e638526598c97c94931bed6",
    "evidence/cutoff.jsonl": "5455a6b962b20f3bc9d08dd8eeb2dd58a08d53d1b5b34dedc66cfa83d7e89bf9",
    "evidence/sources.csv": "a4f80d87749b38043c97ba4aca662ee77f470e1e679d5c117b78bbb740df442d",
    "evidence/JST-AUH.pdf": "b9cc3a1956ab5ba101bcd46460a363595a2ddf318d118e1b4e08e08817f581fe",
}

# Each entry is an open check, not a footprint assignment. Page numbers are 1-based.
CHIP_R = "nominal 0603 only: verify terminations, lands, paste and power rating"
HOLDS = {
    "C3189972": "DMQ p33: check pin 1, six lands, mask and paste clearance",
    "C2045043": "trial 0806: check TDK terminal span, heat and saturation limits",
    "C15850": "0805: verify lands and capacitance under bias, especially C21 timing",
    "C85980": "0603: check 4.7 nF C0G reel, lands and feedback placement",
    "C861534": CHIP_R,
    "C861207": CHIP_R,
    "C326728": "0603: check precision reel and lands for feedback, threshold and recovery",
    "C2651913": "DCT p23: verify eight leads against DCT, not a generic MSOP",
    "C1525": "0402: verify lands, paste and each local bypass or reset site",
    "C874126": "YC/TC p6 fig 11: verify isolated pairs, pitch and eight lands per array",
    "C49118551": "WCH p38: verify QSOP28 row span, pin 1 and shared leads",
    "C1779": "0805: check lands, voltage rating and capacitance under bias",
    "C318884": "XKB p1: check A/B and C/D contacts, height and access",
    "C264519": "Everlight p9: check 1/2/3 cathodes, color order and reel orientation",
    "C425239": "family drawing only (C173315): verify exact eight lands and isolated pairs",
    "C95204": "0603: check precision reel and lands; R17 and R18 share the 10k part",
    SENSOR: "YTL pp3-5: TM ground/open conflict, reel, pin 1, ring, air bore, pickup and reflow",
    "C19725033": "DLH p30: check pad 11, paste split, thermal path and inspection",
    "C165948": "HRO p1: check 12 tails, four shield joints, slots, solder fill and edge datum",
    "C23186": CHIP_R,
    "C25803": CHIP_R,
    "C23228": "0603: verify 680 ohm reel, lands, power and charger program tolerance",
    "C20917": "AO p1: verify SOT-23 top vs bottom, gate/source/drain and pin 1",
    "C15516": "DSK p25: check pad 11, paste split, thermal path and inspection",
    "C167217": "trial 7x6.6 mm: check exact terminal spacing, height and saturation",
    "C122837": "TI pp24/30: DSG0008A WSON, not generic UDFN; check grounded center, paste and moisture exposure",
    "C5212335": "TI pp17/32: DYY0014A thin, 14 leads at 0.5 mm; check pin 1, mask and paste",
    "C352969": "TI pp19/27: DCU0008A, not DCT; check 0.5 mm pitch, paste and timing node",
    "C19269772": "TI pp35/50: DYY0014A thin despite short label; check 0.5 mm pitch, mask and paste",
    "C15849": "0603: verify C20 lands, bias and actual recovery delay",
    "C23178": "0603: verify R20 lands, timing tolerance and leakage",
    "C594377": "JST pp1-4: reconcile right angle/1A text with top entry; check three lands, two anchors, crimp and polarity",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8")), strict=True))


def unique(rows, name):
    by_key = {r[name]: r for r in rows}
    require(len(by_key) == len(rows), "duplicate " + name)
    return by_key


def records(data):
    def obj(pairs):
        parsed = dict(pairs)
        require(len(parsed) == len(pairs), "duplicate key")
        return parsed

    return [
        json.loads(line, parse_float=D, object_pairs_hook=obj)
        for line in data.splitlines()
    ]


@dataclass(frozen=True)
class Order:
    code: str
    refs: tuple
    quote: dict
    origin: dict

    @property
    def detail(self):
        return self.quote["detail"]

    @property
    def stock(self):
        return min(self.quote["rows"][0]["stockCount"], self.detail["stockCount"])

    @property
    def category(self):
        prefix = self.refs[0][0]
        if prefix in "UQ":
            return "semiconductor"
        return "other nonpassive" if prefix in "DJS" else "passive"

    def quantities(self, boards=5):
        # One distinct purchasing line per code, including repeated and cross-block references.
        q = len(self.refs) * boards
        d = self.detail
        m, loss = d["leastNumber"], d["lossNumber"]
        return {
            "consumed": q,
            "pooled": max(m, q + loss),
            "after": max(m, q) + loss,
            "with_patch": max(m, d["leastPatchNumber"], q + loss),
            "purchase": max(m, d["minPurchaseNum"], q + loss),
        }

    def tier(self, n):
        require(0 < n <= self.stock, f"{self.code} quantity {n} vs stock {self.stock}")
        bands = self.detail["tiers"]
        hits = [b for b in bands if b[0] <= n and (b[1] == -1 or n <= b[1])]
        require(len(hits) == 1 and hits[0][2] > 0, f"{self.code} tier at {n}")
        return hits[0]

    def cost(self, n):
        return self.tier(n)[2] * n


def total(group, case, boards=5, *, smt=False, np=False):
    return sum(
        line.cost(line.quantities(boards)[case])
        for line in group.values()
        if (not smt or line.code != SENSOR) and (not np or line.category != "passive")
    )


def patch_run(group):
    # Conditional only: what if the minimum is on actual placements, not billed pieces?
    return max(
        [5]
        + [
            (x.detail["leastPatchNumber"] + len(x.refs) - 1) // len(x.refs)
            for x in group.values()
        ]
    )


def validate_quote(code, q):
    # The archive retains only exact hits, even for searches with substring hits.
    require(q["total"] >= 1 and len(q["rows"]) == 1, code + " search")
    s, d = q["rows"][0], q["detail"]
    require(q["page_model"] is True and d["componentCode"] == code, code + " page/code")
    for key in (
        "componentCode",
        "componentBrandEn",
        "componentModelEn",
        "componentSpecificationEn",
        "componentProductType",
        "componentLibraryType",
        "tiers",
        "lossNumber",
        "leastPatchNumber",
        "minPurchaseNum",
        "preMinPurchaseNum",
    ):
        require(s[key] == d[key], code + " search/detail " + key)
    require(
        d["componentLibraryType"] in ("base", "expand")
        and d["componentProductType"] == 0,
        code + " library/product",
    )
    start = 1
    for lo, hi, unit in d["tiers"]:
        require(
            type(lo) is int
            and type(hi) is int
            and start == lo > 0
            and (hi == -1 or hi >= lo)
            and unit > 0,
            code + " tier sequence",
        )
        start = hi + 1
    require(start == 0, code + " missing last tier")
    times = [datetime.fromisoformat(q[k]) for k in ("searchPT", "detailPT", "pagePT")]
    require(
        all(t.utcoffset() == timedelta(hours=-8) for t in times)
        and times == sorted(times),
        code + " timestamp",
    )
    mode, process, page = (
        ("manualWeld", "THT", "Wave Soldering")
        if code == SENSOR
        else ("smtWeld", "SMT", "SMT Assembly")
    )
    require(
        d["assemblyMode"] == d["assemblyModeBatch"] == mode
        and d["assemblyProcess"] == process
        and q["service"] == ["Economic and Standard", page],
        code + " process/service",
    )
    counts = [
        d[k]
        for k in (
            "leastNumber",
            "leastPatchNumber",
            "minPurchaseNum",
            "lossNumber",
            "preMinPurchaseNum",
            "stockCount",
        )
    ] + [s["stockCount"]]
    require(all(type(n) is int and n >= 0 for n in counts), code + " counts")


def basket(parts, catalog, origins):
    locations = unique(origins, "code")
    quotes = unique(catalog, "query")
    refs = unique(parts, "ref")
    require(
        {p["code"] for p in parts} == quotes.keys() == locations.keys(), "code coverage"
    )
    for code, q in quotes.items():
        validate_quote(code, q)
    groups = {code: [] for code in quotes}
    for ref, p in refs.items():
        require(p["qty"] == "1", ref + " qty")
        code = p["code"]
        d = quotes[code]["detail"]
        require(
            (p["mpn"], p["maker"], p["package"])
            == (
                d["componentModelEn"],
                d["componentBrandEn"],
                d["componentSpecificationEn"],
            ),
            ref + " identity",
        )
        groups[code].append(ref)
    return {c: Order(c, tuple(groups[c]), q, locations[c]) for c, q in quotes.items()}


def check_prices(group, rows, revision):
    # Reprice independently, then require the upstream inventory to agree, not vice versa.
    prices = unique(rows, "code")
    require(prices.keys() == group.keys(), revision + " price coverage")
    for code, line in group.items():
        row, d, qty = prices[code], line.detail, line.quantities()
        require(
            row["refs"].split() == list(line.refs)
            and int(row["stock"]) == line.stock
            and int(row["qty5"]) == qty["consumed"]
            and int(row["minimum"]) == d["leastNumber"]
            and int(row["loss"]) == d["lossNumber"]
            and int(row["patch"]) == d["leastPatchNumber"]
            and D(row["unit_USD"]) == line.tier(qty["consumed"])[2]
            and row["asof_PT"] == line.quote["searchPT"]
            and row["service"] == " / ".join(line.quote["service"])
            and row["conditional"] == str(int(code == SENSOR)),
            revision + " " + code + " price row",
        )
        for label, n in qty.items():
            require(
                int(row[label + "_n"]) == n and D(row[label + "_USD"]) == line.cost(n),
                code + " " + label + " disagrees with " + revision,
            )


def check_pullup(parts):
    refs = unique(parts, "ref")
    r17, r18 = refs["R17"], refs["R18"]
    require(
        r18["code"] == "C95204"
        and r18["pins_by_number"] == "v33 clear"
        and r18["rating"] == "10 kΩ ±0.1%"
        and all(
            r18[k] == r17[k] for k in ("code", "maker", "mpn", "package", "rating")
        ),
        "R18 must match R17 (C95204) on v33 clear",
    )


def load(old=OLD, new=NEW, parts=None):
    def read(folder, pins, revision, part_file):
        # The old basket and both archives are fixed. Read final quantities from minimum-04.
        data = {
            "parts.csv": part_file.read_bytes(),
            "pricing.csv": (folder / "pricing.csv").read_bytes(),
        }
        for name, digest in pins.items():
            if name not in data:
                data[name] = (folder / name).read_bytes()
            require(
                hashlib.sha256(data[name]).hexdigest() == digest,
                "digest mismatch: " + name,
            )
        fitted = table(data["parts.csv"])
        if revision == "minimum-04":
            check_pullup(fitted)
        group = basket(
            fitted,
            records(data["evidence/catalog.jsonl"]),
            table(data["evidence/catalog-origin.csv"]),
        )
        check_prices(group, table(data["pricing.csv"]), revision)
        return group, data

    base, _ = read(old, PINS_03, "minimum-03", old / "parts.csv")
    current, b = read(new, PINS_04, "minimum-04", parts or new / "parts.csv")
    added = records(b["evidence/cutoff.jsonl"])
    require(
        current.keys() == HOLDS.keys()
        and base.keys() - current.keys() == set(SWAP.values())
        and current.keys() - base.keys() == unique(added, "query").keys(),
        "change coverage",
    )
    for code, line in current.items():
        if code in base:
            require(
                (line.origin, line.quote) == (base[code].origin, base[code].quote),
                code + " carried record",
            )
        else:
            k = int(line.origin["line"])
            require(
                line.origin["file"] == "evidence/cutoff.jsonl"
                and 1 <= k <= len(added)
                and added[k - 1] == line.quote,
                code + " cutoff origin",
            )
    return base, current


def sheet(old, new):
    rows = []
    for code, line in new.items():
        q, d = line.quote, line.detail
        search = q["rows"][0]
        prior = old.get(SWAP.get(code, code))
        row = {
            "code": code,
            "refs": " ".join(line.refs),
            "qty5": 5 * len(line.refs),
            "mpn": d["componentModelEn"],
            "maker": d["componentBrandEn"],
            "package": d["componentSpecificationEn"],
            "category": line.category,
            "prior_code": prior.code if prior else "",
            "prior_refs": " ".join(prior.refs) if prior else "",
            "prior_searchPT": prior.quote["searchPT"] if prior else "",
            "prior_detailPT": prior.quote["detailPT"] if prior else "",
            "prior_pagePT": prior.quote["pagePT"] if prior else "",
            "origin": f"{line.origin['file']}:{line.origin['line']}",
            "searchPT": q["searchPT"],
            "detailPT": q["detailPT"],
            "pagePT": q["pagePT"],
            "page_model": q["page_model"],
            "library": d["componentLibraryType"],
            "product_type": d["componentProductType"],
            "preferred": search["preferredComponentFlag"],
            "service": " / ".join(q["service"]),
            "assemblyProcess": d["assemblyProcess"],
            "assemblyMode": d["assemblyMode"],
            "assemblyModeBatch": d["assemblyModeBatch"],
            "xrayFlag": d["xrayFlag"],
            "specialComponentFee": d["fees"]["specialComponentFee"],
            "search_stock": search["stockCount"],
            "detail_stock": d["stockCount"],
            "stock": line.stock,
            "process_screen": "HOLD: wave vs reflow"
            if code == SENSOR
            else "listed SMT",
            "footprint_hold": HOLDS[code],
            "freeze": "HOLD",
        }
        qty = line.quantities()
        row.update(
            {
                key: d[key]
                for key in (
                    "leastNumber",
                    "lossNumber",
                    "leastPatchNumber",
                    "minPurchaseNum",
                    "preMinPurchaseNum",
                )
            }
        )
        row["patch_shortfall"] = max(0, d["leastPatchNumber"] - qty["consumed"])
        row["stock_less_max5"] = line.stock - max(qty.values())
        row["preorder_shortfall"] = max(0, d["preMinPurchaseNum"] - line.stock)
        row["price_scope"] = (
            "conditional only" if code == SENSOR else "listed parts only"
        )
        # One common tier happens to cover all five scenarios for these pinned inputs.
        lo, hi, unit = line.tier(qty["consumed"])
        row.update(tier_start=lo, tier_end=hi, unit_USD=unit)
        for label, n in qty.items():
            require(
                line.tier(n) == [lo, hi, unit], code + " needs separate tier columns"
            )
            row[label + "_n"] = n
            row[label + "_USD"] = line.cost(n)
            if label in ("consumed", "pooled", "after"):
                # A new line has no predecessor. This is not an unpriced component.
                before = prior.cost(prior.quantities()[label]) if prior else D(0)
                row[label + "_delta_USD"] = line.cost(n) - before
        rows.append(row)
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def cost_report(old, new):
    lines = [
        "| five boards, usd | 03 lot | 04 pieces | 04 lot less `U4` | 04 lot | 03 → 04 per board | change per board |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for case in ("consumed", "pooled", "after", "with_patch", "purchase"):
        before, lot = total(old, case), total(new, case)
        pieces = sum(x.quantities()[case] for x in new.values())
        lines.append(
            f"| {case} | {before:.4f} | {pieces} | {total(new, case, smt=True):.4f} | "
            f"{lot:.4f} | {before / 5:.5f} → {lot / 5:.5f} | {(lot - before) / 5:+.5f} |"
        )

    def counts(group):
        sites = sum(len(x.refs) for x in group.values())
        semi = sum(len(x.refs) for x in group.values() if x.category == "semiconductor")
        np = sum(len(x.refs) for x in group.values() if x.category != "passive")
        ext = [
            x for x in group.values() if x.detail["componentLibraryType"] == "expand"
        ]
        return (
            f"{sites} sites ({semi} semiconductor, {np} non-passive, {sites - np} passive); "
            f"{len(ext)}/{len(group)} extended codes ({sum(len(x.refs) for x in ext)} sites)"
        )

    smt = [x for x in new.values() if x.detail["assemblyProcess"] == "SMT"]
    sensor = total(new, "pooled") - total(new, "pooled", smt=True)
    (j2,) = SWAP
    partial = total(new, "pooled", smt=True) - new[j2].cost(
        new[j2].quantities()["pooled"]
    )
    new_j2, old_j2 = new[j2], old[SWAP[j2]]
    header = (
        new_j2.cost(new_j2.quantities()["consumed"])
        - old_j2.cost(old_j2.quantities()["consumed"])
    ) / 5
    extra = (total(new, "consumed") - total(old, "consumed")) / 5 - header
    deficits = sum(x.detail["leastPatchNumber"] > len(x.refs) * 5 for x in new.values())
    n, m = patch_run(new), patch_run(old)
    lines += [
        "",
        f"- minimum-03: {counts(old)}.",
        (
            f"- minimum-04: {counts(new)}. "
            f"{len(smt)}/{len(new)} codes ({sum(len(x.refs) for x in smt)} sites) list surface mount."
        ),
        (
            f"- per board, consumed: stop additions ${extra:.5f}; `J2` header change {header:+.5f} usd. "
            f"non-passives ${total(old, 'consumed', np=True) / 5:.5f} → ${total(new, 'consumed', np=True) / 5:.5f} "
            f"(${total(new, 'pooled', np=True) / 5:.5f} pooled)."
        ),
        (
            f"- `U4` is conditional (${sensor:.4f} per pooled lot). excluding both `U4` and `J2` "
            f"leaves ${partial:.4f} pooled, not a complete board."
        ),
        (
            f"- if `leastPatchNumber` governs fitted quantities, {deficits} lines fall short. "
            f"pooled lots at implied minimums: 04 ${total(new, 'pooled', n):.4f} ({n} boards), "
            f"03 ${total(old, 'pooled', m):.4f} ({m} boards)."
        ),
    ]
    return "\n".join(lines)


def update_doc(doc, report):
    begin, end = "<!-- cost:start -->", "<!-- cost:end -->"
    require(
        doc.count(begin) == doc.count(end) == 1 and doc.index(begin) < doc.index(end),
        "missing or misplaced cost markers in README.md",
    )
    return (
        doc[: doc.index(begin) + len(begin)]
        + "\n"
        + report
        + "\n"
        + doc[doc.index(end) :]
    )


def summary(new, report):
    print(
        "HOLD | archived materials only; stock unreserved; manufacturing and unresolved lines unknown"
    )
    print("minimum-04 R18=C95204; vs minimum-03")
    print(report)
    deficits = [
        x.code for x in new.values() if x.detail["leastPatchNumber"] > len(x.refs) * 5
    ]
    print(f"patch minimum above fitted count ({len(deficits)} codes):", *deficits)
    print("lowest historical stock / largest modeled five-board count:")
    for line in sorted(
        new.values(), key=lambda x: x.stock - max(x.quantities().values())
    )[:3]:
        print(
            f"  {line.refs[0]} {line.code}: {line.stock}/{max(line.quantities().values())} "
            f"at {line.quote['detailPT']}"
        )
    print(
        "U4 conditional only (wave vs reflow). J2 mounting and external harness unresolved."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", type=Path, default=OLD)
    parser.add_argument("--new", type=Path, default=NEW)
    parser.add_argument(
        "--parts",
        type=Path,
        help="override final parts.csv; must reconcile to minimum-04 pricing",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--csv", action="store_true", help="print the final order sheet only"
    )
    mode.add_argument(
        "--write",
        "--regen",
        action="store_true",
        help="refresh orders.csv and the README cost block",
    )
    args = parser.parse_args()
    old, new = load(args.old, args.new, args.parts)
    rendered = sheet(old, new)
    if args.csv:
        sys.stdout.buffer.write(rendered.encode("utf-8"))
        return
    report = cost_report(old, new)
    orders, doc = HERE / "orders.csv", HERE / "README.md"
    updated = update_doc(doc.read_text(encoding="utf-8"), report)
    if args.write:
        require(
            not orders.is_symlink() and not doc.is_symlink(),
            "refusing symlinked reports",
        )
        orders.write_bytes(rendered.encode("utf-8"))
        doc.write_bytes(updated.encode("utf-8"))
    for path, expected in ((orders, rendered), (doc, updated)):
        require(
            path.is_file() and path.read_text(encoding="utf-8") == expected,
            path.name + " differs; review inputs, then regenerate with --write",
        )
    summary(new, report)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, IndexError, TypeError, csv.Error) as error:
        sys.exit(f"cannot replay: {error}")
