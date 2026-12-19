"""Run KiCad on a disposable copy. Test the exported pins, not the capture script."""

import collections
import csv
import json
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2] / "bom/stage-2a/prepcb-01"


def rows(p):
    with p.open(newline="") as f:
        return list(csv.DictReader(f, strict=True))


def capture(tmp):
    top = "Cart.kicad_sch"
    assert (HERE / top).is_file(), "missing native 2a root schematic"
    for f in list(HERE.glob("*.kicad_*")) + [HERE / "sym-lib-table"]:
        if f.suffix not in (".kicad_prl", ".kicad_pcb"):
            shutil.copy2(f, tmp / f.name)

    def sch(*args):
        return subprocess.run(["kicad-cli", "sch", *args, top], cwd=tmp, check=True)

    sch("export", "netlist", "--format", "kicadxml", "-o", "actual.xml")
    tree = ET.parse(tmp / "actual.xml")
    comps = tree.findall("./components/comp")
    refs = {c.attrib["ref"]: c.findtext("value") for c in comps}
    assert len(refs) == len(comps) and not any("?" in r for r in refs)
    pins = {}
    for net in tree.findall("./nets/net"):
        for n in net.findall("node"):
            k = n.attrib["ref"] + "." + n.attrib["pin"]
            assert k not in pins, k
            pins[k] = net.attrib["name"].split("/")[-1]
    sch("export", "pdf", "-o", "review.pdf")
    sch("erc", "--severity-all", "--format", "json", "-o", "erc.json")
    errs = [
        item
        for s in json.loads((tmp / "erc.json").read_text())["sheets"]
        for item in s["violations"]
    ]
    print(
        "sheets",
        len(tree.findall("./design/sheet")),
        "references",
        len(refs),
        "pins",
        len(pins),
        "erc",
        collections.Counter((v["severity"], v["type"]) for v in errs),
    )
    return refs, pins, errs


def check(p, groups):
    for name, line in groups.items():
        for key in line.split():
            assert p.get(key) == name, (key, p.get(key), name)


power = {
    "VBUS": "J1.2 J1.11 F2.1 TP09.1",
    "CC1": "R8.1 D2.1",
    "CC2": "R9.1 D3.1",
    "GND": "U4.5 U4.11 U6.9 U6.3 U6.11 U5.B1 Q1.2 R12.2 R13.2 R8.2 R9.2",
    "BAT": "F1.2 U4.2 C7.1 TP12.1",
    "SYS": "U4.1 C8.1 TP11.1",
    "PROT5": "U5.A2 C9.1",
    "CHG_IN": "U5.A1 C6.1 U4.10 R14.1 TP10.1",
    "CE_N": "Q1.3 R14.2 U4.4 TP14.1",
    "CHG_EN": "U5.B2 R16.1 TP24.1",
    "V33": "U6.1 U6.10 U2.6 U2.5",
    "LOG_IN": "U6.5 U6.6 U6.7 U6.8 C10.1",
    "VSET": "U4.7 R12.1",
    "ISET": "U4.8 R13.1",
    "TS": "U4.6 TP13.1",
}
load = {
    "BAT": "U17.1 U17.2 U17.4",
    "B_IN": "U17.7 U17.8 U11.6 C18.1",
    "DRIVE_A": "U17.3 TP15.1",
    "DRIVE_B": "U11.1 TP16.1",
    "REG": "L2.2 C19.1 C20.1 R35.1",
    "FB": "U11.3 R35.2 R36.1 C22.2",
    "S_PLUS": "R49.1 U15.1",
    "SOCKET": "R49.2 U15.2 TP20.1",
    "GND": "TP21.1 U11.4 U17.5 U17.9",
    "ALERT_N": "U15.5 TP17.1",
    "RESET_N": "U2.1 U1.8 TP05.1",
    "SWDIO": "U1.28 TP03.1",
    "SWCLK": "U1.1 TP04.1",
    "TX": "U1.25 TP06.1",
    "RX": "U1.26 TP07.1",
    "GATE": "U3.2 R7.1 TP08.1",
    "FREE_A": "SW2.2 TP22.1",
    "FREE_B": "SW3.2 TP23.1",
}


