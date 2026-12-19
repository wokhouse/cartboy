"""Check the hardware delta against 05b and re-export native circuits in private scratch."""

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
PRIOR = HERE.with_name("rearm-05")
LOGIC = HERE.with_name("rearm-02")
if not __debug__:
    raise RuntimeError("enable assertions")


def control_module():
    src = LOGIC / "edges.py"
    if src.resolve() != src:
        raise ValueError("linked control helper")
    subprocess.run(
        ["sha256sum", "--strict", "--quiet", "-c", "-"],
        cwd=LOGIC,
        input=b"01172dc89f7713aed01b2e3dc9392c9ad6ccfae6729c7066099c874250272804  edges.py\n",
        check=True,
    )
    spec = importlib.util.spec_from_file_location("control02", src)
    if not spec or not spec.loader:
        raise ImportError(src)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Two isolated decoders. The 05b reader must reject the new timer; never
# relax identification to a family prefix or modify the pinned helper.
prior_decoder = control_module()
control = control_module()
control.PARTS = {**control.PARTS, "U9": "CD74HC221M96", "U17": "LM339LVDYYR"}


def export(directory):
    decoder = prior_decoder if directory.resolve() == PRIOR else control
    return decoder.export(directory)


NATIVE = {"P+": "P1", "P-": "P2"}
CHANGES = {
    "U9.1": ["seen", "0"],
    "U9.2": ["start", "want"],
    "U9.3": ["time_ok", "v33"],
    "U9.4": ["0", "nc_early_n"],
    "U9.8": ["v33", "0"],
    "R27.1": ["prime", "bias"],
    "P2.1": ["0", "rsock"],
    "U16.6": ["start", "matched"],
    "U16.8": ["allowed", "start"],
    "U16.9": ["port_air", "early"],
    "U16.10": ["armed", "matched"],
    "U16.12": ["allowed", "port_air"],
}
NEW = {
    "R31": "v33 er",
    "C31": "er ec",
    "R32": "rsock 0",
    "R33": "spent_n blank",
    "C33": "blank 0",
    "R34": "blank sense",
    "R35": "rsock sense",
    "R36": "v33 floor_i",
    "R37": "floor_i 0",
    "R38": "gate age",
    "C32": "age 0",
    "U17": "clear clear v33 floor_i sense rsock trip age two feed_s third 0 bias clear",
    "C30": "v33 0",
    "R39": "bias ts",
    "R40": "prime bias",
    "R41": "vinchg feed_s",
    "R42": "feed_s 0",
}
IDENTITY = {
    "U9": ("CD74HC221M96", "C133954"),
    "R31": ("RT0603BRD0710KL", "C95204"),
    "C31": ("CL05B104KO5NNNC", "C1525"),
    "R32": ("LR2512-22R030F4", "C304388"),
    "R33": ("RT0603BRD072K55L", "C326728"),
    "C33": ("CL10A105KB8NNNC", "C15849"),
    "R34": ("0603WAF1003T5E", "C25803"),
    "R35": ("RT0603BRD071K78L", "C861207"),
    "R36": ("0603WAF4703T5E", "C23178"),
    "R37": ("RT0603BRD072K55L", "C326728"),
    "R38": ("0603WAF4703T5E", "C23178"),
    "C32": ("CL21A106KAYNNNE", "C15850"),
    "U17": ("LM339LVDYYR", "C19269772"),
    "C30": ("CL05B104KO5NNNC", "C1525"),
    "R39": ("0603WAF4703T5E", "C23178"),
    "R40": ("RT0603BRD072K55L", "C326728"),
    "R41": ("0603WAF1003T5E", "C25803"),
    "R42": ("0603WAF1003T5E", "C25803"),
}


def rows(path):
    with path.open(newline="") as f:
        table = csv.DictReader(f, strict=True)
        names = table.fieldnames
        if not names or len(set(names)) != len(names) or "" in names:
            raise ValueError("invalid headers: " + path.name)
        records = list(table)
        if any(None in r or None in r.values() for r in records):
            raise ValueError("wrong row width: " + path.name)
        return records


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
    assert len(pins) == 391
    for k, (old, new) in CHANGES.items():
        assert pins[k] == old, k
        pins[k] = new
    for ref, names in NEW.items():
        extra = numbered(ref, names)
        assert not pins.keys() & extra.keys()
        pins.update(extra)
    pins.update(
        {
            f"U9.{n}": name
            for n, name in enumerate(
                ["seen", "start", "time_ok", "nc_window_n", "early", "ec", "er", "v33"],
                9,
            )
        }
    )
    return pins


