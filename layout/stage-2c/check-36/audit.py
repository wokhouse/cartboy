"""Unpowered pilot requirements: exact electrical delta, only BT1 and RT1 external to the battery circuit."""

import sys, csv, json, math
from pathlib import Path as P

s = P(sys.argv[1]).resolve()
r = P(__file__).resolve().parent
old = s / "pocket-35"


def table(file):
    return list(csv.DictReader(file.open()))


def unique(file):
    d = table(file)
    out = {v["ref"]: v for v in d}
    assert len(out) == len(d)
    return out


ext = unique(r / "external.csv")
assert {k: x["order_code"] for k, x in ext.items()} == {
    "BT1": "1578",
    "RT1": "103JT-025",
}
p = unique(P("parts.csv"))
before = unique(old / "parts.csv")
assert set(p) - set(before) == {"J103"} and set(before) <= set(p)
assert {n for n in before if p[n] != before[n]} == {"J102"}
assert (p["J102"]["code"], p["J102"]["mpn"]) == ("C160352", "B2B-PH-SM4-TB(LF)(SN)")
assert p["J103"]["qty"] == "0" and p["J103"]["fit"] == "bare" and not p["J103"]["code"]
for name in ["Pocket.kicad_pro", "Pocket.kicad_dru"]:
    assert P(name).read_bytes() == (old / name).read_bytes()


def pinset(f):
    return {(v["ref"], v["pin"], v["net"]) for v in table(f)}


prev = pinset(old / "pins.csv")
pins = pinset(P("pins.csv"))
assert prev - pins == {("J102", "2", "TS"), ("J102", "3", "GND")}
assert pins - prev == {("J102", "2", "GND"), ("J103", "1", "TS"), ("J103", "2", "GND")}
assert {v[0] for v in pins if v[2] == "TS"} == {"J103", "R120", "R124", "U105"}
# Manufacturer's p.2 (mounting face): x increases right on the physical rear, tails up.
fp = json.loads(P("saved-pads.json").read_text())["pads"]


def rear(prefix):
    return sorted(
        (
            p,
            n,
            l,
            round(34.5 - x, 4),
            y,
            round(box[2] - box[0], 5),
            round(box[3] - box[1], 5),
        )
        for p, n, l, box, rad, exp, dr, (x, y) in fp
        if p.startswith(prefix)
    )


assert rear("J102.") == [
    ("J102.", "", "B", 7.50, 53.96, 1.6, 3.0),
    ("J102.", "", "B", 14.30, 53.96, 1.6, 3.0),
    ("J102.1", "PACK", "B", 11.9, 51.71, 1, 5.5),
    ("J102.2", "GND", "B", 9.9, 51.71, 1, 5.5),
], rear("J102.")
assert rear("J103.") == [
    ("J103.1", "TS", "B", 5.94, 49.16, 0.86, 1.92),
    ("J103.2", "GND", "B", 4.14, 49.16, 0.86, 1.92),
]
for key in [
    "cart_input",
    "cart_returns",
    "clamp_ground_0.05",
    "guard_pack_0.05",
    "G25_0.05",
]:
    assert json.loads(P("paths36.json").read_text())[key]["connected"], key
rows = table(P("legend.csv"))
words = [row for row in rows if any(c.isalnum() for c in row["text"])]
assert "CARTBOY  36R" in {a["text"] for a in rows}
assert not any(
    "AUH" in (P(filename).read_text())
    for filename in ["Charge.kicad_sch", "Pocket.kicad_pcb", "Pocket.kicad_sym"]
)
edge = [v for v in table(P("outside.csv")) if v["check"] == "review"]
assert next(float(v["outer_gap_mm"]) for v in edge if v["ref"] == "J102") == 0.04
# Rejoin exact supplier offers; never count J103 in the placement list.
book = table(s / "stock-35/stock.csv")
head = next(k for k in table(s / "battery-35/headers.csv") if k["code"] == "C160352")
ph = next(
    json.loads(l)
    for l in (s / "battery-35/catalog.jsonl").read_text().splitlines()
    if json.loads(l)["code"] == "C160352"
)
assert (
    ph["detail"]["assemblyProcess"] == "SMT"
    and ph["detail_prices"] == ph["search_prices"]
)
oldrow = next(q for q in book if q["code"] == "C594377")
assert oldrow["refs"] == "J102"
new = dict(
    oldrow,
    code=head["code"],
    mpn=head["mpn"],
    maker=head["maker"],
    search=head["stock_search"],
    detail=head["stock_detail"],
    need=head["five_consumed"],
    allowance_included=head["six_screened"],
    assembly=head["process"],
    package=ph["detail"]["componentSpecificationEn"],
    observed_pt=head["observed_PT"],
    url=head["url"],
)
new["under100"] = str(min(int(new[k]) for k in ["search", "detail"]) < 100)
book[book.index(oldrow)] = new
fitted = {k for k, v in p.items() if v["fit"] == "fit"}
seen = set()
assert len(book) == len(set(a["code"] for a in book)) == 62
for a in book:
    refs = a["refs"].split()
    assert len(refs) == len(set(refs)) and not seen.intersection(refs)
    seen.update(refs)
    assert all(p[x]["code"] == a["code"] and p[x]["mpn"] == a["mpn"] for x in refs), a
    assert (
        5 * len(refs)
        == int(a["need"])
        <= int(a["allowance_included"])
        <= min(int(a["search"]), int(a["detail"]))
    ), a
assert fitted == seen and len(seen) == 142
assert [q["refs"] for q in book if q["assembly"] != "SMT Assembly"] == ["U104"]
with open("catalog36.csv", "w") as ff:
    c = csv.DictWriter(ff, book[0].keys(), lineterminator="\n")
    c.writeheader()
    c.writerows(book)
result = {
    "order_authorized": False,
    "external": list(ext),
    "coverage": len(book),
    "placements": len(seen),
    "edge_reviews": len(edge),
    "under_1mm": sum(float(a["height_mm"]) < 1 for a in words),
    "legend_text": len(words),
    "printed_under_1mm": sum(float(a["ink_span_mm"]) < 1 for a in words),
    "setting_mA": round(300000 / 820, 2),
    "screen_mA": round(300000 * 1.10 / (820 * 0.99), 2),
    "pins": len(pins),
    "j102_rear": rear("J102."),
    "j103_rear": rear("J103."),
}
P("audit.json").write_text(json.dumps(result, indent=2) + "\n")
print(result)
