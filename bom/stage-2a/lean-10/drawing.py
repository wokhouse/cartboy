"""Local KiCad MCP tool: derive a new single-sheet review schematic in fresh scratch."""

import asyncio
import csv
import hashlib
import os
import shutil
import sys
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from kicad_mcp import sch_edit, server
from kicad_mcp import sexpr as x

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / "layout/stage-2a/lean-08"
BASENAME = "Minimum.kicad_sch"
DIGEST = "dca9e84f57ac85be080f9c02bec45b9936d63c88a77f46f41d714bb8d6e5e81d"
Q = x.Quoted
one, many = x.get_first, x.get_all


def uid(key):
    return Q(str(uuid5(NAMESPACE_URL, "gameyboy-cart/2a/lean-10/" + key)))


def fields(symbol):
    return {p[1]: p for p in many(symbol, "property")}


def coords(node):
    return [D(v) for v in one(node, "at")[1:3]]


def clone_array(source, anchor):
    # Generic four-isolated-pair drawing (1:8 .. 4:5). Use the YC convex land pattern, not TC.
    array = x.clone(source)
    dx, dy = [a - b for a, b in zip(coords(anchor), coords(array), strict=True)]
    for item in [array, *many(array, "property")]:
        a, b = coords(item)
        one(item, "at")[1:3] = [str(a + dx), str(b + dy)]
    one(array, "uuid")[1] = uid("RN11")
    for pin in many(array, "pin"):
        one(pin, "uuid")[1] = uid("RN11." + pin[1])
    inst = one(one(one(array, "instances"), "project"), "path")
    one(inst, "reference")[1] = Q("RN11")
    for key in ("Reference", "ModelRef"):
        fields(array)[key][2] = Q("RN11")
    return array


