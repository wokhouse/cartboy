"""Process-local KiCad MCP tool. Create in an empty scratch directory only."""

import asyncio
import csv
import hashlib
import json
import shutil
import sys
import uuid
from collections import Counter
from pathlib import Path

import pcbnew as k
from change import routing
from kicad_mcp.server import mcp, sch_edit

HERE = Path(__file__).resolve().parent
BASE = Path(sys.argv[1]).resolve()
MPN = "HC-FPC-0.5-30P-FH20"
LIB = "HC_FPC_0.5_30P_FH20"
TITLE = "HC / 30P"
NOTE = "ER-TFT1.54-3. Bottom contacts. Check uncut tail, stop and exposed face before assembly."
PROP = {
    "Value": TITLE,
    "MPN": MPN,
    "CandidateCode": "C19273934",
    "Footprint": "Pocket:" + LIB,
    "Datasheet": "https://jlcpcb.com/partdetail/C19273934",
    "Purpose": NOTE,
    "Description": NOTE,
    "Release": "2c.10 | J2 REVIEW ONLY",
}


def uid(tag):
    return k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, "Pocket/10/" + str(tag))))


def pt(x, y):
    return k.VECTOR2I(round((100 + x) * 1e6), round((35 + y) * 1e6))


def ix(x, y):
    return k.VECTOR2I(round(x * 1e6), round(y * 1e6))


def replace(f):
    assert f.GetFieldText("CandidateCode") == "C506793"
    f.SetPosition(pt(17.25, 18.935))  # nominal stop of inserted tip, not pick origin
    f.SetFPIDAsString("Pocket:" + LIB)
    f.SetLibDescription(NOTE)
    f.SetKeywords("FPC 30 0.5 bottom contact Hong Cheng trial")
    for n, v in {**PROP, "KiLib_Generator": "Pocket / HC Rev A trial"}.items():
        if n != "Footprint":
            f.GetField(n).SetText(v)
    f.Models()[0].m_Filename = "${KIPRJMOD}/Shapes/HC30_envelope.step"
    for pad in f.Pads():
        n = pad.GetNumber()
        if n == "MP":
            pad.SetPosition(
                pt(8.30 if pad.GetPosition().x < 117250000 else 26.2, 19.435)
            )
            pad.SetSize(ix(2, 1.7))
        else:
            pad.SetPosition(pt(24.5 - 0.50 * (int(n) - 1), 16.835))
            pad.SetSize(ix(0.32, 1.50))
        pad.SetLocalSolderPasteMargin(None)
        pad.SetLocalSolderPasteMarginRatio(None)
    graphics = f.GraphicalItems()
    obsolete = [
        graphics[i]
        for i in range(graphics.size())
        if graphics[i].Type() == k.PCB_SHAPE_T
    ]
    for e in obsolete:
        f.Delete(e)

    def line(layer, a, c, width=0.10, rect=False):
        p = k.PCB_SHAPE(f, k.SHAPE_T_RECT if rect else k.SHAPE_T_SEGMENT)
        p.SetLayer(layer)
        p.SetWidth(round(width * 1e6))
        p.SetStart(pt(*a))
        p.SetEnd(pt(*c))
        p.SetUuid(uid((layer, a, c)))
        f.Add(p)

    line(k.B_CrtYd, (6.90, 15.585), (27.60, 22.935), 0.05, True)
    line(k.B_Fab, (7.55, 17.285), (26.95, 22.435), 0.10, True)
    line(k.B_Fab, (7.55, 21.635), (26.95, 21.635))
    for layer in (k.B_Fab, k.B_SilkS):
        line(layer, (24.12, 15.71), (24.88, 15.71), 0.12)
        line(layer, (24.88, 15.71), (24.5, 15.31), 0.12)
        line(layer, (24.5, 15.31), (24.12, 15.71), 0.12)
    for x in (7.44, 27.06):
        line(k.B_SilkS, (x, 17.17), (x + (1.8 if x < 10 else -1.8), 17.17), 0.12)
        line(k.B_SilkS, (x, 17.17), (x, 18.24), 0.12)
        line(k.B_SilkS, (x, 20.63), (x, 22.55), 0.12)
    line(k.B_SilkS, (7.44, 22.55), (27.06, 22.55), 0.12)
    # Save in standard front orientation. Do not embed board-only nets and groups.
    copy = k.FOOTPRINT(f)
    for field in copy.GetFields():
        field.SetUuid(uid(("library", field.GetName())))
    copy.SetReference("REF**")
    copy.SetValue(LIB)
    copy.Flip(copy.GetPosition(), k.FLIP_DIRECTION_LEFT_RIGHT)
    copy.SetOrientationDegrees(0.0)
    copy.SetPosition(ix(0, 0))
    for p in copy.Pads():
        p.SetNetCode(0)
        p.SetPinFunction("")
        p.SetPinType("")
    k.PCB_IO_KICAD_SEXPR().FootprintSave(str(Path("Pocket.pretty").resolve()), copy)


def legs(items):
    from itertools import pairwise

    for n, z, w, ps in items:
        ps = [[round(u, 6) for u in p] for p in ps]
        if z == 4:
            yield (n, z, w, tuple(ps[0]), ())
        else:
            for a, c in pairwise(ps):
                if a != c:
                    yield (n, z, w, tuple(a), tuple(c))


