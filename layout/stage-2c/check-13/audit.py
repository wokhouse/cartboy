"""Fail closed across the saved 2c.12 review, the 2c.13 sources, native board and plots.
Only run in a disposable export directory. No upload, no procurement file.
"""

import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
prior = Path(sys.argv[1])
assert __debug__


def rows(path):
    with Path(path).open() as handle:
        return list(csv.DictReader(handle))


def index(items, field):
    result = {t[field]: t for t in items}
    assert len(result) == len(items)
    return result


def write(path, items):
    with Path(path).open("w") as handle:
        out = csv.DictWriter(handle, fieldnames=list(items[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(items)


def load(p):
    return json.loads(Path(p).read_text())


def stream(p):
    return [json.loads(s) for s in p.read_text().splitlines()]


def norm(n):
    return "NC" if "unconnected-" in n else n.split("/")[-1]


def netmap(file):
    doc = ET.parse(file)
    nodes = {
        (n.get("ref"), n.get("pin")): t.get("name")
        for t in doc.findall(".//net")
        for n in t.findall("node")
    }
    assert len(nodes) == len(doc.findall(".//node")) == 544
    return nodes, {i.get("ref"): i for i in doc.findall(".//comp")}


def production_layers(path):
    # Keep every drawing command and net attribute; remove only four volatile headers.
    return [
        s.replace(",2c.12*%", ",2c.13*%") if s.startswith("%TF.ProjectId,") else s
        for s in path.read_text().splitlines()
        if not s.startswith(
            (
                "%TF.CreationDate,",
                "G04 Created by KiCad (PCBNEW ",
                "; DRILL file KiCad ",
                "; #@! TF.CreationDate,",
            )
        )
    ]


def plots():
    unchanged = []
    for folder, n in [("films", 9), ("drills", 2)]:

        def names(d, folder=folder):
            return {
                p.name
                for p in (d / folder).iterdir()
                if "Silkscreen" not in p.name and not p.name.endswith("gbrjob")
            }

        keys = names(Path.cwd())
        assert names(prior) == keys and len(keys) == n
        for name in sorted(keys):
            a = Path(folder) / name
            content = production_layers(a)
            assert production_layers(prior / a) == content, name
            unchanged.append(
                {
                    "file": name,
                    "commands_and_attributes": len(content),
                    "equal_to_12": True,
                    "normalized_sha256": hashlib.sha256(
                        ("\n".join(content) + "\n").encode()
                    ).hexdigest(),
                }
            )
    write("unchanged.csv", unchanged)
    for f in [
        "pins.csv",
        "positions.csv",
        "lengths.csv",
        "included.csv",
        "Pocket.kicad_dru",
        "Pocket.kicad_pro",
    ]:
        assert Path(f).read_bytes() == (prior / f).read_bytes(), f
    for f in ["report.json", "copper.json"]:
        a, b = load(prior / f), load(f)
        assert a.pop("revision") == "2c.12" and b.pop("revision") == "2c.13" and a == b
    for f in ["saved.json", "test.json"]:
        q = load(f)
        assert all(
            q[k] == []
            for k in [
                "ignored_checks",
                "violations",
                "unconnected_items",
                "schematic_parity",
            ]
        )
    q = load("erc.json")
    assert not q["ignored_checks"] and all(not t["violations"] for t in q["sheets"])
    print(
        "9 non-legend Gerbers, two drill files and placement export unchanged. No skipped checks."
    )


def passive(ref, value, desc):
    v = value.replace("µ", "u").replace(" ", "").removeprefix("4x")
    if ref.startswith("C"):
        v = v if v.endswith("F") else v + "F"
    if ref.startswith("R"):
        v = v.removesuffix("R").removesuffix("Ω").replace("4k7", "4.7k") + "Ω"
    if not ref.startswith(("C", "R", "L")):
        return ""
    # Look for an actual token after the MPN. A 270-ohm description must fail 27R.
    assert v in desc.split(" - ", 1)[1].split(), (ref, v, desc)
    return v


def parts_check():
    old = load(prior / "scan.json")
    now = load("scan.json")
    sites = now["parts"]
    changes = []
    for ref, p in sites.items():
        q = old["parts"][ref].copy()
        if p != q:
            assert (
                ref in ("R9", "R10")
                and q["code"] == "C25099"
                and q["mpn"] == "0402WGF2700TCE"
            )
            q.update(code="C25100", mpn="0402WGF270JTCE")
            changes.append(ref)
        assert p == q, ref
    assert (
        sorted(changes) == ["R10", "R9"]
        and now["vias"] == old["vias"]
        and len(now["vias"]) == 317
    )
    assert len(old["stock"]) == 261 and not now["stock"]
    nets, sch = netmap("map.xml")
    baseline, _ = netmap(prior / "map.xml")
    assert nets == baseline
    native = {(r, a[0]): a[1] for r, t in sites.items() for a in t["pads"] if a[0]}
    wanted = {(t["ref"], t["pin"]): t["net"] for t in rows("pins.csv")}
    assert native == nets and {k: norm(v) for k, v in native.items()} == wanted
    assert all(
        nets[r, p[0]] == p[1] for r, s in sites.items() for p in s["pads"] if p[0]
    )
    pk = index(rows("parts.csv"), "ref")
    before = index(rows(prior / "parts.csv"), "ref")
    loc = index(rows("positions.csv"), "ref")
    pick = index(rows("included.csv"), "Ref")
    fit = {r for r, p in pk.items() if p["fit"] == "fit"}
    assert (
        len(pk) == 135
        and set(pk) == set(sch) == set(loc) == set(before)
        and len(fit) == 118
    )
    assert fit == set(pick) == {r for r, q in sites.items() if q["model"]}
    assert set(sites) - set(pk) == {"H1", "H2", "H3", "H4"}
    responsibility = {}
    for doc in sorted((here / "reviews").glob("*.md")):
        content = doc.read_text()
        [rr] = re.findall(r"^Refs: (.*)$", content, re.MULTILINE)
        [cc] = re.findall(r"^Codes: (.*)$", content, re.MULTILINE)
        refs = rr.split()
        codes = cc.split()
        assert set(codes) == {before[r]["code"] for r in refs} and len(codes) == len(
            set(codes)
        ), doc
        assert (
            "https://" in content
            and "2c2cc13204d255152a6a1d50e7e5e003426c9be042b4fc260940c6de9fee4557"
            in content
        )
        for ref in refs:
            assert ref not in responsibility
            responsibility[ref] = doc.name
    assert set(responsibility) == fit
    snapshot = index(stream(here.parent / "check-08/evidence/01-parts.jsonl"), "code")
    pages = index(stream(here / "evidence/descriptions.jsonl"), "code")
    codes = {pk[r]["code"] for r in fit}
    assert len(codes) == 54 and codes | {"C25099"} == set(pages)
    for c in ["C25100", "C25099", "C19273934"]:
        source = here.parent / "check-10" if c == "C19273934" else here / "evidence"
        entry = load(source / (c + ".json"))
        assert entry["same"] and entry["searchBands"] == entry["detailBands"]
        for channel in ("page", "search", "detail"):
            assert (
                entry[channel]["componentCode"] == c
                and entry[channel]["componentModelEn"] == pages[c]["expected"]
            )
        if c == "C25099":
            continue
        snapshot[c] = {
            "code": c,
            "mpn": entry["detail"]["componentModelEn"],
            "when": entry["utc"],
            "service": entry["service"][0],
            "page_process": entry["service"][1],
            "exact_code": True,
            "exact_mpn": True,
            "assembly_tiers_equal": True,
        }
    assert "270Ω" in pages["C25099"]["description"].split()
    for r in ("R9", "R10"):
        try:
            passive(r, pk[r]["value"], pages["C25099"]["description"])
        except AssertionError:
            pass
        else:
            raise AssertionError("old 270-ohm part admitted")
    legends = index(rows(here / "marks.csv"), "ref")
    contacts = []
    parts = []
    for ref, t in pk.items():
        xm = sch[ref]
        fields = {a.get("name"): a.text or "" for a in xm.findall("fields/field")}
        site = sites[ref]
        face = site["face"]
        x, y = site["xy"]
        angle = site["rot"]
        assert (
            site["id"] == xm.findtext("footprint") == t["footprint"]
            and xm.findtext("value") == site["value"] == t["value"]
        ), ref
        locrow = loc[ref]
        assert (
            float(locrow["x_mm"]),
            float(locrow["y_mm"]),
            float(locrow["degrees"]),
            locrow["face"],
        ) == (x, y, angle, face)
        for pin, net, px, py, w, h, dx, dy, kind, pf, pb in site["pads"]:
            contacts.append(
                {
                    "ref": ref,
                    "face": face,
                    "pin": pin,
                    "net": norm(net),
                    "x_front": px,
                    "x_view": round(34.5 - px, 6) if face == "B" else px,
                    "y": py,
                    "w": w,
                    "h": h,
                    "drill_x": dx,
                    "drill_y": dy,
                    "shape": kind,
                    "paste": ("F" if pf else "") + ("B" if pb else ""),
                }
            )
        if ref not in fit:
            continue
        exp = pick[ref]
        assert (exp["Side"], float(exp["Rot"]), exp["Val"]) == (
            "bottom" if face == "B" else "top",
            angle,
            t["value"],
        )
        assert (
            math.dist((x + 100, -y - 35), (float(exp["PosX"]), float(exp["PosY"])))
            < 0.000002
        )
        code = t["code"]
        mpn = t["mpn"]
        ev = snapshot[code]
        page = pages[code]
        assert (
            code == site["code"] == fields["CandidateCode"]
            and mpn == site["mpn"] == fields["MPN"] == ev["mpn"] == page["expected"]
        ), ref
        assert (
            mpn in page["title"]
            and ev["exact_code"]
            and ev["exact_mpn"]
            and ev["assembly_tiers_equal"]
        )
        token = passive(ref, t["value"], page["description"])

        def xy(n, face=face, site=site, ref=ref):
            matches = [
                (str(round((34.5 - a[2] if face == "B" else a[2]), 6)), str(a[3]))
                for a in site["pads"]
                if a[0] == n
            ]
            assert len(matches) == 1, (ref, n, matches)
            return ",".join(matches[0])

        parts.append(
            {
                "ref": ref,
                "mpn": mpn,
                "code": code,
                "value": t["value"],
                "value_token": token,
                "face": face,
                "kicad_degrees": angle,
                "x_center_view": round(34.5 - x if face == "B" else x, 5),
                "y_center": y,
                "pad1_view": xy("1"),
                "pad2_view": xy("2"),
                "pad1_net": wanted[ref, "1"],
                "pad2_net": wanted[ref, "2"],
                "ink_index": ref in legends,
                "footprint": site["id"],
                "baseline_review": "reviews/" + responsibility[ref],
                "identity12": before[ref]["code"],
                "catalog_when": ev["when"],
                "process": ev["page_process"],
                "description_utc": page["utc"],
                "link": page["url"],
            }
        )
    assert (
        len(parts) == 118
        and len(legends) == 22
        and set(legends)
        == {r for r in fit if r.startswith(("Q", "D", "Y", "U", "J")) and r != "J102"}
        | {"L1"}
    )
    write("inspection.csv", parts)
    write("contacts.csv", contacts)
    print(
        len(parts),
        "placements",
        len(codes),
        "codes",
        len(nets),
        "terminal groups",
        sum(bool(t["value_token"]) for t in parts),
        "passive values;",
        Counter(r["face"] for r in parts),
    )


if __name__ == "__main__":
    plots()
    parts_check()