@server.mcp.tool(name="lean10_capture")
def capture(folder: str) -> dict:
    """Operate on a new copy only. Keep 08E pins and graphics as the geometry source."""
    if not __debug__:
        raise RuntimeError("assertions required")
    dest = Path(folder).resolve()
    if not dest.is_relative_to(Path(os.environ["TMPDIR"]).resolve()) or dest.exists():
        raise ValueError("use an unused directory below TMPDIR")
    with (HERE / "parts.csv").open(newline="") as f:
        rows = list(csv.DictReader(f, strict=True))
    parts = {r["ref"]: r for r in rows}
    assert len(parts) == len(rows) == 58
    pads = dict(
        zip(
            ["P1", "P2", *[f"TP0{i}" for i in range(1, 8)]],
            ["lead", "rsock", "0", "v33", "dio", "clk", "reset", "tx", "rx"],
            strict=True,
        )
    )
    signals = {k: r["pins_by_number"].split() for k, r in parts.items()} | {
        k: [v] for k, v in pads.items()
    }
    counts = Counter(a for nets in signals.values() for a in nets)
    assert all(c > 1 or n == "pg" or n.startswith("nc") for n, c in counts.items())
    assert hashlib.sha256((SOURCE / BASENAME).read_bytes()).hexdigest() == DIGEST
    dest.mkdir(parents=True)
    for name in (BASENAME, "Minimum.kicad_pro"):
        shutil.copyfile(SOURCE / name, dest / name)
    for name in ("sym-lib-table", "fp-lib-table"):
        shutil.copyfile(
            HERE.parents[2] / "schematic/stage-2a/lean-10" / name, dest / name
        )
    path, tree = sch_edit._load(str(dest / BASENAME))
    revision = sch_edit.paths.file_revision(path)["sha256"]
    assert revision == DIGEST
    title = one(tree, "title_block")
    one(title, "title")[1] = Q("Lean 10    /    58 sites    /    electrical review")
    one(title, "rev")[1] = Q("2a.10")
    one(tree, "uuid")[1] = uid("sheet")
    notes = many(tree, "text")
    notes[0][1] = Q(
        "GAMEYBOY  /  2a     +     10       •       58 fitted parts     /     electrical review"
    )
    notes[1][1] = Q(
        "Hold   /   no PCB, build or power.    0 = board return.    P2 returns only through R32.    TP05 retains external reset.    C8 omitted for this trial."
    )
    for key, xx, yy, msg in [
        ("cc", 18, 89.5, "RN11   /   separate outer pairs, center pairs parked"),
        ("reset", 260, 150, "PC3 reset    /    check option bits, noise and restart"),
        ("out", 340, 123, "C2   /   22 µF nominal, verify at least 10 µF under bias"),
        ("preset", 421, 88, "Low: both inputs float. Mid: one sinks. High: both sink."),
        ("off", 421, 95, "Never drive a or b high. A preset is not an off state."),
        ("sense", 421, 129, "sense_n reports switch permission, not load current."),
        ("sense2", 421, 136, "Check lead_s and sh_s after each accepted request."),
        ("hold", 421, 147, "Hold: startup and stability at all three levels."),
    ]:
        n = x.clone(notes[-1])
        n[1] = Q(msg)
        one(n, "at")[1:3] = [str(xx), str(yy)]
        one(n, "uuid")[1] = uid(key)
        one(one(one(n, "effects"), "font"), "size")[1:3] = ["1.12", "1.12"]
        tree.append(n)
    syms = {fields(q)["Reference"][2]: q for q in many(tree, "symbol")}
    syms["RN11"] = clone_array(syms["RN9"], syms["R9"])
    lib = one(tree, "lib_symbols")
    defs = {q[1]: q for q in many(lib, "symbol")}
    assert set(syms) - signals.keys() == {
        "R2",
        "R3",
        "C8",
        "C3",
        "R9",
        "R10",
        "U2",
        "C5",
    }
    x.remove_child(lib, defs["Trial65:DCT0008A"])
    w0 = one(tree, "wire")
    nc0 = one(tree, "no_connect")
    label0 = {one(q, "at")[3]: q for q in many(tree, "label")}
    # Rebuild every one-pin stub from the embedded pin coordinates. No old labels survive.
    tree[:] = [
        v
        for v in tree
        if not isinstance(v, list)
        or v[0] not in ("symbol", "no_connect", "wire", "label")
    ]
    values = {"RN11": "4x5.1k", "R1": "6.65kΩ", "C2": "22µF"}
    patterns = {
        "RN11": "Resistor_SMD:R_Array_Convex_4x0603",
        "C2": "Capacitor_SMD:C_1210_3225Metric",
    }
    for ref, nets in signals.items():
        symbol = syms[ref]
        props = fields(symbol)
        inst = one(one(one(symbol, "instances"), "project"), "path")
        inst[1] = Q("/" + uid("sheet"))
        assert one(inst, "reference")[1] == ref
        props["Status"][2] = Q("10  |  REVIEW ONLY")
        if ref in parts:
            for field, col in [
                ("Purpose", "purpose"),
                ("MPN", "mpn"),
                ("CandidateCode", "code"),
            ]:
                props[field][2] = Q(parts[ref][col])
        if ref in values:
            props["Value"][2] = Q(values[ref])
        if ref in patterns:
            props["Footprint"][2] = Q(patterns[ref])
        cx, cy = coords(symbol)
        assert D(one(symbol, "at")[3]) == 0
        definition = defs[one(symbol, "lib_id")[1]]
        pins = [p for sub in many(definition, "symbol") for p in many(sub, "pin")]
        assert len(nets) == len(pins)
        for p in pins:
            no = x.get_value(p, "number")
            key = ref + "." + no
            signal = nets["ABCD".index(no) if ref == "SW1" else int(no) - 1]
            px, py = coords(p)
            a, b = cx + px, cy - py
            if counts[signal] == 1:
                nc = x.clone(nc0)
                one(nc, "at")[1:3] = [str(a), str(b)]
                one(nc, "uuid")[1] = uid("nc." + key)
                tree.append(nc)
                continue
            side = one(p, "at")[3]
            assert side in ("0", "180")
            end = a + D("5.08") * (1 if side == "180" else -1)
            wire = x.clone(w0)
            v, w = many(one(wire, "pts"), "xy")
            v[1:3] = [str(a), str(b)]
            w[1:3] = [str(end), str(b)]
            one(wire, "uuid")[1] = uid("stub." + key)
            label = x.clone(label0["0" if side == "180" else "180"])
            label[1] = Q(signal)
            one(label, "at")[1:3] = [str(end), str(b)]
            one(label, "uuid")[1] = uid("net." + key)
            tree.extend([wire, label])
        tree.append(symbol)
    result = sch_edit._save(
        path, tree, backup=False, dry_run=False, expected_revision=revision
    )
    assert result["would_write"] and not result["dry_run"]
    _, reopened = sch_edit._load(path)
    assert len(many(reopened, "symbol")) == len(signals)
    return {"path": str(path), "symbols": len(signals), "terminals": counts.total()}


if __name__ == "__main__":
    result = asyncio.run(
        server.mcp.call_tool("lean10_capture", {"folder": sys.argv[1]})
    )
    print(result.structured_content)
