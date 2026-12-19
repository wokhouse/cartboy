#!/usr/bin/python3
"""Compare the actual KiCad placement and model graph. No manufacturing outputs."""

import collections
import csv
import itertools
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
MODEL = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else HERE.parents[2] / "bom/stage-2a/minimum-02"
)


def rows(name):
    with (MODEL / name).open(newline="") as f:
        return list(csv.DictReader(f))


def diff(expected, actual):
    return sorted(
        k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k)
    )


def verify(folder):
    parts = rows("parts.csv")
    pins = rows("terminals.csv")
    ids = {r["ref"]: r for r in parts}
    bare = {r["ref"] for r in pins if r["kind"] == "bare"}
    assert len(ids) == len(parts) == 45 and all(r["qty"] == "1" for r in parts)
    assert len({r["code"] for r in parts}) == 27
    assert bare == {f"TP{i:02d}" for i in range(1, 8)} | {"P+", "P-"}
    expected = {(r["ref"], r["pin"]): r["net"] for r in pins}
    assert len(expected) == len(pins) == 201
    groups = collections.Counter(expected.values())
    for ref, part in ids.items():
        assert [r["net"] for r in pins if r["ref"] == ref] == part[
            "pins_by_number"
        ].split(), ref
    board = pcb.LoadBoard(str(folder / "Minimum.kicad_pcb"))
    fps = list(board.GetFootprints())
    aliases = {"P1": "P+", "P2": "P-"}
    refs = {aliases.get(fp.GetReference(), fp.GetReference()): fp for fp in fps}
    assert len(fps) == len(refs) and set(refs) == set(ids) | bare, (
        "unexpected population",
        len(fps),
        sorted((set(ids) | bare) ^ set(refs)),
    )
    assert board.Tracks().size() == 0 and board.GetAreaCount() == 0, (
        "baseline is intentionally unrouted"
    )
    print(len(ids), "candidate parts,", len(bare), "bare contacts")

    xml = ET.parse(folder / "nets.xml")
    syms = {n.get("ref"): n for n in xml.findall("./components/comp")}
    assert len(syms) == len(xml.findall("./components/comp")) == len(refs)
    from_sch = {}
    for net in xml.findall("./nets/net"):
        for t in net.findall("node"):
            alias = t.get("ref")
            key = (aliases.get(alias, alias), t.get("pin"))
            assert key not in from_sch
            from_sch[key] = net.get("name")
    assert set(from_sch) == set(expected)
    for key, name in expected.items():
        if groups[name] == 1:
            assert from_sch[key].startswith("unconnected-(") and from_sch[key].endswith(
                "-Pad" + key[1] + ")"
            ), key
        else:
            assert from_sch[key] == "/" + name, key
    assert collections.Counter(
        map(len, split_groups(from_sch).values())
    ) == collections.Counter(groups.values())
    # For every placed device, match both identities, symbol link and the full set of pads.
    mech = collections.Counter()
    actual = {}
    models = set()
    yards = {}
    for r, f in refs.items():
        symbol = syms[f.GetReference()]
        props = {n.get("name"): n.get("value", "") for n in symbol.findall("property")}
        assert f.GetPath().AsString().split("/")[-1] == symbol.findtext("tstamps")
        assert f.GetFPIDAsString() == symbol.findtext(
            "footprint"
        ) and f.GetValue() == symbol.findtext("value"), r
        assert (
            f.GetLayer() == pcb.F_Cu and not f.IsDNP() and f.IsExcludedFromPosFiles()
        ), r
        assert f.IsExcludedFromBOM() == (r in bare) == ("exclude_from_bom" in props), r
        assert f.GetFieldText("ModelRef") == props["ModelRef"] == r
        if r in ids:
            for field, col in [("MPN", "mpn"), ("CandidateCode", "code")]:
                assert f.GetFieldText(field) == props[field] == ids[r][col], (r, field)
            if r.startswith(("C", "R", "L")):
                value = (
                    ids[r]["rating"]
                    .split(" ±")[0]
                    .split(" 25 V")[0]
                    .split(" X5R")[0]
                    .split(" C0G")[0]
                    .split(" X7R")[0]
                )
                assert f.GetValue() == value.replace(" ", "").replace("×", "x"), r
        shapes = f.Models()
        assert shapes.size() == (r in ids), r
        if shapes.size():
            url = shapes[0].m_Filename
            assert (
                url
                == "${KIPRJMOD}/Shapes/" + f.GetFPIDAsString().split(":")[1] + ".step"
            ), r
            assert (folder / url.removeprefix("${KIPRJMOD}/")).is_file(), r
            models.add(url)
        for q in f.Pads():
            assert not any(q.IsOnLayer(l) for l in (pcb.F_Paste, pcb.B_Paste)), r
            if not q.GetNumber():
                assert not q.GetNetname(), r
                mech[r, q.GetAttribute()] += 1
                continue
            key = (r, q.GetNumber())
            assert key not in actual, key
            actual[key] = q.GetNetname()
        items = f.GraphicalItems()
        for j in range(items.size()):
            if items[j].GetLayer() == pcb.F_CrtYd:
                g = pcb.Cast_to_PCB_SHAPE(items[j])
                assert g.GetShape() == pcb.SHAPE_T_RECT and r not in yards
                a, b = g.GetStart(), g.GetEnd()
                yards[r] = (min(a.x, b.x), min(a.y, b.y), max(a.x, b.x), max(a.y, b.y))
    assert not diff(from_sch, actual), diff(from_sch, actual)
    assert len(models) == 20 and len(yards) == 54
    assert mech == {
        ("J1", pcb.PAD_ATTRIB_NPTH): 2,
        ("U4", pcb.PAD_ATTRIB_NPTH): 1,
        ("J2", pcb.PAD_ATTRIB_SMD): 2,
        ("SW2", pcb.PAD_ATTRIB_SMD): 2,
    }, mech
    a, b = ("U3", "10"), ("U3", "11")
    swapped = actual.copy()
    swapped[a], swapped[b] = actual[b], actual[a]
    assert diff(from_sch, swapped) == [a, b]
    assert diff(from_sch, {**actual, ("U4", "5"): "/0"}) == [("U4", "5")]
    assert diff(from_sch, {k: v for k, v in actual.items() if k != ("C6", "1")}) == [
        ("C6", "1")
    ]
    print(
        len(actual),
        "pads agree with model and schematic;",
        len(groups),
        "nets including",
        sum(i == 1 for i in groups.values()),
        "isolated pins",
    )
    print(
        "negative controls rejected: CC swap, extra sensor pin, missing bypass terminal"
    )
    print(len(models), "local body models; front-only; no paste, tracks, vias or zones")
    distances = []
    for r, s in itertools.combinations(yards, 2):
        x, y, u, v = yards[r]
        i, j, k, l = yards[s]
        distances.append((math.hypot(max(x - k, i - u, 0), max(y - l, j - v, 0)), r, s))
    gap, r, s = min(distances)
    assert gap > 0, (r, s)
    print(f"closest courtyard centerlines: {r}/{s} {gap / 1e6:g} mm")
    edges = board.Drawings()
    points = []
    radii = []
    for j in range(edges.size()):
        if edges[j].GetLayer() != pcb.Edge_Cuts:
            continue
        g = pcb.Cast_to_PCB_SHAPE(edges[j])
        assert g.GetShape() in (pcb.SHAPE_T_SEGMENT, pcb.SHAPE_T_ARC)
        if g.GetShape() == pcb.SHAPE_T_ARC:
            radii.append(g.GetRadius())
        points.extend((a.x, a.y) for a in [g.GetStart(), g.GetEnd()])
    assert (
        len(points) == 16
        and set(collections.Counter(points).values()) == {2}
        and radii == [1600000] * 4
    )
    X, Y = zip(*points)
    assert (max(X) - min(X), max(Y) - min(Y)) == (36000000, 40000000)
    assert (
        refs["J1"].GetOrientationDegrees() == 0
        and max(Y) - refs["J1"].GetPosition().y == 3150000
    )
    assert refs["SW2"].GetOrientationDegrees() == 180
    print("36 x 40 mm, four R1.6 corners; J1 faces the lower edge")
    return sum(n - 1 for n in groups.values())


