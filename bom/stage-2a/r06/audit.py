"""Offline r06 evidence. Compare by default; --emit creates only missing files."""

import json
import sys
from collections import Counter
from decimal import Decimal as D
from itertools import pairwise, product
from pathlib import Path

import trial as t

P = Path(__file__).resolve().parent
R = P.parent
if not __debug__:
    raise SystemExit("assertions required")
sys.path.insert(0, str(R / "r03"))
from review import cost, quote, read, table

MODELS = ("consumed", "pooled", "after_min", "purchase")


def index(rows):
    by = {x["id"]: x for x in rows}
    assert len(by) == len(rows) and all(by), "empty/duplicate id"
    return by


def pins(rows):
    # Independent PT ordering per SLASEX6C Fig 6-3 and tables in §6.
    pads = [
        "PA0",
        "PA1",
        "PA28",
        "NRST",
        "PA31",
        "VDD",
        "VSS",
        "PA2",
        "PA3",
        "PA4",
        "PA5",
        "PA6",
        "PA7",
        "PB2",
        "PB3",
        "PA8",
        "PA9",
        "PA10",
        "PA11",
        "PB6",
        "PB7",
        "PB8",
        "PB9",
        "PB14",
        "PB15",
        "PB16",
        "PA12",
        "PA13",
        "PA14",
        "PA15",
        "PA16",
        "PA17",
        "PA18",
        "PA19",
        "PA20",
        "PB17",
        "PB18",
        "PB19",
        "PA21",
        "PA22",
        "PB20",
        "PB24",
        "PA23",
        "PA24",
        "PA25",
        "PA26",
        "PA27",
        "VCORE",
    ]
    functions = [
        "IN:OD",
        "IN:OD",
        "TIMA_FAL0",
        "NRST",
        "GPIO",
        "VDD",
        "VSS",
        "GPIO",
        "COMP1_OUT",
        "GPIO",
        "TIMA_FAL1",
        "GPIO",
        "TIMA0_C2",
        "TIMA1_C0",
        "GPIO",
        "TIMA0_C0",
        "GPIO",
        "GPIO",
        "GPIO",
        "UART1_TX",
        "UART1_RX",
        "GPIO",
        "GPIO",
        "GPIO",
        "UART2_TX",
        "UART2_RX",
        "GPIO",
        "GPIO",
        "A0_12",
        "A1_0/COMP0_IN3+/COMP1_IN3+/OPA1_IN2+",
        "A1_1",
        "A1_2",
        "BSL_invoke",
        "SWDIO",
        "SWCLK",
        "A1_4",
        "A1_5",
        "A1_6",
        "VREF-",
        "A0_7",
        "A0_6",
        "A0_5",
        "VREF+",
        "A0_3",
        "A0_2",
        "A0_1",
        "TIMA_FAL2",
        "VCORE",
    ]
    signals = [
        "BUTTON_N",
        "FEED_TAP",
        "READY",
        "NRST",
        "PUFF",
        "VDD",
        "VSS",
        "PREP_N",
        "VLOW",
        "LOCAL_KEY",
        "OC_OK",
        "ARM",
        "EVAL",
        "TEST",
        "AUTH",
        "DRIVE",
        "RED",
        "GREEN",
        "BLUE",
        "VETO_TX",
        "VETO_RX",
        "SEL0",
        "SEL1",
        "REG_EN",
        "GAME_TX",
        "GAME_RX",
        "CLK",
        "GATE_TAP",
        "BANK",
        "VS",
        "VBUS",
        "CELL",
        "BOOT0",
        "SWDIO",
        "SWCLK",
        "IBAT",
        "MID",
        "CC1",
        "VREF-",
        "CC2",
        "TPACK",
        "TPORT",
        "VREF+",
        "TCHG",
        "TOUT",
        "IS",
        "WINDOW",
        "VCORE",
    ]
    assert len(rows) == 96 and len(set(pads)) == len(functions) == len(signals) == 48
    for owner in ("U1", "Uv"):
        want = list(zip(functions, signals, strict=True))
        if owner == "Uv":
            want[16:19] = [
                ("GPIO input", "BUCK_PG"),
                ("input NC", "BSL_TX_NC"),
                ("input NC", "BSL_RX_NC"),
            ]
            want[21:26] = [
                ("GPIO input", "FEED_A_TAP"),
                ("GPIO input", "GATE_A_TAP"),
                ("input NC", "NC"),
                ("GPIO input", "SEL0_READ"),
                ("GPIO input", "SEL1_READ"),
            ]
        actual = [x for x in rows if x["owner"] == owner]
        assert len(actual) == len(want)
        for n, x in enumerate(actual, 1):
            assert x["pin"] == str(n) and x["pad"] == pads[n - 1] and x["condition"], x
            assert (x["function"], x["use"]) == want[n - 1], x


