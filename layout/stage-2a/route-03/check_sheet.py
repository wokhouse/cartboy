"""Cross-check a fresh native KiCad export, not the original capture script."""

import collections
import csv
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
MODEL = HERE.parents[2] / "bom/stage-2a/minimum-04"


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f, strict=True))


def check(xml):
    t = ET.parse(xml)
    parts = rows(MODEL / "parts.csv")
    terms = rows(MODEL / "terminals.csv")
    native = {"P+": "P1", "P-": "P2"}
    expected = {(native.get(r["ref"], r["ref"]), r["pin"]): r["net"] for r in terms}
    assert len(expected) == len(terms) == 278
    counts = collections.Counter(expected.values())
    observed = {}
    for n in t.findall("./nets/net"):
        for p in n.findall("node"):
            k = (p.get("ref"), p.get("pin"))
            assert k not in observed
            observed[k] = n.get("name")
    assert observed.keys() == expected.keys()
    for k, n in expected.items():
        if counts[n] == 1:
            assert observed[k].startswith("unconnected-(") and observed[k].endswith(
                "-Pad" + k[1] + ")"
            ), k
        else:
            assert observed[k] == "/" + n, (k, observed[k], n)
    assert len(counts) == len(set(observed.values())) == 71
    items = t.findall("./components/comp")
    byref = {e.get("ref"): e for e in items}
    assert len(items) == len(byref) == 74 and byref.keys() == {k[0] for k in expected}
    assert len(parts) == len({r["ref"] for r in parts}) == 65
    for r in parts:
        c = byref[r["ref"]]
        for key, field in [("MPN", "mpn"), ("CandidateCode", "code")]:
            assert c.findtext('fields/field[@name="' + key + '"]') == r[field], r["ref"]
    for c in items:
        lib, id_ = c.findtext("footprint").split(":")
        assert (
            lib == "Trial65"
            and (HERE / "Trial65.pretty" / (id_ + ".kicad_mod")).is_file()
        )
    controller = rows(HERE / "controller.csv")
    assert len(controller) == 28
    assert [(r["pin"], r["pad"], r["net"]) for r in controller] == [
        (r["pin"], r["pad"], r["net"]) for r in terms if r["ref"] == "U3"
    ]
    assert all(r["boot_or_use"] for r in controller)
    assert {k for k, n in observed.items() if n == "/lead"} == {
        ("U7", "7"),
        ("U7", "8"),
        ("P1", "1"),
    }
    assert [observed["J2", i] for i in "123"] == ["/pack", "/ts", "/0"]


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    subprocess.run(
        ["sha256sum", "-c", "--strict", "--quiet", "SHA256SUMS", "inputs.sha256"],
        cwd=MODEL,
        check=True,
    )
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
        "native schematic: 65 parts + 9 bare contacts, 278 terminals, 71 groups, all 28 controller pins. 0 ERC findings."
    )


if __name__ == "__main__":
    main()
