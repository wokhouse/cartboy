"""Read the exact bench candidate; fail on missing, merged or mis-numbered nets."""

import collections
import csv
import hashlib
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / "bom/stage-2a/vape-14/parts.csv"
assert (
    hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    == "db4e0904ee89a7b50d19f1f2a4e8c877602d089efbd41c8eb2e23919974e1328"
)
with SOURCE.open(newline="") as f:
    rows = list(csv.DictReader(f, strict=True))
parts = {r["ref"]: r for r in rows}
assert len(parts) == len(rows) == 36 and all(r["qty"] == "1" for r in rows)
bare = dict(
    zip(
        ["P1", "P2"] + [f"TP0{i}" for i in range(1, 8)],
        ["out", "0", "0", "v33", "dio", "clk", "reset", "tx", "rx"],
        strict=True,
    )
)
expected: dict[tuple[str, str], str] = {(r, "1"): n for r, n in bare.items()}
for ref, part in parts.items():
    for i, net in enumerate(part["pins_by_number"].split()):
        expected[ref, "ABCD"[i] if ref == "SW1" else str(i + 1)] = net
counts = collections.Counter(expected.values())
assert (len(expected), len(counts)) == (204, 54)
assert {n for n, k in counts.items() if k == 1} == {
    "nc_a12",
    "nc_c16",
    "nc_dm1",
    "nc_dm2",
    "nc_dp1",
    "nc_dp2",
    "nc_s1",
    "nc_s2",
    "nc_tm",
}


def compare(pins):
    assert pins.keys() == expected.keys(), pins.keys() ^ expected.keys()
    for k, net in expected.items():
        if counts[net] == 1:
            assert pins[k].startswith("unconnected-(" + k[0] + "-") and pins[
                k
            ].endswith("-Pad" + k[1] + ")"), (k, pins[k])
        else:
            assert pins[k] == "/" + net, (k, pins[k], net)
    assert len(set(pins.values())) == len(counts)


def check(xml):
    t = ET.parse(xml)
    c = t.findall("./components/comp")
    assert len(c) == 45 and {x.get("ref") for x in c} == parts.keys() | bare.keys()
    for x in c:
        ref = x.get("ref")
        if ref in parts:
            for k, v in [("MPN", "mpn"), ("CandidateCode", "code")]:
                assert x.findtext(f'fields/field[@name="{k}"]') == parts[ref][v], ref
        assert (
            HERE
            / "Trial65.pretty"
            / (str(x.findtext("footprint")).split(":")[1] + ".kicad_mod")
        ).is_file()
    with (SOURCE.parent / "terminals.csv").open(newline="") as f:
        terms = list(csv.DictReader(f, strict=True))
    labels = {(v["ref"], v["pin"]): (v["net"], v["function"], v["kind"]) for v in terms}
    assert len(labels) == len(terms) == len(expected)
    pins = {}
    for net in t.findall("./nets/net"):
        for p in net.findall("node"):
            k = p.get("ref"), p.get("pin")
            assert k not in pins
            pins[k] = net.get("name")
            assert labels[k] == (
                pins[k],
                p.get("pinfunction", ""),
                p.get("pintype", ""),
            ), k
    compare(pins)
    for k, bad in [
        (("P2", "1"), "/out"),
        (("U5", "10"), "/sys"),
        (("U1", "6"), "/sys"),
        (("Q1", "1"), "/usb"),
        (("U3", "24"), "/buck_en"),
        (("U17", "3"), "/cc1"),
        (("U17", "9"), "/pack"),
        (("J2", "2"), "/0"),
        (("Q1", "4"), "/ce_n"),
        (("U3", "20"), "/v33"),
        (("TP05", "1"), "/0"),
        (("RN9", "2"), "/a"),
    ]:
        try:
            compare({**pins, k: bad})
        except AssertionError:
            continue
        raise AssertionError(k)
    return pins


if __name__ == "__main__":
    assert Path(sys.argv[1]).exists(), "missing native vape 14 netlist"
    print(len(check(sys.argv[1])), "numbered terminals; 12 negative controls")
