"""Gauge the actual Gerber arcs against the four 3.40 mm drill hits, not just the CAD dimensions."""

import json
import math
import re
import sys
from pathlib import Path

from films import read_plot
from shapely import LineString, box, union_all

assert __debug__
previous = Path(sys.argv[1])
load = lambda p: json.loads(Path(p).read_text())


def proof():
    a = load("scan.json")
    b = load(previous / "scan.json")
    for k in ("parts", "vias", "stock"):
        assert a[k] == b[k]
    assert sorted(a["legend"]) == sorted(
        [
            [face, text.replace("2C.13", "2C.14"), *rest]
            for face, text, *rest in b["legend"]
        ]
    )
    for f in (
        "included.csv",
        "positions.csv",
        "pins.csv",
        "parts.csv",
        "models.csv",
        "Pocket.kicad_dru",
        "Pocket.kicad_pro",
        "fp-lib-table",
    ):
        assert Path(f).read_bytes() == (previous / f).read_bytes(), f
    for f in Path().glob("*.kicad_sch"):
        assert f.read_bytes() == (previous / f).read_bytes()
    for f in ["test.json", "saved.json"]:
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

    def commands(path):
        return [
            s.replace(",2c.14*%", ",2c.13*%") if s.startswith("%TF.ProjectId,") else s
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

    protected = [
        f
        for f in Path("films").iterdir()
        if any(k in f.name for k in ["Mask", "Paste", "B_Silkscreen"])
    ] + list(Path("drills").iterdir())
    assert len(protected) == 7
    for f in protected:
        assert commands(f) == commands(previous / f), f
    d = load("copper.json")
    old = load(previous / "copper.json")
    assert d.pop("revision") == "2c.14" and old.pop("revision") == "2c.13"
    paths = d.pop("paths")
    baseline = old.pop("paths")
    assert d == old and len(paths) == len(baseline)
    assert [i for i, (p, q) in enumerate(zip(baseline, paths)) if p != q] == [964]
    n, z, w, t = paths[964]
    assert [n, z, w] == baseline[964][:3] == ["SYS_3V3", 2, 0.16]
    assert t[:2] == baseline[964][3][:2] and t[9:] == baseline[964][3][4:]
    # The trim-only counterexample: calculate the pre- and post-adjustment margins.
    outline = box(2.75, 2.75, 31.75, 53.75).buffer(2.75, quad_segs=1024)

    def clearance(path):
        return round(LineString(path).distance(outline.boundary) - w / 2, 6)

    ctrl = clearance(baseline[964][3][1:5])
    fixed = clearance(t[1:10])
    assert ctrl < 0.50 <= fixed
    np = Path("drills/Pocket-NPTH.drl").read_text()
    (tool,) = re.findall(r"^(T\d+)C3\.400$", np, re.MULTILINE)
    hits = re.findall(
        r"X([0-9.]+)Y-([0-9.]+)", np.split("\n" + tool + "\n")[1].split("M30")[0]
    )
    holes = {(round(float(x) * 1e6), -round(float(y) * 1e6)) for x, y in hits}
    assert len(hits) == len(holes) == 4
    profile = Path("films/Pocket-Edge_Cuts.gm1").read_text()
    assert "%FSLAX46Y46*%" in profile and "%MOMM*%" in profile
    centers = {}
    arc = False
    pos = None
    for cmd in profile.split("D10*\n", 1)[1].splitlines():
        if cmd == "G02*":
            arc = True
            continue
        if not cmd.startswith("X"):
            continue
        x, y, i, j = re.fullmatch(
            r"X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0[12]\*", cmd
        ).groups()
        end = (int(x), int(y))
        if arc:
            assert pos is not None
            c = pos[0] + int(i), pos[1] + int(j)
            radius = math.dist(c, pos)
            assert radius == math.dist(c, end)
            if radius != 900000:
                assert (
                    radius == 2750000
                    and (pos[0] - c[0]) * (end[0] - c[0])
                    + (pos[1] - c[1]) * (end[1] - c[1])
                    == 0
                )
                centers[c] = radius
        pos = end
        arc = False
    assert set(centers) == holes
    data = {}
    for r in ["H1", "H2", "H3", "H4"]:
        x, y = a["parts"][r]["xy"]
        p = round((100 + x) * 1e6), -round((35 + y) * 1e6)
        assert p in holes and centers[p] == 2750000
        data[r] = {
            "x": x,
            "y": y,
            "radius": centers[p] / 1e6,
            "drill": 3.4,
            "center_delta_um": 0,
            "nominal_web": round(centers[p] / 1e6 - 1.7, 6),
        }
    # Every plotted copper layer including pours. Also check the fixed U1/L1 layout departure.
    edge = {}
    ground = None
    for layer in ["F", "B", "In1", "In2"]:
        metal = union_all(read_plot(Path("svg") / ("Pocket-" + layer + "_Cu.svg"))[0])
        assert outline.contains(metal)
        edge[layer] = round(outline.boundary.distance(metal), 6)
        assert edge[layer] >= 0.4998, edge
        if layer == "In1":
            ground = metal
    flags = []
    for pad in a["parts"]["L1"]["pads"]:
        x, y, w, h = pad[2:6]
        flags.append(
            round(
                ground.intersection(
                    box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                ).area,
                5,
            )
        )
    assert len(flags) == 2 and min(flags) > 0
    contacts = sum(
        1
        for n, l, w, p, q in load("native.json")["tracks"]
        if n == "CORE_LX"
        and l == 0
        and ground.intersects(LineString([p, q]).buffer(w / 2))
    )
    result = {
        "centers": data,
        "outer_copper_mm": edge,
        "H1_trace_mm": {"unmodified": ctrl, "corrected": fixed},
        "In1_under_L1_mm2": flags,
        "LX_segments_over_In1": contacts,
    }
    print(result)
    Path("corners.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    proof()