def main():
    assert __debug__
    with tempfile.TemporaryDirectory() as d:
        ref, pins, errs = capture(Path(d))
        check(pins, power)
        check(pins, load)
        baseline = rows(BASE / "bom.csv")
        missing = {r["Reference"] for r in baseline if r["Qty"] == "1"} - set(ref)
        assert not missing, missing
        assert not set(ref) & {r["Reference"] for r in baseline if r["Qty"] == "?"}
        assert (
            ref["R12"] == "130k"
            and ref["R13"] == "680"
            and ref["C19"] == ref["C20"] == "10u"
        )
        for key, wrong in [
            ("U17.1", "SYS"),
            ("U4.4", "GND"),
            ("U11.1", "DRIVE_A"),
            ("U1.25", "SWCLK"),
        ]:
            try:
                check({**pins, key: wrong}, {**power, **load})
            except AssertionError as e:
                assert e.args[0][0] == key
            else:
                raise AssertionError(("missed fault", key))
        assert not errs, errs[:2]
        compare(ET.parse(Path(d) / "actual.xml"))
        print(
            "pin checks and four rejection controls passed; no physical or release credit"
        )


def compare(xml):
    pos = rows(HERE / "positions.csv")
    terms = rows(HERE / "terminals.csv")
    byref = {r["ref"]: r for r in pos}
    bypin = {r["ref.pin"]: r for r in terms}
    assert len(byref) == len(pos) and len(terms) == len(bypin)
    assert len(xml.findall("./design/sheet")) == 1 + len({r["sheet"] for r in pos})
    parts = xml.findall("./components/comp")
    assert len(parts) == len(pos) and {c.attrib["ref"] for c in parts} == byref.keys()
    for part in parts:
        r = byref[part.attrib["ref"]]
        props = {n.attrib["name"]: n.get("value", "") for n in part.findall("property")}
        assert props["Sheetfile"] == r["sheet"] + ".kicad_sch", r
        assert props.get("Release") == "HOLD" and r["value"] == part.findtext(
            "value"
        ), r
        assert r["MPN"] == props.get("MPN", "") and r["legacyCode"] == props.get(
            "CandidateCode", ""
        ), r
        assert ("exclude_from_bom" in props) == (r["kind"] == "contact"), r
    members = collections.defaultdict(set)
    for pid, r in bypin.items():
        if r["net"] != "-":
            members[r["net"]].add(byref[pid.split(".")[0]]["sheet"])
    seen = set()
    names = set()
    for net in xml.findall("./nets/net"):
        name = net.attrib["name"]
        assert name not in names
        names.add(name)
        for nd in net.findall("node"):
            ref = nd.attrib["ref"]
            k = ref + "." + nd.attrib["pin"]
            assert k not in seen, k
            seen.add(k)
            r = bypin[k]
            want = r["net"]
            kind = nd.attrib["pintype"]
            assert kind.split("+")[0] == r["type"], (k, kind)
            if want == "-":
                assert len(net) == 1 and "no_connect" in kind, k
            else:
                sheets = members[want]
                assert len(net) > 1 and "no_connect" not in kind
                if len(sheets) == 1:
                    sheet = next(
                        s
                        for s in xml.findall("./design/sheet")
                        if s.findtext("title_block/source")
                        == next(iter(sheets)) + ".kicad_sch"
                    )
                    want = sheet.attrib["name"] + want
                assert name == want, (k, name, want)
    assert seen == bypin.keys()
    print(
        "all pins and exact sheet scopes match:",
        len(seen),
        "connected groups:",
        len(members),
        "NC:",
        len(names) - len(members),
    )
    for before in rows(BASE / "bom.csv"):
        if before["Qty"] == "1" and before["MPN"] != "?":
            now = byref[before["Reference"]]
            if before["Reference"] == "R35":
                assert (before["MPN"], now["MPN"], now["value"]) == (
                    "0603WAF3002T5E",
                    "0603WAF3092T5E",
                    "30.9k",
                )
            else:
                assert (
                    now["MPN"] == before["MPN"] and now["legacyCode"] == before["JLC"]
                ), now
    req = rows(HERE / "requirements.csv")
    assert len(req) == len(rows(BASE / "requirements.csv")) == 12
    assert {r["gap"] for r in req} == {
        r["gap"] for r in rows(BASE / "requirements.csv")
    }
    assert {r["outcome"] for r in req} == {"USB", "TEMP", "LEVEL", "FAULT", "CHARGE"}
    assert {r["bundle"] for r in req if r["bundle"].startswith("X")} == {
        r["Reference"] for r in rows(BASE / "bom.csv") if r["Qty"] == "?"
    }
    for row in req:
        assert (
            row["status"] == "HOLD"
            and row["remaining_evidence"]
            and row["pass_condition"]
        )
        assert set((row["parts"] + " " + row["probe"]).split()) <= byref.keys()
    assert not list(HERE.glob("*.kicad_pcb"))
    print("inventory", collections.Counter(r["kind"] for r in pos))


if __name__ == "__main__":
    main()
