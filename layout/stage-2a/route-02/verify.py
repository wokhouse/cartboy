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

from delta import compare

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "route-01-labels"
MODEL = HERE.parents[2] / "bom/stage-2a/minimum-03"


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

    assert edges(board) == edges(source) and board.GetCopperLayerCount() == 4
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
    assert kinds == {"PCB_VIA": 115, "PCB_TRACK": 523}
    new, old = indexed(board), indexed(source)
    compare(source, board)
    assert len(new) == len(board.GetFootprints()) == 53 and len(old) == 54
    parts = list(csv.DictReader((MODEL / "parts.csv").read_text().splitlines()))
    assert len(parts) == 44 and len({q["ref"] for q in parts}) == 44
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

    for k, f in new.items():
        g = old[k]
        assert (
            f.GetValue() == g.GetValue()
            and f.GetFPIDAsString() == g.GetFPIDAsString()
            and f.GetPath().AsString() == g.GetPath().AsString()
        ), k
        assert (
            f.GetLayer() == p.F_Cu
            and f.IsExcludedFromPosFiles()
            and not f.IsDNP()
            and f.GetAttributes() == g.GetAttributes()
        )
        assert not any(
            q.IsOnLayer(p.F_Paste) or q.IsOnLayer(p.B_Paste) for q in f.Pads()
        )
        assert land_signature(f) == land_signature(g), k
        delta = point(f.GetPosition() - g.GetPosition())
        turn = (f.GetOrientationDegrees() - g.GetOrientationDegrees()) % 360
        assert delta == (0, 0) and turn == 0, k
        for q, b in zip(f.Pads(), g.Pads(), strict=True):
            assert q.GetNumber() == b.GetNumber() and point(q.GetPosition()) == point(
                b.GetPosition()
            )
    print("44 parts + 9 bare contacts; unchanged outline and surviving links")
    print(
        "523 segments; 115 through vias; 2 filled ground planes; no paste or machine placement"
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
    authenticate(
        BASE, "311d6bdb8a8f5226dfa1cf3e4bc2880029375d6a7d0fc080f09b86f021982e38"
    )
    authenticate(
        MODEL,
        "200f361a1a615e8ee061d3ebcee5af892be60d28126bd5f2769d195c1cf3c9f9",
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
        dir=os.environ.get("TMPDIR", Path.home() / ".cache"), prefix="route02-"
    ) as tmp:
        root = Path(tmp)
        d = root / "review"
        d.mkdir()
        for name in [
            "Minimum.kicad_pro",
            "Minimum.kicad_sch",
            "Minimum.kicad_pcb",
            "Base45.kicad_sym",
            "sym-lib-table",
            "fp-lib-table",
        ]:
            shutil.copyfile(HERE / name, d / name)
        for name in ["Base45.pretty", "Shapes"]:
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