def validate(inv, cat):
    by = index(inv)
    old = index(read(R / "r05/inventory.csv"))
    retired = index(read(P / "retired.csv"))
    assert old.keys() - by.keys() == retired.keys()
    assert all(
        row["r05_code"] == old[k]["code"] and row["disposition"]
        for k, row in retired.items()
    )
    assert all(
        x["quantity"] == "1"
        and x["decision"] == "conditional"
        and x["purpose"]
        and x["gap"]
        for x in inv
    )
    assert len(by) == 161 and len({r["code"] for r in inv}) == 72
    assert by == index(read(P / "inventory.csv"))
    for key, x in by.items():
        family = (
            "P"
            if key.startswith(("C", "L", "R", "TH"))
            else ("N" if key == "D1" or key.startswith(("F", "J", "SW")) else "S")
        )
        assert family == x["family"], key
        obj = cat[x["code"]]
        (a,) = obj["rows"]
        b = obj["detail"]
        assert obj["query"] == x["code"] and obj["page_model"]
        assert all(obj[field] for field in ("searchPT", "detailPT", "pagePT"))
        assert all(
            a[k] == b[k]
            for k in (
                "componentCode",
                "componentModelEn",
                "componentBrandEn",
                "componentSpecificationEn",
                "componentLibraryType",
                "componentProductType",
                "tiers",
                "leastPatchNumber",
                "minPurchaseNum",
                "lossNumber",
            )
        ), key
        assert tuple(x[k] for k in ("code", "mpn", "manufacturer", "package")) == tuple(
            b[k]
            for k in (
                "componentCode",
                "componentModelEn",
                "componentBrandEn",
                "componentSpecificationEn",
            )
        ), key
        assert all(hi + 1 == lo for (_, hi, _), (lo, _, _) in pairwise(b["tiers"]))
        assert all(
            b[k] is not None and b[k] >= 0
            for k in (
                "leastNumber",
                "leastPatchNumber",
                "minPurchaseNum",
                "lossNumber",
                "stockCount",
            )
        )
        assert {"Standard Only", "Economic and Standard"}.intersection(obj["service"])
        if key == "U3":
            assert (
                x["code"] == "C49230424"
                and b["assemblyProcess"] == "THT"
                and "Wave Soldering" in obj["service"]
            )
        else:
            assert b["assemblyProcess"] == "SMT" and "SMT Assembly" in obj["service"], (
                key
            )
    # Keep exact values for parameters consumed by trial.py. Check lane symmetry.
    fixed = {
        "U4": "C5208201",
        "R12": "C23147",
        "R13": "C22843",
        "U6": "C2877858",
        "U2": "C189211",
        "R35": "C705770",
        "R36": "C95204",
        "R37": "C861457",
        "R38": "C861420",
        "R50": "C304388",
        "Lguard": "C2041319",
        "Rhot": "C861565",
        "Rspan": "C861538",
        "Rcold": "C667093",
        "RNt": "C872198",
        "RpC": "C21190",
    }
    for side in "AB":
        fixed.update(
            {
                k + side: c
                for k, c in {
                    "Ufast": "C129325",
                    "Uw": "C2864980",
                    "Ux": "C2866212",
                    "Uf": "C350561",
                    "Rtop": "C705766",
                    "Rbase": "C110776",
                    "RminT": "C25803",
                    "RminB": "C21190",
                    "RvsT": "C705789",
                    "RvsB": "C95204",
                    "RNth": "C474257",
                    "Rp": "C17957",
                    "Cv": "C92361",
                    "Cr": "C52923",
                }.items()
            }
        )
        fixed[t.CPU[side]] = "C22362630"
        fixed["Rg" + side.lower()] = "C620893"
    assert all(by[k]["code"] == v for k, v in fixed.items())
    direct = {
        "U1",
        "U2",
        "U3",
        "U4",
        "U5",
        "U5A",
        "U6",
        "U11",
        "U12",
        "U17",
        "U17B",
        "Uin",
        "Umux",
        "Ubat",
        "Uv",
    }
    assert {k[2:] for k in by if k.startswith("C_")} == {
        k for k in by if k.startswith("U")
    } - direct
    coverage = read(P / "coverage.csv")
    assert [int(x["gap"]) for x in coverage] == list(range(1, 13))
    assert {x["outcome"] for x in coverage} == set(
        index(read(R / "requirements-01/matrix.csv"))
    )
    assert all(
        x["test"] and x["decision"] and set(x["actors"].split()) <= by.keys()
        for x in coverage
    )
    assert {k for k in by if k.startswith("U")} <= {
        k for x in coverage for k in x["actors"].split()
    }
    pins(read(P / "pins.csv"))


