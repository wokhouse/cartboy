"""Check the hardware delta against 02 and re-export native circuits in private scratch."""

import csv
import importlib.util
import json
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = ROOT / "bom/stage-2a/minimum-04"
PRIOR = HERE.with_name("rearm-02")
if not __debug__:
    raise RuntimeError("enable assertions")


def control_module():
    src = PRIOR / "edges.py"
    if src.resolve() != src:
        raise ValueError("linked control helper")
    subprocess.run(
        ["sha256sum", "--strict", "--quiet", "-c", "-"],
        cwd=PRIOR,
        input=b"01172dc89f7713aed01b2e3dc9392c9ad6ccfae6729c7066099c874250272804  edges.py\n",
        check=True,
    )
    spec = importlib.util.spec_from_file_location("control02", src)
    if not spec or not spec.loader:
        raise ImportError(src)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


control = control_module()
export = control.export
NATIVE = {"P+": "P1", "P-": "P2"}
CHANGES = {
    "U3.23": ["nc23", "request"],
    "U3.24": ["nc24", "prime"],
    "U3.27": ["nc27", "grant"],
    "U5.10": ["usb", "vinchg"],
    "C10.1": ["usb", "vinchg"],
    "U6.5": ["sys", "aux"],
    "U6.6": ["sys", "aux"],
    "U6.8": ["sys", "aux"],
    "C13.1": ["sys", "aux"],
    "C14.1": ["sys", "aux"],
    "RN4.4": ["nc_rn4", "request"],
    "RN4.5": ["0", "eligible"],
    "U3.4": ["nc4", "feed"],
    "U9.1": ["0", "seen"],
    "U9.2": ["v33", "armed"],
}
EXTRA = {
    "U12": "clear accept v33 third armed cold proof ts cold hot ts 0 eligible eligible",
    "U13": "0 aux usb 0 0 sys aux eligible",
    "U14": "vinchg usb 0 feed",
    "C23": "proof 0",
    "C24": "v33 0",
    "C25": "usb 0",
    "C26": "ts 0",
    "R24": "lead proof",
    "R25": "spent_n proof",
    "R26": "v33 high4",
    "RN6": "high4 high3 cold hot 0 hot cold high3",
    "R27": "prime ts",
    "R28": "eligible 0",
    "R29": "grant 0",
    "U15": "eligible v33 grant v33 feed nc_feed_n 0 nc_seen_n seen v33 window v33 memory v33",
    "C27": "v33 0",
    "R30": "feed 0",
    "R31": "gate memory",
    "C28": "memory 0",
}


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f, strict=True))


def numbers(ref):
    if ref == "U14":
        return ["A1", "A2", "B1", "B2"]
    if ref == "SW1":
        return list("ABCD")
    return None


def numbered(ref, nets):
    names = nets.split()
    pads = numbers(ref) or range(1, len(names) + 1)
    return {f"{ref}.{n}": v for n, v in zip(pads, names, strict=True)}


def index(records):
    d = {}
    for r in records:
        owner = NATIVE.get(r["ref"], r["ref"])
        k = owner + "." + r["pin"]
        bare = owner in {"P1", "P2", *(f"TP0{i}" for i in range(1, 8))}
        if r["kind"] != ("bare" if bare else "board"):
            raise ValueError("kind: " + k)
        if k in d:
            raise ValueError("duplicate pin " + k)
        d[k] = r["net"]
    return d


def intent():
    pins = index(rows(PRIOR / "terminals.csv"))
    assert len(pins) == 303
    for k, (old, new) in CHANGES.items():
        assert pins[k] == old, k
        pins[k] = new
    for ref, nodes in EXTRA.items():
        pins.update(numbered(ref, nodes))
    return pins


def validate(pins):
    expected = intent()
    terms = rows(HERE / "terminals.csv")
    assert index(terms) == expected
    assert Counter(r["kind"] for r in terms) == {"board": 370, "bare": 9}
    assert pins.keys() == expected.keys() and len(pins) == 379
    counts = Counter(expected.values())
    for pin, net in expected.items():
        actual = pins[pin]
        ref, n = pin.split(".")
        ok = (
            (
                actual.startswith("unconnected-(" + ref + "-")
                and actual.endswith("-Pad" + n + ")")
            )
            if counts[net] == 1
            else actual == "/" + net
        )
        if not ok:
            raise ValueError(f"{pin}: expected {net}, got {actual}")
    assert len(set(pins.values())) == len(counts) == 88


def land(here, name):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError(name)
    path = here / "Trial65.pretty" / (name + ".kicad_mod")
    if path.resolve() != path:
        raise ValueError("linked land: " + name)
    return path


