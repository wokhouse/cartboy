"""Regenerate the review tables in unused scratch, or compare offline in memory."""

import argparse
import json
from decimal import Decimal
from pathlib import Path

import checks as t


def audit(code, blob):
    (s,) = blob["rows"]
    d = blob["detail"]
    valid = all(
        s[k] == d[k]
        for k in (
            "componentCode",
            "componentModelEn",
            "componentBrandEn",
            "componentSpecificationEn",
            "componentProductType",
            "componentLibraryType",
            "tiers",
        )
    )
    if (
        not valid
        or d["componentCode"] != code
        or blob["query"] != code
        or not blob["page_model"]
    ):
        raise ValueError(f"identity or tier mismatch {code}")
    if (
        set(blob["service"]) != {"Economic and Standard", "SMT Assembly"}
        or d["assemblyProcess"] != "SMT"
    ):
        raise ValueError("process")
    last = 0
    for lo, hi, price in d["tiers"]:
        if lo != last + 1 or price <= 0 or (hi != -1 and hi < lo):
            raise ValueError(code)
        last = hi
    if last != -1:
        raise ValueError("tier ceiling")


def costs(parts):
    # Extend the inherited, in-process snapshot for this call only.
    db = t.design.catalog()
    extra = {}
    for code in ("C711414", "C309062"):
        blob = json.loads(
            (t.HERE / "catalog" / f"{code}.json").read_text(), parse_float=Decimal
        )
        audit(code, blob)
        extra[code] = blob
    assert not db.keys() & extra.keys()
    a = t.design.candidate("select")
    b = {k: r for k, r in a.items() if k != "C8"}
    c = {k: r for k, r in b.items() if k not in ("R9", "R10")} | {"RN11": parts["RN11"]}
    cases = {
        "08E": t.design.candidate("08E"),
        "09": a,
        "reset": b,
        "array": c,
        "10": parts,
        "restore_filter": parts | {"C8": a["C8"]},
    }
    summaries = []
    prices = []
    db.update(extra)
    try:
        for key, rev in cases.items():
            for scenario in ("pool", "consumed", "patch", "after_min", "purchase"):
                summary, quote = t.design.cost(rev, scenario)
                summaries.append({"revision": key, "basis": scenario, **summary})
                if key == "10" and scenario == "pool":
                    prices = quote
    finally:
        for code in extra:
            del db[code]
    assert sum(q["demand"] for q in prices) == 5 * len(parts)
    assert {k for row in prices for k in row["refs"].split()} == parts.keys()
    return summaries, prices


def delta(parts):
    old = t.design.candidate("08E")
    prior = t.design.candidate("select")
    reasons = {
        "U2": "selector moved to U3 and RN1 in 09",
        "C5": "no U2 to bypass",
        "R2": "step now in RN1",
        "R3": "step now in RN1",
        "R1": "fixed upper feedback arm in 09",
        "RN1": "retains both off pulls; two arms select feedback",
        "U3": "PC16 reads permission; PB7 and PB8 float or sink",
        "RN10": "limits permission readback current",
        "C8": "reset-filter deviation; keep RN2 and TP05",
        "C2": "22 µF 1210; check bias, transient and application suitability",
        "C3": "absorbed into C2, not a straight deletion",
        "R9": "RN11.1:8",
        "R10": "RN11.4:5",
        "RN11": "independent outer arms; both center arms parked",
    }
    for ref in sorted(old.keys() | parts.keys()):
        r = parts.get(ref, old.get(ref))
        changed = ref in reasons
        action = (
            "remove"
            if ref not in parts
            else "add"
            if ref not in old
            else "keep"
            if not changed
            else "change"
        )
        yield {
            "Reference": ref,
            "Qty": int(ref in parts),
            "Part": r["mpn"],
            "Face": "front proposed",
            "Fit": "trial" if ref in parts else "absent",
            "Function": r["purpose"],
            "Disposition": action,
            "Condition": reasons.get(
                ref, "unchanged electrical role; qualification open"
            ),
            "08E": old.get(ref, {}).get("code", "-"),
            "09": prior.get(ref, {}).get("code", "-"),
            "10": parts.get(ref, {}).get("code", "-"),
            "pins10": parts.get(ref, {}).get("pins_by_number", "-"),
        }


def coverage(parts):
    risks = t.read(t.OLD / "coverage.csv")
    sites = t.read(t.OLD / "sites.csv")

    def issue(i):
        (one,) = [q for q in risks if int(q["id"]) == i]
        return one

    issue(1).update(
        refs="U3 J1 RN11 RN5 U13 U14 C25",
        decision="controlled source only; unpowered CC limits open",
        next_evidence="Check both Rd paths, common package loss, dead rail injection, both orientations, downgrade, surge and inrush.",
    )
    issue(6)["refs"] += " RN11"
    issue(10).update(
        refs="U1 U7 U8 U11 U10 U12 RN1 RN7 RN8 C2",
        next_evidence="Verify single-bank effective capacitance, switch stress, interruption, supply sequence, decay and weld.",
    )
    issue(11)["refs"] += " RN1 RN2 RN4"
    issue(11)["next_evidence"] = (
        "C8 omitted. Check PC3 option, TP05, noise and brownout, kill ordering, no retry and interrupted fault-record writes."
    )
    sites[0]["refs"] = "J1 RN11"
    for q in risks + sites:
        assert set(q["refs"].split()) <= parts.keys()
    return risks, sites


def results():
    rows = t.read(t.HERE / "parts.csv")
    parts = t.validate(rows)
    budgets, prices = costs(parts)
    risks, sites = coverage(parts)
    pins = [
        {"ref": r, "pin": pin, "net": net, "kind": "part" if r in parts else "bare"}
        for (r, pin), net in t.terminal_map(parts).items()
    ]
    report = {
        "scope": "electrical review; no board test or release",
        "policy": t.behavior(rows),
        "passives": t.passives(rows),
    }
    tables = {
        "budget": budgets,
        "prices": prices,
        "delta": list(delta(parts)),
        "coverage": risks,
        "sites": sites,
        "terminals": pins,
    }
    return {f"{k}.csv": t.design.budget.table(v) for k, v in tables.items()} | {
        "results.json": json.dumps(report, indent=2, sort_keys=True) + "\n"
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--new", type=Path)
    parser.add_argument("--check-export", type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("assertions required")
    if args.check_export:
        t.drawing(args.check_export, t.validate(t.read(t.HERE / "parts.csv")))
    if args.new:
        args.new.mkdir(exist_ok=False)
    for name, data in results().items():
        if args.new:
            (args.new / name).write_text(data)
        elif (t.HERE / name).read_bytes() != data.encode():
            raise RuntimeError(f"stale: {name}")
    print("lean 10: review only; tables and screens complete")