def inputs():
    cat = {}
    for rev in range(2, 7):
        src = (
            R
            / f"r{rev:02}"
            / "evidence"
            / ("catalog.jsonl" if rev == 2 else "added.jsonl")
        )
        for line in src.read_text().splitlines():
            x = json.loads(line, parse_float=D)
            assert x["query"] not in cat
            cat[x["query"]] = x
    inv = read(P / "inventory.csv")
    validate(inv, cat)
    return inv, cat


def total(scope, inv, cat, model="consumed"):
    index(inv)
    q = quote(inv, cat, model)
    return {
        "scope": scope,
        "model": model,
        "placements": len(inv),
        "semis": sum(r["family"] == "S" for r in inv),
        "nonpassive": sum(r["family"] != "P" for r in inv),
        "codes": len(q),
        "non_USD": cost([x for x in q if x["family"] != "P"]),
        "parts_USD": cost(q),
        "five_USD": 5 * cost(q),
        "short": " ".join(x["code"] for x in q if not x["enough"]),
    }


def changes(before, after):
    a = index(before)
    b = index(after)
    for key in sorted(a.keys() | b.keys()):
        old, new = a.get(key, {}), b.get(key, {})
        how = (
            "add"
            if not old
            else "retire"
            if not new
            else "swap"
            if old["code"] != new["code"]
            else "role edit"
            if old["purpose"] != new["purpose"]
            else "keep"
        )
        yield {
            "id": key,
            "change": how,
            "r05": old.get("code", ""),
            "r06": new.get("code", ""),
            "was": old.get("purpose", ""),
            "now": new.get("purpose", ""),
        }


