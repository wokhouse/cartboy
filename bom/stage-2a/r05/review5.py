"""Read-only by default. Compare generated artifacts to the frozen study."""

import json
import sys
from collections import Counter
from decimal import Decimal as D
from itertools import pairwise, product
from pathlib import Path

import desk

P = Path(__file__).resolve().parent
R = P.parent
sys.path.insert(0, str(R / "r03"))
import study
from review import cost, quote, read, table

sys.path.insert(0, str(R / "r04"))
import power

if not __debug__:
    raise SystemExit("assertions required")


def index(inv):
    ref = {x["id"]: x for x in inv}
    assert len(ref) == len(inv) and all(x["id"] and x["quantity"] == "1" for x in inv)
    return ref


def validate(inv, cat):
    by = index(inv)
    orig = read(R / "r03/inventory.csv")
    assert {(r["id"], r["code"]) for r in orig[:29]} == {
        (r["id"], r["code"]) for r in inv[:29]
    }
    assert "Ug" not in by
    assert [i["id"] for i in inv] == [i["id"] for i in read(P / "inventory.csv")]
    for x in inv:
        assert (
            x["family"] in ["S", "N", "P"]
            and x["purpose"]
            and x["decision"] == "conditional"
        )
        rec = cat[x["code"]]
        (a,) = rec["rows"]
        b = rec["detail"]
        assert rec["page_model"] and rec["service"]
        assert all(
            a[k] == b[k]
            for k in [
                "componentCode",
                "componentModelEn",
                "componentLibraryType",
                "componentProductType",
                "tiers",
            ]
        )
        assert all(hi + 1 == lo for (_, hi, _), (lo, _, _) in pairwise(b["tiers"]))
        assert (x["mpn"], x["package"], x["code"], x["manufacturer"]) == (
            b["componentModelEn"],
            b["componentSpecificationEn"],
            b["componentCode"],
            b["componentBrandEn"],
        )
        assert x["id"] == "U3" or (
            "SMT Assembly" in rec["service"] and b["assemblyProcess"] == "SMT"
        )
    for k, c in {
        "Utoken": "C2919014",
        "UfA": "C350561",
        "UfB": "C350561",
        "Rga": "C17987",
        "Rgb": "C17987",
        "RtopA": "C23356",
        "RtopB": "C23356",
        "RbaseA": "C110776",
        "RbaseB": "C110776",
        "Lguard": "C2041319",
        "R50": "C304388",
        "Dfree": "C154714",
        "Uref": "C11334",
        "CdelayA": "C85980",
        "CdelayB": "C85980",
        "RriseA": "C705789",
        "RriseB": "C705789",
        "UfastA": "C129325",
        "UfastB": "C129325",
        "Ublank": "C3658338",
        "Ut": "C133954",
        "Rblank1": "C95204",
        "Rblank2": "C705767",
        "Rmin1": "C25803",
        "Rmin2": "C21190",
    }.items():
        assert by[k]["code"] == c, k
    assert [by["Rl" + str(i)]["code"] for i in range(1, 7)] == [
        "C705767",
        "C705746",
        "C861538",
        "C861538",
        "C861565",
        "C667093",
    ]
    chips = {s for s in by if s.startswith("U")}
    assert {s for r in read(P / "ports.csv") for s in r["references"].split()} == chips
    passive = [x for k, x in by.items() if k.startswith("Cbank")]
    loads = [x["purpose"].split(": ")[1].split() for x in passive]
    assert all(0 < len(v) <= 4 for v in loads)
    refs = [s for v in loads for s in v]
    own = {
        "U1",
        "U2",
        "U3",
        "U4",
        "U6",
        "U11",
        "Ucc",
        "Uin",
        "Umux",
        "U5",
        "U5A",
        "Ubat",
        "U12",
        "UpA",
        "UpB",
        "U17",
        "U17B",
        "Umem",
    }
    assert len(set(refs)) == len(refs) and set(refs) == chips - own
    assert [int(x["pin"]) for x in read(P / "pins.csv")] == list(range(1, 29))
    coverage = read(P / "coverage.csv")
    assert [int(x["gap"]) for x in coverage] == list(range(1, 13))
    assert {x["outcome"] for x in coverage} == {
        x["id"] for x in read(R / "requirements-01/matrix.csv")
    }
    assert all(
        set(x["roles"].split()) <= by.keys() and x["remaining_test"] for x in coverage
    )


def inputs():
    inv = read(P / "inventory.csv")
    cat = {}
    for file in (
        "r02/evidence/catalog.jsonl",
        "r03/evidence/added.jsonl",
        "r04/evidence/added.jsonl",
        "r05/evidence/added.jsonl",
    ):
        for line in (R / file).read_text().splitlines():
            obj = json.loads(line, parse_float=D)
            assert obj["query"] not in cat
            cat[obj["query"]] = obj
    validate(inv, cat)
    return inv, cat