def expected_land(ref):
    if ref.startswith("C"):
        return (
            "C_0805"
            if ref
            in {"C1", "C2", "C3", "C7", "C10", "C11", "C12", "C13", "C15", "C21", "C25"}
            else "C_0603"
            if ref in {"C4", "C20", "C26"}
            else "C_0402"
        )
    if ref.startswith("RN"):
        return "Array_4D03" if ref == "RN3" else "Array_TC164"
    if ref.startswith("R"):
        return "R_0603"
    if ref.startswith("TP"):
        return "Probe"
    return {
        "U1": "DMQ0006A",
        "U2": "DCT0008A",
        "U3": "QSOP28_G8R6",
        "U4": "YTL_2718_trial",
        "U5": "DLH0010A",
        "U6": "DSK0010A",
        "D1": "Everlight_19-337",
        "SW1": "XKB_TS1187A",
        "Q1": "SOT23_AO",
        "Q2": "SOT23_AO",
        "J1": "HRO_31M12",
        "J2": "JST_AUH_03",
        "U7": "DSG0008A",
        "U8": "DYY0014A",
        "U9": "DCU0008A",
        "U10": "DYY0014A",
        "U11": "DYY0014A",
        "U12": "DYY0014A",
        "U15": "DYY0014A",
        "L1": "TFM201610ALC",
        "L2": "FXL0630",
        "P1": "Lead",
        "P2": "Lead",
    }[ref]


def check(xml):
    validate(control.decode(xml))
    doc = ET.parse(xml)
    comps = {c.get("ref"): c for c in doc.findall("./components/comp")}
    parts = rows(HERE / "parts.csv")
    owners = {p["ref"] for p in parts}
    prior = {p["ref"] for p in rows(PRIOR / "parts.csv")}
    assert len(owners) == len(parts) == 87 and owners == prior | EXTRA.keys()
    assert len(comps) == 96 and set(comps) - owners == {
        "P1",
        "P2",
        *(f"TP0{i}" for i in range(1, 8)),
    }
    expected = intent()
    for part in parts:
        ref = part["ref"]
        for k, col in [
            ("MPN", "mpn"),
            ("CandidateCode", "code"),
            ("Purpose", "purpose"),
        ]:
            assert comps[ref].findtext(f'fields/field[@name="{k}"]') == part[col], ref
        assert numbered(ref, part["pins_by_number"]) == {
            k: v for k, v in expected.items() if k.startswith(ref + ".")
        }, ref
    for ref, comp in comps.items():
        footprint = comp.findtext("footprint")
        if ref in ("U13", "U14"):
            assert not footprint, ref
            continue
        assert footprint == "Trial65:" + expected_land(ref), ref
        name = footprint.split(":")[1]
        assert land(HERE, name).read_bytes() == land(PRIOR, name).read_bytes()
    for ref, names in {
        "U13": "GND VOUT VIN1 PR1 MODE VIN2 VOUT ST",
        "U14": "VOUT VIN GND ON",
        "U12": "OUT2 OUT1 VCC IN1- IN1+ IN2- IN2+ IN3- IN3+ IN4- IN4+ GND OUT4 OUT3",
        "U15": "1CLR_N 1D 1CLK 1PRE_N 1Q 1Q_N GND 2Q_N 2Q 2PRE_N 2CLK 2D 2CLR_N VCC",
    }.items():
        roles = {
            node.get("pin"): node.get("pinfunction")
            for node in doc.findall(f'./nets/net/node[@ref="{ref}"]')
        }
        assert roles == {
            i.split(".")[1]: role + "_" + i.split(".")[1]
            for i, role in numbered(ref, names).items()
        }, roles


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    subprocess.run(
        ["sha256sum", "-c", "--strict", "--quiet", "SHA256SUMS", "inputs.sha256"],
        cwd=BASE,
        check=True,
    )
    subprocess.run(
        ["sha256sum", "--quiet", "-c", "--strict", "inputs.sha256"],
        cwd=HERE,
        check=True,
    )
    subprocess.run(
        ["sha256sum", "-c", "--quiet", "--strict", "SHA256SUMS", "inputs.sha256"],
        cwd=PRIOR,
        check=True,
    )
    assert not list(HERE.glob("*.kicad_pcb"))
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for name in (
            "Minimum.kicad_sch",
            "Minimum.kicad_pro",
            "Trial65.kicad_sym",
            "sym-lib-table",
            "fp-lib-table",
        ):
            shutil.copyfile(HERE / name, d / name)
        shutil.copytree(HERE / "Trial65.pretty", d / "Trial65.pretty")

        def cli(*args):
            subprocess.run(
                ["kicad-cli", "sch", *args, "Minimum.kicad_sch"],
                cwd=d,
                check=True,
                stdout=subprocess.DEVNULL,
            )

        cli("export", "netlist", "--format", "kicadxml", "-o", "actual.xml")
        check(d / "actual.xml")
        for repeat in (False, True):
            cli(
                "erc",
                "--severity-all",
                "--exit-code-violations",
                "--format",
                "json",
                "-o",
                "erc.json",
            )
            report = json.loads((d / "erc.json").read_text())
            assert not any(s["violations"] for s in report["sheets"])
            if repeat:
                assert not report["ignored_checks"]
            pro = d / "Minimum.kicad_pro"
            cfg = json.loads(pro.read_text())
            cfg.setdefault("erc", {}).setdefault("rule_severities", {}).update(
                {e["key"]: "warning" for e in report["ignored_checks"]}
            )
            pro.write_text(json.dumps(cfg))
    print(
        "rearm-03: 87 parts + 9 contacts; 379 pins, 88 groups, 15 prior pin changes. U13/U14 lands withheld. ERC: 0 findings, 0 checks skipped on second run."
    )


if __name__ == "__main__":
    main()