def alternatives(inv, cat):
    # Favorable screens; pay only named parts. Do not combine removal lists.
    buck = "U11 L2 C18 C19 C20 C22 R35 R36 R37 R38 U12 C21"
    serial = "C3190182 C19191670 C3039698 C3039698 C1517827 C1517827 C66697"
    pmic = "Umux U6 C10 C11 U4 C6 C7 R12 R13 U5A U5 Cmid UfA UfB C_UfA C_UfB Ubus Q1 C_Ubus Rccl Rcch Rccm Rccn"
    for name, remove, add, semis, why in [
        (
            "serial buck",
            buck,
            serial,
            1,
            "r05 seven-piece converter allowance. Requires serial pins, reset and cap checks; no guard credit.",
        ),
        (
            "small processor pair",
            "U1 Uv",
            "C3018720 C3018720",
            2,
            "Two K2 processors cannot host the PT pin map. No extra ADC or guard support priced.",
        ),
        (
            "cheaper buck",
            "U11",
            "C78988",
            1,
            "Price only. No current, package, compensation or fault-performance equivalence.",
        ),
        (
            "3.0V LDO",
            "U6",
            "C963429",
            1,
            "Supplies below 3.0 V cannot use the selected 3.3 V timing column.",
        ),
        (
            "programmable charger",
            "U4 R12 R13",
            "C3682423",
            1,
            "No bus or support charged. 4.2 V default not accepted.",
        ),
        (
            "PMIC floor",
            pmic,
            "C7501206",
            1,
            "Grants free support and replacement stops. Shared enable and startup rails do not qualify.",
        ),
        (
            "combined integration floor",
            pmic + " " + buck + " U1 Uv",
            "C7501206 C3018720 C3018720 " + serial,
            4,
            "Union of three non-equivalent trades. Not a circuit or a general lower bound.",
        ),
    ]:
        ids = remove.split()
        codes = add.split()
        assert len(set(ids)) == len(ids) and set(ids) <= index(inv).keys()
        alt = [x for x in inv if x["id"] not in ids]
        for j, code in enumerate(codes):
            record = cat[code]
            (a,) = record["rows"]
            b = record["detail"]
            assert (
                record["page_model"]
                and "SMT Assembly" in record["service"]
                and b["assemblyProcess"] == "SMT"
            )
            assert a["componentCode"] == b["componentCode"] == code
            assert all(
                a[k] == b[k]
                for k in (
                    "tiers",
                    "componentProductType",
                    "componentModelEn",
                    "componentLibraryType",
                )
            )
            alt.append(
                {
                    "id": f"comparison_{j}",
                    "code": code,
                    "family": "S" if j < semis else "P",
                }
            )
        result = total(name, alt, cat)
        yield {
            "case": name,
            "removed": remove,
            "added": add,
            "parts": "; ".join(cat[c]["detail"]["componentModelEn"] for c in codes),
            "positions": result["placements"],
            "semis": result["semis"],
            "nonpassive": result["nonpassive"],
            "consumed_USD": result["parts_USD"],
            "short": result["short"],
            "status": "not equivalent",
            "reason": why,
        }