def copper(b, before, after):
    layers = [k.F_Cu, k.B_Cu, k.In2_Cu, k.In1_Cu]
    nets = {str(n).split("/")[-1]: v.GetNetCode() for n, v in b.GetNetsByName().items()}
    raw = b.Tracks()
    drops = []
    want = Counter(legs(after))
    src = Counter(legs(before))
    for j in range(raw.size()):
        item = raw[j]
        z = 4 if item.Type() == k.PCB_VIA_T else layers.index(item.GetLayer())

        def pos(v):
            return tuple(round(a - b, 6) for a, b in zip(k.ToMM(v), (100, 35)))

        key = (
            item.GetNetname().split("/")[-1],
            z,
            0.6 if z == 4 else round(k.ToMM(item.GetWidth()), 6),
            pos(item.GetStart()),
            () if z == 4 else pos(item.GetEnd()),
        )
        src[key] -= 1
        if want[key]:
            want[key] -= 1
        else:
            drops.append(item)
    assert not any(src.values())
    for t in drops:
        b.Delete(t)
    for key in want.elements():
        name, z, w, a, c = key
        if z == 4:
            t = k.PCB_VIA(b)
            t.SetViaType(k.VIATYPE_THROUGH)
            t.SetLayerPair(k.F_Cu, k.B_Cu)
            t.SetPosition(pt(*a))
            t.SetDrill(300000)
        else:
            t = k.PCB_TRACK(b)
            t.SetLayer(layers[z])
            t.SetStart(pt(*a))
            t.SetEnd(pt(*c))
        t.SetUuid(uid(key))
        t.SetWidth(round(w * 1e6))
        t.SetNetCode(nets[name])
        b.Add(t)


@mcp.tool()
def pocket_join() -> dict:
    """Try the HC connector without changing the outline, slot or circuit."""
    if any(Path.cwd().iterdir()):
        raise FileExistsError("use empty scratch workspace")
    src = BASE / "Pocket.kicad_pcb"
    if (
        hashlib.sha256(src.read_bytes()).hexdigest()
        != "74bd2d942d438a5a78c7cf0e17e1469a4a099fbc93b5738f448009b235a6b0a2"
    ):
        raise ValueError("board digest")
    for p in BASE.iterdir():
        if p.name in (
            "Shapes",
            "Button_Switch_SMD.pretty",
            "Trial65.pretty",
            "Pocket.pretty",
        ):
            shutil.copytree(
                p, p.name, ignore=shutil.ignore_patterns("FH12_30_trial.step")
            )
        elif p.suffix in (
            ".kicad_sch",
            ".kicad_sym",
            ".kicad_pro",
            ".kicad_dru",
        ) or p.name in ("pins.csv", "sym-lib-table", "fp-lib-table"):
            shutil.copy2(p, p.name)
    shutil.copy2(HERE / "HC30_envelope.step", "Shapes")
    sch = Path("Media.kicad_sch").resolve()
    sch_edit.sch_set_properties(
        sch,
        [{"ref": "J2", "properties": PROP}],
        backup=False,
        expected_revision=sch_edit.paths.file_revision(sch)["sha256"],
    )
    path, tree = sch_edit._load(sch)
    sx = sch_edit.sexpr
    revision = sx.get_first(sx.get_first(tree, "title_block"), "rev")
    assert revision[1] == "2c.01"
    revision[1] = sx.Quoted("2c.10")
    sch_edit._save(
        path,
        tree,
        backup=False,
        dry_run=False,
        expected_revision=sch_edit.paths.file_revision(path)["sha256"],
    )
    with (BASE / "parts.csv").open() as h:
        parts = list(csv.DictReader(h))
    (j,) = [r for r in parts if r["ref"] == "J2"]
    j.update(
        value=TITLE,
        mpn=MPN,
        code=PROP["CandidateCode"],
        maker="Hong Cheng",
        footprint=PROP["Footprint"],
        purpose=NOTE,
    )
    with Path("parts.csv").open("w") as h:
        t = csv.DictWriter(h, fieldnames=list(parts[0]), lineterminator="\n")
        t.writeheader()
        t.writerows(parts)
    plan = json.loads((BASE / "copper.json").read_text())
    plan["revision"] = "2c.10"
    plan["moves"]["J2"] = [0, 1.385]
    b = k.LoadBoard(str(src))
    replace(b.FindFootprintByReference("J2"))
    drawing = b.Drawings()
    for i in range(drawing.size()):
        if drawing[i].Type() == k.PCB_TEXT_T:
            item = k.Cast_to_PCB_TEXT(drawing[i])
            s = item.GetText()
            if "2c.09" in s:
                item.SetText(s.replace("2c.09", "2c.10"))
            if s == "02":
                item.SetPosition(pt(17.25, 18.935))
    old = plan["paths"]
    plan["paths"] = routing(old)
    copper(b, old, plan["paths"])
    Path("copper.json").write_text(json.dumps(plan, separators=(",", ":")) + "\n")
    title = b.GetTitleBlock()
    title.SetRevision(plan["revision"])
    title.SetTitle("Pocket / J2 trial / unverified flex")
    b.SetTitleBlock(title)
    b.BuildConnectivity()
    if not k.SaveBoard(str(Path("Pocket.kicad_pcb").absolute()), b, True):
        raise OSError("native save")
    return {"ok": True, "revision": plan["revision"]}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("normal Python required")
    result = asyncio.run(mcp.call_tool("pocket_join", {}))
    assert result.structured_content["ok"]
    print(result.structured_content)
