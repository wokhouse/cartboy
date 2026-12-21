"""Reopen the actual native document, not the routing search state."""

import csv
import json
import math
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path

import pcbnew as k
from extract import mm, read_part

if not __debug__:
    raise SystemExit("requires normal Python")


def key(plan):
    for n, z, w, ps in plan["paths"]:
        if z == 4:
            yield n, z, w, tuple(round(v, 6) for v in ps[0]), ()
        else:
            for a, b in pairwise(ps):
                if a != b:
                    yield (
                        n,
                        z,
                        w,
                        tuple(round(v, 6) for v in a),
                        tuple(round(v, 6) for v in b),
                    )


def main():
    root = Path(sys.argv[1])
    ref = json.loads((root / "readback.json").read_text())
    cfg = json.loads(Path("copper.json").read_text())
    b = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
    assert (
        b.GetCopperLayerCount() == 4
        and b.GetTitleBlock().GetRevision() == cfg["revision"]
    )
    assert len(b.Groups()) == 26 and not b.GroupsSanityCheck(False)
    parts = {f.GetReference(): read_part(f) for f in b.GetFootprints()}
    assert len(parts) == 135 and parts.keys() == ref["sites"].keys()
    for r, t in parts.items():
        prev = ref["sites"][r]
        dx, dy = cfg["moves"].get(r, (0, 0))
        for field in (
            "ref",
            "group",
            "subgroup",
            "face",
            "fit",
            "model",
            "holes",
        ):
            assert t[field] == prev[field], (r, field)
        angle = cfg["turns"].get(r, prev["deg"])
        assert t["deg"] == angle
        assert math.dist(t["xy"], [prev["xy"][0] + dx, prev["xy"][1] + dy]) < 1e-6

        def signatures(site, x, y):
            return Counter(
                (
                    p["id"],
                    p["pin"],
                    p["net"],
                    p["faces"],
                    round(p["pos"][0] + x, 6),
                    round(p["pos"][1] + y, 6),
                )
                for p in site["pads"]
            )

        if r in cfg["turns"]:
            assert prev["deg"] == 180 and angle == -90 and r in ("R9", "R10")
            for p in prev["pads"]:
                u, v = prev["xy"]
                a, c = p["pos"]
                p["pos"] = (u + c - v, v - a + u)
        assert signatures(t, 0, 0) == signatures(prev, dx, dy), r
    assert sum(t["fit"] == "fit" for t in parts.values()) == 118
    assert len({t["group"] for t in parts.values()}) == 13
    assert len(cfg["moves"]) == 18
    drawings = b.Drawings()
    notes = []
    for i in range(drawings.size()):
        if drawings[i].Type() != k.PCB_SHAPE_T:
            continue
        f = k.Cast_to_PCB_SHAPE(drawings[i])
        notes.append(
            [f.GetLayerName(), f.GetShapeStr(), mm(f.GetStart()), mm(f.GetEnd())]
        )
    assert ["Rear-study", "Rect", [7.3, 23.635], [27.2, 26.635]] in notes
    assert ["Rear-study", "Rect", [8.9, 26.635], [26.1, 37.75]] in notes
    layers = [k.F_Cu, k.B_Cu, k.In2_Cu, k.In1_Cu]
    tracks = []
    items = b.Tracks()
    for i in range(items.size()):
        q = items[i]
        net = q.GetNetname().split("/")[-1]
        if q.Type() == k.PCB_VIA_T:
            v = k.Cast_to_PCB_VIA(q)
            assert (
                v.GetDrillValue() == 300000
                and v.GetWidth(k.F_Cu) == 600000
                and v.TopLayer() == k.F_Cu
                and v.BottomLayer() == k.B_Cu
            )
            tracks.append((net, 4, 0.60, tuple(mm(v.GetPosition())), ()))
        else:
            assert q.Type() == k.PCB_TRACE_T
            tracks.append(
                (
                    net,
                    layers.index(q.GetLayer()),
                    round(q.GetWidth() / 1e6, 6),
                    tuple(mm(q.GetStart())),
                    tuple(mm(q.GetEnd())),
                )
            )
    assert Counter(tracks) == Counter(key(cfg)), (
        Counter(tracks) - Counter(key(cfg))
    ).most_common(3)
    assert Counter(
        (z.GetNetname(), layers.index(z.GetLayer())) for z in b.Zones()
    ) == Counter((n, z) for n, z, _ in cfg["zones"])
    assert all(
        z.IsFilled() and z.GetFilledPolysList(z.GetLayer()).OutlineCount()
        for z in b.Zones()
    )
    with open("native.json", "w") as f:
        json.dump(
            {
                "sites": parts,
                "guides": notes,
                "tracks": sorted(tracks),
                "revision": cfg["revision"],
            },
            f,
        )
    with open("positions.csv", "w", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(
            ["ref", "group", "face", "fit", "x_mm", "y_mm", "degrees", "dx_mm", "dy_mm"]
        )
        for r, t in sorted(parts.items()):
            wr.writerow(
                [
                    r,
                    t["group"],
                    t["face"],
                    t["fit"],
                    *t["xy"],
                    t["deg"],
                    *cfg["moves"].get(r, (0, 0)),
                ]
            )
    print(
        cfg["revision"],
        len(tracks),
        "native copper records; placement and all pad identities match",
    )


if __name__ == "__main__":
    main()