def split_groups(map_by_terminal):
    result = collections.defaultdict(set)
    for k, n in map_by_terminal.items():
        result[n].add(k)
    return result


def check_rules(folder):
    def go(*args):
        subprocess.run(
            ["kicad-cli", *args], cwd=folder, check=True, stdout=subprocess.DEVNULL
        )

    def checks():
        go(
            "sch",
            "erc",
            "--format",
            "json",
            "--severity-all",
            "-o",
            "e.json",
            "Minimum.kicad_sch",
        )
        go(
            "pcb",
            "drc",
            "--format",
            "json",
            "--severity-all",
            "--all-track-errors",
            "--schematic-parity",
            "-o",
            "d.json",
            "Minimum.kicad_pcb",
        )
        return [json.loads((folder / f).read_text()) for f in ["e.json", "d.json"]]

    go(
        "sch",
        "export",
        "netlist",
        "--format",
        "kicadxml",
        "-o",
        "nets.xml",
        "Minimum.kicad_sch",
    )
    expected = verify(folder)

    def assess(e, d):
        assert not any(sheet["violations"] for sheet in e["sheets"]), e["sheets"]
        assert not d["violations"] and not d["schematic_parity"], (
            d["violations"],
            d["schematic_parity"],
        )
        assert len(d["unconnected_items"]) == expected
        assert all(
            z["type"] == "unconnected_items" and z["severity"] == "error"
            for z in d["unconnected_items"]
        )

    erc, drc = checks()
    assess(erc, drc)
    # Repeat with every default-ignored category enabled, in this disposable project only.
    project = folder / "Minimum.kicad_pro"
    cfg = json.loads(project.read_text())
    for section, report in [
        (cfg["board"]["design_settings"], drc),
        (cfg.setdefault("erc", {}), erc),
    ]:
        section.setdefault("rule_severities", {}).update(
            {e["key"]: "warning" for e in report["ignored_checks"]}
        )
    project.write_text(json.dumps(cfg))
    erc, drc = checks()
    assess(erc, drc)
    assert not erc["ignored_checks"] and not drc["ignored_checks"]
    print(
        "default and expanded checks: 0 ERC, 0 parity differences, 0 other DRC findings"
    )
    print(
        f"REVIEW ONLY: {expected} intentionally unrouted connections; no build or power."
    )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("assertions must be enabled")
    subprocess.run(
        ["sha256sum", "--check", "--strict", "--quiet", "-"],
        input="290e254e6f36a537139047ecd9edb559cf57c2c1152b8f7d668bd6f2b56e4940  SHA256SUMS\n",
        text=True,
        cwd=MODEL,
        check=True,
    )
    subprocess.run(
        ["sha256sum", "--check", "--strict", "--quiet", "SHA256SUMS", "inputs.sha256"],
        cwd=MODEL,
        check=True,
    )
    with tempfile.TemporaryDirectory(
        prefix="minimum45-", dir=os.environ.get("TMPDIR", Path.home() / ".cache")
    ) as temp:
        root = Path(temp)
        for f in [
            "Minimum.kicad_pro",
            "Minimum.kicad_sch",
            "Minimum.kicad_pcb",
            "Base45.kicad_sym",
            "sym-lib-table",
            "fp-lib-table",
        ]:
            shutil.copyfile(HERE / f, root / f)
        for d in ["Base45.pretty", "Shapes"]:
            shutil.copytree(HERE / d, root / d)
        check_rules(root)