def tally(name, inv, cat, model="consumed"):
    index(inv)
    lines = quote(inv, cat, model)
    return {
        "scope": name,
        "model": model,
        "placements": len(inv),
        "semis": sum(x["family"] == "S" for x in inv),
        "nonpassive": sum(x["family"] != "P" for x in inv),
        "codes": len(lines),
        "non_USD": cost([t for t in lines if t["family"] != "P"]),
        "parts_USD": cost(lines),
        "five_USD": 5 * cost(lines),
        "short": " ".join(t["code"] for t in lines if not t["enough"]),
    }


def counts(inv, cat):
    by = index(inv)
    old = [read(R / v / "inventory.csv") for v in ("r03", "r04")]
    totals = [tally(n, x, cat) for n, x in zip(("r03", "r04"), old)]
    totals.extend(
        tally("r05 trial", inv, cat, m)
        for m in ("consumed", "pooled", "after_min", "purchase")
    )
    for group in sorted({x["group"] for x in inv}):
        totals.append(
            tally("through " + group, [x for x in inv if x["group"] <= group], cat)
        )
    # Cost a cut of the actual parts only. These are not working configurations.
    tiers = read(R / "r04/allowance.csv")
    fixed = []
    for i, t in enumerate(tiers):
        fixed.extend(t["added"].split())
        if i >= 2:
            totals.append(tally("fixed: " + t["scope"], [by[s] for s in fixed], cat))
    blocks = [
        "Ucc",
        "Uin",
        "Umux",
        "U5A",
        "U5",
        "U17",
        "U17B",
        "Qa",
        "Qb",
        "UfastA",
        "Ut",
        "Umem",
    ]
    support = [
        "Ccc",
        "Cin",
        "C9",
        "Cmid",
        "Cmem",
        "Rga",
        "Rgb",
        "Rda",
        "Rdb",
        "RtimeA",
        "CtimeA",
        "R50",
    ]
    for name, ids in [
        ("12 blocks, no support", fixed + blocks),
        ("add 12 support", fixed + blocks + support),
    ]:
        totals.append(tally(name, [by[s] for s in ids], cat))
    totals.append(
        tally(
            "free sensing, agreement, cutoffs and bypass (not operational)",
            [x for x in inv if x["group"][:2] in ("01", "02", "03", "04", "05", "07")],
            cat,
        )
    )
    totals.append(
        tally(
            "ideal all-in-one protection and monitoring: pay only first five groups",
            [x for x in inv if x["group"][:2] < "06"],
            cat,
        )
    )
    # More integration: replace representative power and guard blocks with hypothetical zero-size hardware.
    totals.append(
        tally(
            "zero-size inlet, charge, ADC, interlock, status and timers, retain actuator chain",
            [x for x in inv if x["id"] in fixed or x["group"].startswith("07")],
            cat,
        )
    )
    return totals + trade(inv, cat)


def trade(inv, cat):
    # The hypothetical bus still needs pins. Allow two separate 4k7 pulls in one package.
    replaced = {
        "U11",
        "L2",
        "C18",
        "C19",
        "C20",
        "C22",
        "R35",
        "R36",
        "U12",
        "C21",
        "R37",
        "R38",
    }
    assert replaced <= index(inv).keys()
    original = [x for x in inv if x["id"] in replaced]
    rest = [x for x in inv if x["id"] not in replaced]
    alt = []
    for i, c in enumerate(
        (
            "C3190182",
            "C19191670",
            "C3039698",
            "C3039698",
            "C1517827",
            "C1517827",
            "C66697",
        )
    ):
        obj = cat[c]
        (a,) = obj["rows"]
        b = obj["detail"]
        assert a["componentCode"] == b["componentCode"] == c and obj["page_model"]
        assert all(
            a[k] == b[k]
            for k in (
                "componentModelEn",
                "componentProductType",
                "componentLibraryType",
                "tiers",
            )
        )
        assert b["assemblyProcess"] == "SMT" and "SMT Assembly" in obj["service"]
        alt.append(
            {
                "id": f"alternative_{i}",
                "quantity": "1",
                "family": "P" if i else "S",
                "code": c,
            }
        )
    return [
        tally("priced original converter", original, cat),
        tally("priced serial converter only", alt, cat),
        tally("serial swap: no remaining safety or pin credit", rest + alt, cat),
    ]


def changes(inv):
    new = index(inv)
    for v in ["r03", "r04"]:
        old = index(read(R / v / "inventory.csv"))
        for key in sorted(new.keys() | old.keys()):
            a, b = old.get(key, {}), new.get(key, {})
            yield {
                "base": v,
                "id": key,
                "change": "added"
                if not a
                else "removed"
                if not b
                else "replaced"
                if a["code"] != b["code"]
                else "changed role"
                if a["purpose"] != b["purpose"]
                else "same",
                "old": a.get("code", ""),
                "trial": b.get("code", ""),
                "before": a.get("purpose", ""),
                "after": b.get("purpose", ""),
            }