def validate(pins):
    expected = intent()
    terms = rows(HERE / "terminals.csv")
    assert index(terms) == expected
    assert Counter(r["kind"] for r in terms) == {"board": 436, "bare": 9}
    assert pins.keys() == expected.keys() and len(pins) == 445, "numbered terminal set"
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
    assert len(set(pins.values())) == len(counts) == 103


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
            in {
                "C1",
                "C2",
                "C3",
                "C7",
                "C10",
                "C11",
                "C12",
                "C13",
                "C15",
                "C21",
                "C25",
                "C32",
            }
            else "C_0603"
            if ref in {"C4", "C20", "C26", "C33"}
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
        "U17": "DYY0014A",
        "U10": "DYY0014A",
        "U11": "DYY0014A",
        "U12": "DYY0014A",
        "U15": "DYY0014A",
        "U16": "DYY0014A",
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
    previous = rows(PRIOR / "parts.csv")
    identities = {p["ref"]: (p["mpn"], p["code"]) for p in previous}
    prior = set(identities)
    assert len(prior) == len(previous) == 87
    assert set(IDENTITY) == set(NEW) | {"U9"}
    identities.update(IDENTITY)
    assert all(identities[p["ref"]] == (p["mpn"], p["code"]) for p in parts)
    assert len(owners) == len(parts) == 104 and owners == prior | set(NEW)
    assert len(comps) == len(doc.findall("./components/comp")) == 113 and set(
        comps
    ) - owners == {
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
        if ref in ("U13", "U14", "U9", "R32"):
            assert not footprint, ref
            continue
        assert footprint == "Trial65:" + expected_land(ref), ref
        name = footprint.split(":")[1]
        assert land(HERE, name).read_bytes() == land(PRIOR, name).read_bytes()
    assert len(CHANGES) == 12 and len(NEW) == 17
    for ref, expected in {
        "U9": "iiioo--wiiioo--w",
        "U17": "ccwiiiiiiiiwcc",
    }.items():
        types = {
            x.get("pin"): x.get("pintype").split("+")[0]
            for x in doc.findall(f'./nets/net/node[@ref="{ref}"]')
        }
        keys = {"i": "input", "o": "output", "c": "open_collector", "w": "power_in"} | {
            "-": "passive"
        }
        assert types == {str(i): keys[t] for i, t in enumerate(expected, 1)}, types
    assert comps["U16"].findtext("value") == "SN74HCS08DYYR"
    assert comps["C29"].findtext("value") == "100nF"
    functions = {
        node.get("pin"): node.get("pintype")
        for node in doc.findall('./nets/net/node[@ref="U16"]')
    }
    assert functions == {
        str(i): "output"
        if i in {3, 6, 8, 11}
        else "power_in"
        if i in {7, 14}
        else "input"
        for i in range(1, 15)
    }, functions
    for ref, names in {
        "U8": "1CLR_N 1D 1CLK 1PRE_N 1Q 1Q_N GND 2Q_N 2Q 2PRE_N 2CLK 2D 2CLR_N VCC",
        "U9": "1A_N 1B 1R_N 1Q_N 2Q 2CX 2RXCX GND 2A_N 2B 2R_N 2Q_N 1Q 1CX 1RXCX VCC",
        "U17": "OUT2 OUT1 VCC IN1- IN1+ IN2- IN2+ IN3- IN3+ IN4- IN4+ GND OUT4 OUT3",
        "U11": "1Y 1A 1B 2Y 2A 2B GND 3A 3B 3Y 4A 4B 4Y VCC",
        "U16": "1A 1B 1Y 2A 2B 2Y GND 3Y 3A 3B 4Y 4A 4B VCC",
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
        "rearm-06: 104 parts + 9 contacts; 445 pins, 103 groups, 12 changed and 54 added terminals. U9/U13/U14/R32 lands withheld. ERC: 0 findings, 0 checks skipped on second run."
    )


if __name__ == "__main__":
    main()
