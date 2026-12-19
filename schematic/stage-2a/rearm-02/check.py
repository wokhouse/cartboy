"""Compare the new KiCad export with both the proposed register and the pinned rearm-01 control."""

import csv
import json
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from edges import decode

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = ROOT / "bom/stage-2a/minimum-04"
OLD = ROOT / "layout/stage-2a/route-03"
NATIVE = {"P+": "P1", "P-": "P2"}
PREV = HERE.with_name("rearm-01")
CHANGES = {
    "U8.6": ("nc_q1", "deny"),
    "U8.12": ("v33", "armed"),
    "U10.10": ("half", "third"),
    "U10.11": ("gate", "loss"),
    "U10.13": ("accept", "clear"),
    "R22.1": ("v33", "en"),
    "R22.2": ("half", "loss"),
    "R23.1": ("half", "spent_n"),
    "R23.2": ("0", "loss"),
}
EXTRA = {"Q2": "deny 0 accept", "RN5": "v33 two third gate accept 0 third two"}


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f, strict=True))


def index(records):
    result = {}
    for r in records:
        owner = NATIVE.get(r["ref"], r["ref"])
        key = owner + "." + r["pin"]
        if key in result:
            raise ValueError("duplicate " + key)
        result[key] = r["net"]
    return result


def intent():
    prior = index(rows(PREV / "terminals.csv"))
    assert len(prior) == 294
    assert prior.pop("R17.1") == "armed"
    assert prior.pop("R17.2") == "accept"
    for k, (old, new) in CHANGES.items():
        assert prior[k] == old, k
        prior[k] = new
    for r, values in EXTRA.items():
        for n, v in enumerate(values.split(), 1):
            prior[f"{r}.{n}"] = v
    return prior


def validate(pins):
    expected = intent()
    terms = rows(HERE / "terminals.csv")
    assert index(terms) == expected
    assert Counter(r["kind"] for r in terms) == {"board": 294, "bare": 9}
    counts = Counter(expected.values())
    assert len(pins) == 303 and pins.keys() == expected.keys()
    for pin, net in expected.items():
        actual = pins[pin]
        ref, num = pin.split(".")
        if counts[net] == 1:
            ok = actual.startswith("unconnected-(" + ref + "-") and actual.endswith(
                "-Pad" + num + ")"
            )
        else:
            ok = actual == "/" + net
        if not ok:
            raise ValueError(f"{pin}: expected {net}, got {actual}")
    assert len(counts) == len(set(pins.values())) == 77


def check(xml):
    validate(decode(xml))
    doc = ET.parse(xml)
    comps = {x.get("ref"): x for x in doc.findall("./components/comp")}
    assert len(comps) == 77
    parts = rows(HERE / "parts.csv")
    assert len(parts) == len({x["ref"] for x in parts}) == 68
    prior = {x["ref"]: x for x in rows(PREV / "parts.csv")}
    assert {x["ref"] for x in parts} == (prior.keys() - {"R17"}) | EXTRA.keys()
    expected = intent()
    prior.update(Q2=prior["Q1"], RN5=prior["RN1"])
    for part in parts:
        r = part["ref"]
        if r in prior:
            for name, value in prior[r].items():
                if name not in ("purpose", "pins_by_number", "block", "ref", "status"):
                    assert part[name] == value, (r, name)
        for key, field in [("MPN", "mpn"), ("CandidateCode", "code")]:
            assert comps[r].findtext(f'fields/field[@name="{key}"]') == part[field], r
        nets = part["pins_by_number"].split()
        numbers = "ABCD" if r == "SW1" else range(1, len(nets) + 1)
        assert {f"{r}.{n}": v for n, v in zip(numbers, nets, strict=True)} == {
            k: v for k, v in expected.items() if k.split(".")[0] == r
        }, r
    assert comps["U11"].findtext("footprint") == "Trial65:DYY0014A"
    assert comps["C22"].findtext("footprint") == "Trial65:C_0402"
    assert comps["C22"].findtext("value") == "100nF"
    for item in comps.values():
        lib, fprint = item.findtext("footprint").split(":")
        assert lib == "Trial65"
        name = "Trial65.pretty/" + fprint + ".kicad_mod"
        assert (HERE / name).read_bytes() == (OLD / name).read_bytes(), name
    for ref, fp, labels in [
        ("Q2", "SOT23_AO", "G S D"),
        ("RN5", "Array_TC164", "1A 2A 3A 4A 4B 3B 2B 1B"),
    ]:
        assert comps[ref].findtext("footprint") == "Trial65:" + fp
        handlers = {
            n.get("pin"): n.get("pinfunction")
            for n in doc.findall(f'./nets/net/node[@ref="{ref}"]')
        }
        assert handlers == {
            str(i): f"{x}_{i}" for i, x in enumerate(labels.split(), 1)
        }, handlers
    fn = [
        "1Y",
        "1A",
        "1B",
        "2Y",
        "2A",
        "2B",
        "GND",
        "3A",
        "3B",
        "3Y",
        "4A",
        "4B",
        "4Y",
        "VCC",
    ]
    labels = {
        p.get("pin"): p.get("pinfunction")
        for p in doc.findall('./nets/net/node[@ref="U11"]')
    }
    assert labels == {str(i): f"{x}_{i}" for i, x in enumerate(fn, 1)}


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    subprocess.run(
        ["sha256sum", "-c", "--strict", "--quiet", "SHA256SUMS", "inputs.sha256"],
        cwd=BASE,
        check=True,
    )
    subprocess.run(
        ["sha256sum", "--quiet", "-c", "--strict", "SHA256SUMS"], cwd=OLD, check=True
    )
    subprocess.run(
        ["sha256sum", "-c", "--quiet", "--strict", "SHA256SUMS", "inputs.sha256"],
        cwd=PREV,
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
        "rearm-02: 68 parts + 9 contacts; 303 pins, 77 groups, nine prior pin changes. ERC: 0 findings, 0 checks skipped on second run."
    )


if __name__ == "__main__":
    main()
