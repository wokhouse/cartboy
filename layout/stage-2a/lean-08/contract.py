"""Review contract. Source = lean 08, one explicitly numbered Economic variant."""

import collections
import csv
import hashlib
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / "bom/stage-2a/lean-08/parts.csv"
assert (
    hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    == "268e8899f926768bb746f407005bc219bb8babb18be28d13849f1d18569ed5b6"
)
with SOURCE.open(newline="") as f:
    rows = list(csv.DictReader(f, strict=True))
parts = {r["ref"]: r for r in rows}
assert len(parts) == len(rows) == 65 and all(r["qty"] == "1" for r in rows)
assert parts["U14"]["pins_by_number"] == "vinchg usb 0 feed"
parts["U14"].update(
    mpn="TPS22917DBVR",
    code="C2681320",
    package="DBV0006A",
    pins_by_number="usb 0 feed nc_slew vinchg vinchg",
    rating="1–5.5 V, 2 A; active high, CT open, QOD to OUT",
    purpose="charger feed with discharge; Economic trial, not qualified",
)
bare = dict(
    zip(
        ["P1", "P2"] + [f"TP0{i}" for i in range(1, 8)],
        ["lead", "rsock", "0", "v33", "dio", "clk", "reset", "tx", "rx"],
        strict=True,
    )
)
expected: dict[tuple[str, str], str] = {(r, "1"): n for r, n in bare.items()}
for ref, part in parts.items():
    for i, net in enumerate(part["pins_by_number"].split()):
        expected[ref, "ABCD"[i] if ref == "SW1" else str(i + 1)] = net
counts = collections.Counter(expected.values())
assert (len(expected), len(counts)) == (343, 83)
assert {n for n, k in counts.items() if k == 1} == {
    "pg",
    "nc2",
    "nc_tm",
    "nc_stat2",
    "nc_stat1",
    "nc_s2",
    "nc_dm1",
    "nc_dp1",
    "nc_dm2",
    "nc_dp2",
    "nc_s1",
    "nc_st",
    "nc_ct",
    "nc_slew",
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
    assert len(c) == 74 and {x.get("ref") for x in c} == parts.keys() | bare.keys()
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
    pins = {}
    for net in t.findall("./nets/net"):
        for p in net.findall("node"):
            k = p.get("ref"), p.get("pin")
            assert k not in pins
            pins[k] = net.get("name")
    compare(pins)
    for k, bad in [
        (("P2", "1"), "/0"),
        (("U14", "1"), "/vinchg"),
        (("U14", "3"), "/0"),
        (("U3", "27"), "/want"),
    ]:
        try:
            compare({**pins, k: bad})
        except AssertionError:
            continue
        raise AssertionError(k)
    return pins


if __name__ == "__main__":
    assert Path(sys.argv[1]).exists(), "missing native 08E netlist"
    print(len(check(sys.argv[1])), "numbered terminals; 4 negative controls")
