#!/usr/bin/python3
"""No writes into the candidate. CLI side effects go into a temporary copy."""

import collections
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew as p

from check_sheet import main as check_schematic

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "route-02"
MODEL = HERE.parents[2] / "bom/stage-2a/minimum-04"


def go(d, *args):
    subprocess.run(args, cwd=d, check=True, stdout=subprocess.DEVNULL)


def authenticate(d, want, other=()):
    assert hashlib.sha256((d / "SHA256SUMS").read_bytes()).hexdigest() == want
    go(d, "sha256sum", "-c", "--strict", "--quiet", "SHA256SUMS", *other)


def native(board, source):
    def point(v):
        return v.x, v.y

    def indexed(b):
        return {f.GetReference(): f for f in b.GetFootprints()}

    def edges(b):
        shapes = b.Drawings()
        data = []
        for i in range(shapes.size()):
            if shapes[i].GetLayer() != p.Edge_Cuts:
                continue
            s = p.Cast_to_PCB_SHAPE(shapes[i])
            assert s.GetShape() in (p.SHAPE_T_SEGMENT, p.SHAPE_T_ARC)
            data.append(
                (
                    point(s.GetStart()),
                    point(s.GetEnd()),
                    point(s.GetArcMid()) if s.GetShape() == p.SHAPE_T_ARC else (),
                )
            )
        assert len(data) == 8
        return sorted(data)

    old_edges = edges(source)

    # Same left edge and corner radii. Width extends by 10 mm to the right.
    def stretch(pt):
        return (pt[0] + (10000000 if pt[0] > 150000000 else 0), pt[1]) if pt else ()

    assert edges(board) == sorted(tuple(stretch(pt) for pt in seg) for seg in old_edges)
    assert board.GetCopperLayerCount() == 4
    assert all(
        board.GetArea(i).GetIslandRemovalMode() == p.ISLAND_REMOVAL_MODE_ALWAYS
        for i in (0, 1)
    )
    assert board.GetAreaCount() == 2 and {
        (
            board.GetArea(j).GetNetname(),
            board.GetArea(j).GetLayer(),
            board.GetArea(j).IsFilled(),
        )
        for j in range(2)
    } == {("/0", p.In1_Cu, True), ("/0", p.In2_Cu, True)}
    tracks = board.Tracks()
    kinds = collections.Counter()
    for j in range(tracks.size()):
        t = tracks[j]
        kinds[t.GetClass()] += 1
        if t.GetClass() == "PCB_VIA":
            v = p.Cast_to_PCB_VIA(t)
            assert (
                v.GetDrillValue() == 300000
                and v.GetWidth(p.F_Cu) == 600000
                and (v.TopLayer(), v.BottomLayer()) == (p.F_Cu, p.B_Cu)
            )
        else:
            assert t.GetLayer() in (p.F_Cu, p.B_Cu)
    assert kinds == {"PCB_VIA": 166, "PCB_TRACK": 813}
    new, old = indexed(board), indexed(source)
    assert set(old) <= set(new)
    assert len(new) == len(board.GetFootprints()) == 74 and len(old) == 53
    parts = list(csv.DictReader((MODEL / "parts.csv").read_text().splitlines()))
    assert len(parts) == 65 and len({q["ref"] for q in parts}) == 65
    for row in parts:
        f = new[row["ref"]]
        assert (
            f.GetFieldText("MPN") == row["mpn"]
            and f.GetFieldText("CandidateCode") == row["code"]
            and not f.IsExcludedFromBOM()
        )

    def land_signature(f):
        return sorted(
            (
                q.GetNumber(),
                q.GetShape(),
                q.GetAttribute(),
                point(q.GetSize()),
                point(q.GetDrillSize()),
                q.GetDrillShape(),
                q.GetLayerSet().FmtHex(),
            )
            for q in f.Pads()
        )

    assert {k for k, f in new.items() if f.IsExcludedFromBOM()} == {
        "P1",
        "P2",
        *(f"TP{i:02}" for i in range(1, 8)),
    }
    for k, f in new.items():
        assert f.GetLayer() == p.F_Cu and f.IsExcludedFromPosFiles() and not f.IsDNP()
        assert not any(
            q.IsOnLayer(p.F_Paste) or q.IsOnLayer(p.B_Paste) for q in f.Pads()
        )
        if k not in old or k == "J2":
            continue
        g = old[k]
        assert f.GetAttributes() == g.GetAttributes() and land_signature(
            f
        ) == land_signature(g), k
        if k not in {"P1", "P2", "C9"}:
            assert (
                point(f.GetPosition()) == point(g.GetPosition())
                and f.GetOrientationDegrees() == g.GetOrientationDegrees()
            ), k
    j = new["J2"]
    assert (
        j.GetOrientationDegrees() == 0 and j.GetFPIDAsString() == "Trial65:JST_AUH_03"
    )
    assert sorted(
        (a.GetNumber(), point(a.GetPosition() - j.GetPosition()), point(a.GetSize()))
        for a in j.Pads()
    ) == sorted(
        [("", (-1650000, s * 2950000), (1450000, 650000)) for s in [-1, 1]]
        + [
            (str(i + 1), (2150000, (i - 1) * 1500000), (1050000, 600000))
            for i in range(3)
        ]
    )
    for name, total, dx, w, h in [
        ("U8", 14, 1500000, 1050000, 300000),
        ("U10", 14, 1500000, 1050000, 300000),
        ("U9", 8, 1550000, 850000, 300000),
        ("U7", 8, 950000, 500000, 250000),
    ]:
        f = new[name]
        assert f.GetOrientationDegrees() == 0
        for pad in f.Pads():
            i = int(pad.GetNumber()) - 1
            if i == total:
                assert (
                    name == "U7"
                    and point(pad.GetSize()) == (900000, 1600000)
                    and point(pad.GetPosition() - f.GetPosition()) == (0, 0)
                )
                continue
            assert point(pad.GetSize()) == (w, h)
            assert point(pad.GetPosition() - f.GetPosition()) == (
                -dx if i < total // 2 else dx,
                (min(i, total - 1 - i) - (total // 2 - 1) / 2) * 500000,
            )
    assert (
        point(new["C9"].GetPosition()) == (159950000, 97835000)
        and new["C9"].GetOrientationDegrees() == 90
    )
    assert point(j.GetPosition()) == (135250000, 89150000)
    print(
        "65 parts + 9 contacts; 46 x 40 mm; 813 segments, 166 vias, 2 ground planes; no paste or placement output"
    )


def checks(d, extra=()):
    go(
        d,
        "kicad-cli",
        "sch",
        "erc",
        "--severity-all",
        "--exit-code-violations",
        "--format",
        "json",
        "-o",
        "e.json",
        "Minimum.kicad_sch",
    )
    go(
        d,
        "kicad-cli",
        "pcb",
        "drc",
        "--all-track-errors",
        "--severity-all",
        "--schematic-parity",
        "--exit-code-violations",
        *extra,
        "--format",
        "json",
        "-o",
        "d.json",
        "Minimum.kicad_pcb",
    )
    e, b = [json.loads((d / i).read_text()) for i in ("e.json", "d.json")]
    assert not any(s["violations"] for s in e["sheets"])
    assert not any(
        b[k] for k in ["violations", "schematic_parity", "unconnected_items"]
    )
    return e, b


def plot(d, out):
    out.mkdir()
    go(
        d,
        "kicad-cli",
        "sch",
        "export",
        "netlist",
        "--format",
        "kicadxml",
        "-o",
        str(out / "nets.xml"),
        "Minimum.kicad_sch",
    )
    go(
        d,
        "kicad-cli",
        "pcb",
        "export",
        "svg",
        "-l",
        "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask",
        "--mode-multi",
        "--page-size-mode",
        "2",
        "--exclude-drawing-sheet",
        "-o",
        str(out),
        "Minimum.kicad_pcb",
    )
    go(
        d,
        "kicad-cli",
        "pcb",
        "export",
        "ipc2581",
        "-o",
        str(out / "copper.xml"),
        "Minimum.kicad_pcb",
    )


def main():
    if not __debug__:
        sys.exit("enable assertions")
    check_schematic()
    authenticate(
        BASE, "1c38b91df65578c3957ba4ec2a429a8cef41709eb4b0746ee5791abe77065b67"
    )
    authenticate(
        MODEL,
        "c5833942718f05a08ed16920be02d534c56513bbde6b2388ab3b7a7d3a691298",
        ["inputs.sha256"],
    )
    authenticate(
        MODEL.parent / "minimum-01",
        "9873bb7475fb1a08a4d081623a97f730b1d5113c24b4d376222b44017e226a45",
    )
    go(HERE, "sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS")
    assert (BASE / "Minimum.kicad_pro").read_bytes() == (
        HERE / "Minimum.kicad_pro"
    ).read_bytes()
    assert not (HERE / "Minimum.kicad_dru").exists()
    with tempfile.TemporaryDirectory(
        dir=os.environ.get("TMPDIR", Path.home() / ".cache"), prefix="route03-"
    ) as tmp:
        root = Path(tmp)
        d = root / "review"
        d.mkdir()
        for name in [
            "Minimum.kicad_pro",
            "Minimum.kicad_sch",
            "Minimum.kicad_pcb",
            "Trial65.kicad_sym",
            "sym-lib-table",
            "fp-lib-table",
        ]:
            shutil.copyfile(HERE / name, d / name)
        for name in ["Trial65.pretty", "Shapes"]:
            shutil.copytree(HERE / name, d / name)
        shutil.copyfile(BASE / "Minimum.kicad_pcb", root / "control.kicad_pcb")
        native(
            p.LoadBoard(str(d / "Minimum.kicad_pcb")),
            p.LoadBoard(str(root / "control.kicad_pcb")),
        )
        e, b = checks(d)
        plot(d, root / "original")
        cfg = json.loads((d / "Minimum.kicad_pro").read_text())
        for cfg_part, rep in [
            (cfg["board"]["design_settings"], b),
            (cfg.setdefault("erc", {}), e),
        ]:
            cfg_part.setdefault("rule_severities", {}).update(
                {z["key"]: "warning" for z in rep["ignored_checks"]}
            )
        (d / "Minimum.kicad_pro").write_text(json.dumps(cfg))
        for extra in [(), ("--refill-zones", "--save-board"), ()]:
            e, b = checks(d, extra)
            assert not e["ignored_checks"] and not b["ignored_checks"]
        plot(d, root / "refill")
        print(
            "saved, expanded, refilled and reopened: 0 ERC, DRC, opens or parity findings",
            flush=True,
        )
        uv = [
            "uv",
            "run",
            "--offline",
            "--no-project",
            "--with",
            "shapely==2.2.0",
            "python",
            "-B",
        ]
        subprocess.run(
            [
                *uv,
                str(HERE / "check_films.py"),
                str(root / "original"),
                str(MODEL),
                "--refill",
                str(root / "refill"),
            ],
            cwd=root,
            check=True,
        )
        assert (root / "original/measurements.json").read_bytes() == (
            HERE / "measurements.json"
        ).read_bytes()
        subprocess.run(
            [*uv, str(HERE / "via_faults.py"), str(root / "original")],
            cwd=root,
            check=True,
        )
        subprocess.run(
            [*uv, str(HERE / "controls.py"), str(root / "original"), str(MODEL)],
            cwd=root,
            check=True,
        )
    go(HERE, "sha256sum", "--strict", "--quiet", "-c", "SHA256SUMS")
    print(
        "ROUTING STUDY ONLY. Safety controls above reproduce failures. Do not build or power."
    )


if __name__ == "__main__":
    main()