def outputs():
    inv, cat = inputs()
    old = read(R / "r05/inventory.csv")
    deltas = list(changes(old, inv))
    totals = [
        total(label, part, cat, m)
        for label, part in [("r05", old), ("r06", inv)]
        for m in MODELS
    ]
    for group in sorted({x["group"] for x in inv}):
        totals.append(
            total("through " + group, [x for x in inv if x["group"] <= group], cat)
        )
    core = {x["id"] for x in old[:9]}
    assert core == {"U1", "U3", "U4", "U6", "U11", "SW1", "D1", "J1", "J2"}
    for label, subset in [
        ("nine trial equivalents, unsupported", [x for x in inv if x["id"] in core]),
        (
            "nine plus input, unsupported",
            [x for x in inv if x["id"] in core | {"Uin", "Umux", "Ubus", "Q1"}],
        ),
        ("excluding held sensor only", [x for x in inv if x["id"] != "U3"]),
        (
            "ideal free controllers and sensing; not operational",
            [x for x in inv if x["group"][:2] < "07"],
        ),
        ("all passives free; not operational", [x for x in inv if x["family"] != "P"]),
    ]:
        totals.append(total(label, subset, cat))
    prices = []
    for model in MODELS:
        for x in quote(inv, cat, model):
            rec = cat[x["code"]]
            (a,) = rec["rows"]
            d = rec["detail"]
            prices.append(
                dict(
                    **x,
                    library=d["componentLibraryType"],
                    preferred=a["preferredComponentFlag"],
                    searchPT=rec["searchPT"],
                    detailPT=rec["detailPT"],
                    least=d["leastNumber"],
                    patch=d["leastPatchNumber"],
                    package=d["componentSpecificationEn"],
                    maker=d["componentBrandEn"],
                    mode=d["assemblyMode"],
                    status="process conflict"
                    if x["refs"] == "U3"
                    else "catalog only"
                    if x["enough"]
                    else "stock short",
                )
            )
    dates = [x[k] for x in prices for k in ("searchPT", "detailPT", "PT")]
    cases = t.injections()
    extra = t.extra_demands()
    charge = t.charge_cases()
    credit = [
        t.interrupted(*c)
        for c in product(
            t.CAUSES, (False, True), ("", "A", "B", "AB"), ("", "A", "B", "AB")
        )
    ]
    valid = [x for x in credit if x["miss"] != "AB"]
    assert all(x["fresh"] == "11" and x["late"] != "11" for x in valid)
    assert all(q["start"] == "11" and q["stop"] != "11" for q in cases + extra + charge)
    oldpkg = [
        x
        for x in read(R / "r05/packages.csv")
        if x["split"] == "True" and x["stop"] == "11"
    ]
    assert not {x["fault"] for x in oldpkg} & index(inv).keys()
    ops = [
        t.sequence(*q)
        for q in product(
            ("draw", "preheat"),
            (
                "cancel",
                "expiry",
                "pressure",
                "lock",
                "reset",
                "cable",
                "thermal",
                "link",
                "service",
            ),
        )
    ]
    cable = [
        t.occupancy(m, s, w)
        for m in ("draw", "preheat")
        for s, w in [
            ("", ""),
            ("A", ""),
            ("B", ""),
            ("AB", ""),
            ("", "U17"),
            ("", "U17B"),
        ]
    ]
    levels = t.levels()
    allowed = [q for q in levels if q["admit"]]
    bank = t.bank()
    cold = [t.boot(*q) for q in product((0, 2.95, 3.30, 3.60, 4.10), (0, 4.75, 5.05))]
    rows = {
        "totals": totals,
        "alternatives": list(alternatives(inv, cat)),
        "prices": prices,
        "changes": deltas,
        "cold": cold,
        "levels": levels,
        "bank": bank,
        "swaps": t.substitutions(),
        "packages": cases,
        "demands": extra,
        "charge": charge,
        "credit": credit,
        "feed_weld": t.dual_charge(),
        "feed_timing": t.feed_losses(),
        "arm_timing": t.withdrawals(),
        "occupancy": cable,
        "operations": ops,
    }
    summary = {
        "decision": "HOLD",
        "units": "conditional desk model, not measured",
        "counts": {k: len(v) for k, v in rows.items()},
        "catalog_PT": [min(dates), max(dates)],
        "library": Counter(x["library"] for x in prices if x["case"] == "consumed"),
        "delta": Counter(x["change"] for x in deltas),
        "previous_escapes": Counter(x["fault"] for x in oldpkg),
        "load_stop": Counter(x["stop"] for x in cases),
        "charge_stop": Counter(x["stop"] for x in charge),
        "credit_single_or_healthy": len(valid),
        "credit_replays": sum(x["late"] == "11" for x in valid),
        "legacy_monitor": t.contact_challenges(),
        "contact_codes": t.probe_codes(),
        "power": t.power(),
        "temperature": t.temperature(),
        "injection": t.temperature(True),
        "probe": t.probe(),
        "cut": t.limits(),
        "late_cut": t.limits(delay=3),
        "journal": t.journal(),
        "eligible": len(allowed),
        "allowed_by_code": Counter(x["code"] for x in allowed),
        "previous_min_class_mV": min(
            x["class_mV"] for x in t.levels(old=True) if x["code"] in t.CODES
        ),
        "class_mV": min(x["class_mV"] for x in allowed),
        "adc_mV": min(x["adc_mV"] for x in allowed),
        "peak_A": max(x["peak_A"] for x in bank),
        "no_detection": sum(not x["detected"] for x in bank),
        "not_cut": sum(not x["cut"] for x in bank),
        "fed_cut": sum(x["cut"] and x["feed_limit_A"] > 0 for x in bank),
    }
    return {
        **{k + ".csv": table(v) for k, v in rows.items()},
        "results.json": json.dumps(summary, sort_keys=True, indent=2) + "\n",
    }


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--emit"])
    reports = outputs()
    for filename, text in reports.items():
        target = P / filename
        if sys.argv[1:] == ["--emit"] and not target.exists():
            with target.open("xb") as f:
                f.write(text.encode())
        assert target.read_bytes() == text.encode(), filename
    print(len(reports), "reports matched; HOLD; no circuit, assembly or safety credit")