def run():
    inv, cat = inputs()
    deltas = list(changes(inv))
    prices = [
        p
        for model in ("consumed", "pooled", "after_min", "purchase")
        for p in quote(inv, cat, model)
    ]
    totals = counts(inv, cat)
    ops = [
        desk.history(m, x)
        for m in desk.MODES
        for x in (
            ("done", "loss", "hot", "brownout")
            if m == "charge"
            else (
                "done",
                "lost_contact",
                "wrong",
                "short",
                "timeout",
                "occupied",
                "hot",
                "cancel",
                "transfer",
                "clock",
                "brownout",
            )
        )
    ]
    assert all(
        not x["joint_after_stop"]
        and not x["replayed"]
        and x["fresh_after_clear"] == "11"
        for x in ops
    )
    vetos = desk.veto_cases()
    assert all(
        r["start"] == "11"
        and r["loss"] != "11"
        and not r["restart"]
        and r["fresh"] == "11"
        for r in vetos
    )
    restarts = desk.timing_grid(power.elapsed())
    bank = [
        desk.discharge(*t)
        for t in product(
            (2.7, 3.42, 4.2),
            (10, 24),
            (3.008, 5.64),
            (0.0294, 0.0544, 0.0794),
            (0, 2.5),
            (0, 6.4, 10),
        )
    ]
    levels = desk.screen()
    cold = [
        desk.start(p, v)
        for p, v in product((0, 2.95, 3.30, 3.60, 4.10), (0, 4.75, 5.05))
    ]
    refs = {r["code"] for r in inv}
    dates = [cat[c][f] for c in refs for f in ["searchPT", "detailPT", "pagePT"]]
    failures = [
        desk.challenge(m, drop, pulse, spend=use)
        for use in (False, True)
        for m, drop, pulse in product(
            desk.MODES, ("A", "B", "AB"), ("", "A", "B", "AB")
        )
    ]
    for i, t in enumerate(failures):
        t["spent_token"] = i >= len(failures) // 2
    pkgs = [
        desk.package_cut(m, p, s, wired=w, cause=c)
        for m, p, c in product(
            ("draw", "preheat"),
            (
                "Ut",
                "Utp",
                "Uc",
                "Uqual",
                "Ublank",
                "Ubus",
                "Uor",
                "Ustay",
                "Uvalid",
                "Umatch",
                "Ulevel",
            ),
            ("expiry", "wrong class", "loss_of_current"),
        )
        for s, w in ((False, False), (True, True))
    ]
    assert all(x["start"] == "11" and x["new"] == "11" for x in pkgs)
    summary = {
        "package_pair_failures": {
            label: sum(x["stop"] == "11" for x in pkgs if x["split"] == split)
            for label, split in [("shared", False), ("split", True)]
        },
        "decision": "HOLD",
        "units": "desk only",
        "differences": {
            v: Counter(r["change"] for r in deltas if r["base"] == v)
            for v in ("r03", "r04")
        },
        "price_range_PT": [min(dates), max(dates)],
        "stock_checked": len(refs),
        "guards": desk.counterexamples(),
        "veto_cases": len(vetos),
        "operations": len(ops),
        "journal_byte_cases": study.journal_test()["cases"],
        "old_glitch": sum(x["old_edge"] == "11" for x in restarts),
        "new_glitch": sum(x["new_edge"] == "11" for x in restarts),
        "old_unique_release_inputs": len(
            {(r["lane"], r["width_us"]) for r in restarts}
        ),
        "levels_eligible": sum(r["ok"] for r in levels),
        "window": desk.crossings(),
        "positive_margin_mV": min(r["class_margin_mV"] for r in levels if r["ok"]),
        "measurement_margin_mV": min(
            r["measurement_margin_mV"] for r in levels if r["ok"]
        ),
        "max_steady_A": max(r["current_max_A"] for r in levels if r["ok"]),
        "analogue": desk.analogue(),
        "short": desk.short(),
        "timing": desk.blank(),
        "wrong_L": desk.blank(lx=6.8),
        "unregulated_reference": desk.short(ref=False),
        "bank_points": len(bank),
        "max_first_peak_A": max(r["peak_A"] for r in bank),
        "no_overdrive": sum(not x["detected"] for x in bank),
        "peak_before_cut": sum(not x["cut"] for x in bank),
        "fed_cut": sum(x["feed_limit_A"] > 0 and x["cut"] for x in bank),
        "original_bank_max_A": max(t["first_A"] for t in study.transients()),
    }
    return {
        "results.json": json.dumps(summary, sort_keys=True, indent=2) + "\n",
        **{
            nm + ".csv": table(rows)
            for nm, rows in [
                ("totals", totals),
                ("changes", deltas),
                ("prices", prices),
                ("operations", ops),
                ("failures", failures),
                ("vetoes", vetos),
                ("levels", levels),
                ("bank", bank),
                ("cold", cold),
                ("timing", restarts),
                ("packages", pkgs),
            ]
        },
    }


if __name__ == "__main__":
    for doc, txt in run().items():
        if sys.argv[1:] == ["--emit"]:
            with (P / doc).open("xb") as file:
                file.write(txt.encode())
        assert (P / doc).read_bytes() == txt.encode(), doc
    print("reproduced:", read(P / "totals.csv")[2])
    print("HOLD. Conditional controls and adverse examples, no electrical release.")
