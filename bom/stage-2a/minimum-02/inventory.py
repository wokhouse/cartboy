"""One functional placement register. Independent interface checks before simulation."""

import csv
import json
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "minimum-01"


def rows(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def catalog():
    data = [
        json.loads(line, parse_float=D)
        for line in (HERE / "evidence/catalog.jsonl").read_text().splitlines()
    ]
    if len(data) != len({x["query"] for x in data}):
        raise ValueError("repeated code")
    return {x["query"]: x for x in data}


def read_parts():
    parts = rows(HERE / "parts.csv")
    validate(parts)
    return parts


# Intent for added parts, checked separately from the generated netlist.
EXPECTED = {
    "U3": (
        "C49118551",
        "clk nc2 boot free nc5 v33 0 reset bat_s cc1 cc2 red usb_s button a b en green blue gate chg force scan nc24 tx rx nc27 dio",
    ),
    "U4": ("C49230424", "nc_tm gate v33 0"),
    "U5": ("C19725033", "sys pack nc_stat2 ce_n 0 ts ilim iset nc_stat1 usb 0"),
    "U6": ("C15516", "v33 lx2 0 lx1 sys sys force sys 0 v33 0"),
    "SW1": ("C318884", "button button 0 0"),
    "SW2": ("C2828253", "scan free"),
    "RN2": ("C874126", "boot reset button gate 0 v33 v33 0"),
    "RN3": ("C425239", "red green blue 0 0 blue_a green_a red_a"),
    "RN4": ("C874126", "ce_n chg force free 0 0 0 sys"),
    "J1": (
        "C165948",
        "0 usb nc_s2 cc1 nc_dm1 nc_dp1 nc_dm2 nc_dp2 nc_s1 cc2 usb 0 0 0 0 0",
    ),
    "J2": ("C587667", "pack ts 0"),
    "Q1": ("C20917", "chg 0 ce_n"),
    "L2": ("C167217", "lx1 lx2"),
    "D1": ("C264519", "0 0 0 blue_a red_a green_a"),
    "R5": ("C95204", "pack bat_s"),
    "R6": ("C95204", "bat_s 0"),
    "R7": ("C95204", "usb usb_s"),
    "R8": ("C95204", "usb_s 0"),
    "R9": ("C23186", "cc1 0"),
    "R10": ("C23186", "cc2 0"),
    "R11": ("C25803", "ilim 0"),
    "R12": ("C23228", "iset 0"),
    "C6": ("C1525", "v33 0"),
    "C7": ("C1779", "v33 0"),
    "C8": ("C1525", "reset 0"),
    "C9": ("C1525", "v33 0"),
    "C10": ("C1779", "usb 0"),
    "C11": ("C15850", "sys 0"),
    "C12": ("C1779", "pack 0"),
    "C13": ("C15850", "sys 0"),
    "C14": ("C1525", "sys 0"),
    "C15": ("C15850", "v33 0"),
}


def validate(parts):
    data = catalog()
    original = rows(BASE / "parts.csv")
    expected = dict(EXPECTED)
    for row in original:
        ref = row["ref"]
        pins = row["pins_by_number"]
        if ref in ("U2", "C5"):
            pins = pins.replace("pack", "v33")
        expected[ref] = (row["code"], pins)
    if (
        len(parts) != len(expected)
        or {p["ref"] for p in parts} != expected.keys()
        or {p["code"] for p in parts} != data.keys()
    ):
        raise ValueError("identity or coverage")
    for x in parts:
        ref, k = x["ref"], x["code"]
        obj = data[k]
        (a,) = obj["rows"]
        b = obj["detail"]
        for name in (
            "componentCode",
            "componentModelEn",
            "componentBrandEn",
            "componentSpecificationEn",
            "componentLibraryType",
            "componentProductType",
            "tiers",
        ):
            if a[name] != b[name]:
                raise ValueError(k + " " + name)
        if (
            expected[ref] != (k, x["pins_by_number"])
            or x["qty"] != "1"
            or [x[key] for key in ("code", "mpn", "maker", "package")]
            != [
                b[key]
                for key in (
                    "componentCode",
                    "componentModelEn",
                    "componentBrandEn",
                    "componentSpecificationEn",
                )
            ]
            or not obj["page_model"]
        ):
            raise ValueError(ref)
        if ref != "U4" and (
            b["assemblyProcess"] != "SMT" or "SMT Assembly" not in obj["service"]
        ):
            raise ValueError("process " + ref)


def terminals(parts):
    result = []
    pads = rows(HERE.parent / "r02/pins.csv")
    for p in parts:
        ref = p["ref"]
        for n, net in enumerate(p["pins_by_number"].split(), 1):
            name = {"SW1": "A B C D", "J2": "POS NTC NEG"}.get(ref)
            ident = name.split()[n - 1] if name else str(n)
            role = pads[n - 1]["pad"] if ref == "U3" else ""
            if ref in ("U5", "U6") and n == 11:
                role = "EP"
            result.append(
                {"ref": ref, "pin": ident, "pad": role, "net": net, "kind": "board"}
            )
    for ref, net in zip(
        ("TP01", "TP02", "TP03", "TP04", "TP05", "TP06", "TP07", "P+", "P-"),
        ("0", "v33", "dio", "clk", "reset", "tx", "rx", "out", "0"),
        strict=True,
    ):
        result.append({"ref": ref, "pin": "1", "pad": "", "net": net, "kind": "bare"})
    return result


def price(tiers, n, stock):
    matches = [p for lo, hi, p in tiers if lo <= n and (hi == -1 or n <= hi)]
    if n <= 0 or n > stock or len(matches) != 1:
        raise ValueError("not covered by one available price tier")
    return n * matches[0]


def quotes(parts):
    out = []
    for k, obj in catalog().items():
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
            "conditional": k == "C49230424",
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


# Rounded placement-space allowances (mm), not drawn or released footprints.
ZONES = {
    "U1": (3, 3),
    "U2": (4.5, 4.5),
    "U3": (11, 8),
    "U4": (5, 5),
    "U5": (4, 4),
    "U6": (4, 4),
    "D1": (3, 3),
    "Q1": (4, 3),
    "J1": (11, 10),
    "J2": (16, 12),
    "L1": (3, 2.5),
    "L2": (8, 8),
    "SW1": (7, 7),
    "SW2": (6, 6),
    "0402": (1.6, 1),
    "0603": (2.4, 1.4),
    "0805": (3, 2),
    "0603x4": (4.5, 3.2),
}


def budget(parts):
    out = []
    for p in parts:
        w, h = ZONES[p["ref"] if p["ref"] in ZONES else p["package"]]
        out.append(
            {
                "ref": p["ref"],
                "block": p["block"],
                "width_mm": w,
                "height_mm": h,
                "mm2": round(w * h, 3),
            }
        )
    return out


def crosscheck(parts, deck):
    """Reconcile exported package nodes and values, not just simulator output."""
    validate(parts)
    data = catalog()
    evidence = rows(HERE / "evidence/catalog-origin.csv")
    if len(evidence) != len(data) or {o["code"] for o in evidence} != set(data):
        raise ValueError("evidence coverage")
    for item in evidence:
        line = (HERE / item["file"]).read_text().splitlines()[int(item["line"]) - 1]
        if json.loads(line, parse_float=D) != data[item["code"]]:
            raise ValueError("catalog drift")
    actual = {}
    for s in deck.split("\n.subckt", 1)[0].splitlines()[1:]:
        if (
            not s
            or s[0] in ".*BV"
            or s.startswith(("Rcell ", "Rdummy ", "Rloop ", "Rdcr "))
        ):
            continue
        ref, *nodes, kind = s.split()
        name = ref.removeprefix("X")
        if name in actual:
            raise ValueError("duplicate ref")
        actual[name] = (" ".join(nodes).replace("end_l", "out"), kind)
    if len(actual) != len(parts):
        raise ValueError("extra or missing parts")
    expected = {
        "U1": "buck",
        "U2": "shunts",
        "U3": "policy",
        "U4": "puff",
        "U5": "linear",
        "U6": "boost",
        "RN1": "pulls",
        "RN2": "pulls",
        "RN3": "leds",
        "RN4": "pulls",
        "J1": "port",
        "J2": "harness",
        "Q1": "sink",
        "SW1": "keydevice",
        "SW2": "witness",
        "D1": "rgb",
        "L1": "470n",
        "L2": "1.5u",
    }
    for designator, values in [
        ("C", "10u 10u 10u 4.7n 100n 100n 4.7u 100n 100n 4.7u 10u 4.7u 10u 100n 10u"),
        ("R", "6490 1780 1780 2550 10k 10k 10k 10k 5100 5100 100k 680"),
    ]:
        expected.update(
            {f"{designator}{i}": v for i, v in enumerate(values.split(), 1)}
        )
    for row in parts:
        ref = row["ref"]
        if actual.get(ref) != (row["pins_by_number"], expected[ref]):
            raise ValueError("circuit mismatch " + ref)
