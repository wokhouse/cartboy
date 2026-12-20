"""Electrical review: check exports against the checked-in revision maps, not a PCB."""

import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from scope import HERE, P, V, design, rows, tables


def keymap(items, key):
    result = {}
    for item in items:
        k = key(item)
        assert k not in result, ("duplicate part or pin", k)
        result[k] = item
    return result


def numbered(xml, exact=False):
    seen = set()
    out = {}
    for net in xml.findall("nets/net"):
        full = net.get("name")
        ns = net.findall("node")
        if full.startswith("unconnected-"):
            assert len(ns) == 1, ("connected NC pin", full)
            name = "NC"
        else:
            name = full.split("/")[-1]
            assert name and name != "NC" and name not in seen, (
                "net alias or split",
                full,
            )
            assert len(ns) > 1, ("single-ended net", full)
            seen.add(name)
        for node in ns:
            k = (node.get("ref"), node.get("pin"))
            assert k not in out, ("duplicate pin", k)
            assert ("no_connect" in node.get("pintype", "")) == (name == "NC"), (
                "unexpected NC pin",
                k,
            )
            out[k] = full if exact else name
    return out


def compare(xml, parts, nets):
    actual = numbered(xml)
    assert actual.keys() == nets.keys(), ("pin set", actual.keys() ^ nets.keys())
    for pin, net in nets.items():
        assert net == actual[pin], ("pin mismatch", pin, net, actual[pin])
    comps = keymap(xml.findall("components/comp"), lambda k: k.get("ref"))
    assert comps.keys() == parts.keys(), ("part set", comps.keys() ^ parts.keys())
    pages = {x.get("name"): int(x.get("number")) for x in xml.findall("design/sheet")}
    assert len(pages) == 8
    for ref, p in parts.items():
        c = comps[ref]
        fields = {e.get("name"): e.text or "" for e in c.findall("fields/field")}
        assert pages[c.find("sheetpath").get("names")] == p["sheet"], (
            "part sheet",
            ref,
        )
        assert (
            c.findtext("value") == p["value"]
            and c.findtext("footprint") == p["footprint"]
        ), ("part mismatch", ref)
        for k, name in [
            ("MPN", "mpn"),
            ("CandidateCode", "code"),
            ("Purpose", "purpose"),
        ]:
            assert fields.get(k, "") == p[name], (
                "part field",
                ref,
                k,
                fields.get(k),
                p[name],
            )
        excluded = c.find("property[@name='exclude_from_bom']") is not None
        assert excluded == (p["fit"] == "bare"), ("part population", ref)
    return (
        len(actual),
        len(set(actual.values()) - {"NC"}),
        Counter(actual.values())["NC"],
    )


def check_sources(temp, delta):
    game = numbered(ET.parse(temp / "po.xml"))
    vape = numbered(ET.parse(temp / "va.xml"), exact=True)
    for export, path, group, column in [
        (game, P / "pins.csv", "game", "signal"),
        (vape, V / "terminals.csv", "control", "net"),
    ]:
        pins = keymap(rows(path), lambda row: (row["ref"], row["pin"]))
        assert {k: row[column] for k, row in pins.items()} == export, (
            "standalone pins",
            path,
        )
        inputs = [r[1] for r in delta if r[0] == group]
        assert Counter(inputs) == Counter({r for r, _ in export}), (
            "part history",
            group,
        )
    return len(game), len(vape)


def audit_bom(path, parts):
    bom = keymap(rows(path), lambda x: x["Reference"])
    assert set(bom) == {k for k, v in parts.items() if v["fit"] == "fit"}
    for k, item in bom.items():
        assert item["DNP"] == "" and item["QUANTITY"] == "1"
        for field, idx in [
            ("MPN", "mpn"),
            ("CandidateCode", "code"),
            ("Footprint", "footprint"),
            ("Value", "value"),
        ]:
            assert item[field] and item[field] == parts[k][idx], ("bill", k, field)
    return len(bom)


def check_catalog(parts):
    def index(records):
        return keymap(records, lambda x: x["detail"]["componentCode"])

    old = {
        k: index(map(json.loads, (path / "catalog.jsonl").read_text().splitlines()))
        for k, path in [("game", P), ("control", V)]
    }
    add = index(json.loads((HERE / "newparts.json").read_text()))
    count = Counter(p["code"] for p in parts.values() if p["qty"])
    assert set(add) == {"C5186957", "C506793", "C25077"}
    for r, item in parts.items():
        if not item["qty"]:
            continue
        code = item["code"]
        home = item["origin"].split(":")[0]
        catalog = (
            add if r in {"J2", "U7", "R22"} else old["game" if home == "link" else home]
        )
        x = catalog[code]
        a, d, p = (x[k] for k in ("search", "detail", "page"))
        for k in (
            "componentCode",
            "componentModelEn",
            "componentBrandEn",
            "componentSpecificationEn",
            "componentProductType",
            "componentLibraryType",
            "tiers",
        ):
            assert a[k] == d[k], ("catalog mismatch", r, k)
        assert (d["componentModelEn"], d["componentBrandEn"]) == (
            item["mpn"],
            item["maker"],
        ), ("catalog identity", r)
        assert p["model"] and {"Standard Only", "Economic and Standard"}.intersection(
            p["services"]
        ), ("catalog page", r)
        if r == "U104":
            assert d["assemblyProcess"] == "THT" and "Wave Soldering" in p["services"]
        else:
            assert d["assemblyProcess"] == "SMT" and "SMT Assembly" in p["services"], (
                "catalog service",
                r,
            )
        if code in add:
            qty = max(
                5 * count[code] + (d["lossNumber"] or 0),
                d["leastNumber"] or 0,
                a["minPurchaseNum"] or 0,
                a["leastPatchNumber"] or 0,
            )
            assert (
                min(a["stockCount"], d["stockCount"]) >= qty
                and sum(l <= qty and (qty <= u or u == -1) for l, u, _ in d["tiers"])
                == 1
            )
    return len(count)


def main(temp):
    parts, nets, delta = design()
    for name, text in tables().items():
        assert (HERE / name).read_text() == text, name
    print("standalone pin maps:", check_sources(temp, delta))
    print(
        "integrated pins, connected nets, intentional NC:",
        compare(ET.parse(temp / "combo.xml"), parts, nets),
    )
    print(
        "fitted:",
        audit_bom(temp / "native.csv", parts),
        "bare:",
        sum(not p["qty"] for p in parts.values()),
        "distinct codes:",
        check_catalog(parts),
    )
    erc = json.loads((temp / "erc.json").read_text())
    assert not erc["ignored_checks"] and len(erc["sheets"]) == 8
    assert set(erc["included_severities"]) == {
        "error",
        "warning",
        "exclusion",
    } and not any(s["violations"] for s in erc["sheets"])
    print("review only. U104 process conflict remains open.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
