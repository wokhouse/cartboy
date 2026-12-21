"""Compare saved board to its exact path edit and the 11 reference. Run with KiCad Python."""

import csv
import json
import os
from collections import Counter
from pathlib import Path

import pcbnew as k
from extract import mm, read_part
from native import key

if not __debug__:
    raise SystemExit("normal Python required")
base = Path(os.environ["PREV"])
plan = json.loads(Path("copper.json").read_text())
old = json.loads((base / "copper.json").read_text())
assert plan["revision"] == "2c.12" and old["revision"] == "2c.11"
assert plan["zones"] == old["zones"] and plan["slot"] == old["slot"]
MOVED = set(
    "U106 C113 C114 C115 L102 C111 C109 U104 R5 D101 C19 TP3 TP101 TP102".split()
)
assert set(plan["poses"]) == MOVED
for net in (
    "USB_N",
    "USB_P",
    "LINK_N",
    "LINK_P",
    "USB_DM",
    "USB_DP",
    "OUT",
    "CORE_LX",
    "FB",
    "SYS_FB",
    "SW_A",
    "SW_B",
    "XIN",
    "XOUT",
    "XTAL_RET",
    "BUCK_EN",
):
    assert any(p[0] == net for p in old["paths"]), net
    assert [p for p in old["paths"] if p[0] == net] == [
        p for p in plan["paths"] if p[0] == net
    ], net
b = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
assert (
    b.GetTitleBlock().GetRevision() == plan["revision"] and b.GetCopperLayerCount() == 4
)
assert len(b.Groups()) == 26 and not b.GroupsSanityCheck(False)
sites = {
    f.GetReference(): read_part(f)
    for f in b.GetFootprints()
    if not f.GetReference().startswith("H")
}
assert len(sites) == 135 and len({t["group"] for t in sites.values()}) == 13
assert sum(t["fit"] == "fit" for t in sites.values()) == 118
layers = [k.F_Cu, k.B_Cu, k.In2_Cu, k.In1_Cu]
obs = []
tracks = b.Tracks()
for i in range(tracks.size()):
    t = tracks[i]
    n = t.GetNetname().split("/")[-1]
    if t.Type() == k.PCB_VIA_T:
        via = k.Cast_to_PCB_VIA(t)
        assert (
            via.GetDrillValue() == 300000
            and via.GetWidth(k.F_Cu) == 600000
            and via.TopLayer() == k.F_Cu
            and via.BottomLayer() == k.B_Cu
        )
        obs.append((n, 4, 0.6, tuple(mm(via.GetPosition())), ()))
    else:
        assert t.Type() == k.PCB_TRACE_T
        obs.append(
            (
                n,
                layers.index(t.GetLayer()),
                round(k.ToMM(t.GetWidth()), 6),
                tuple(mm(t.GetStart())),
                tuple(mm(t.GetEnd())),
            )
        )
assert Counter(obs) == Counter(key(plan))
assert all(
    z.IsFilled() and z.GetFilledPolysList(z.GetLayer()).OutlineCount() > 0
    for z in b.Zones()
    if not z.GetIsRuleArea()
)
assert Counter(
    (z.GetNetname().split("/")[-1], layers.index(z.GetLayer()))
    for z in b.Zones()
    if not z.GetIsRuleArea()
) == Counter((n, z) for n, z, _ in old["zones"])
with (base / "positions.csv").open() as f:
    rows = list(csv.DictReader(f))
with open("positions.csv", "w") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    wr.writeheader()
    for r in rows:
        ref = r["ref"]
        s = sites[ref]
        r.update(dx_mm="0", dy_mm="0")
        if ref in MOVED:
            dx, dy = plan["moves"][ref]
            deg = (float(r["degrees"]) + plan["turns"].get(ref, 0) - s["deg"]) % 360
            assert not deg and (dx or dy)
            r.update(
                x_mm=str(round(float(r["x_mm"]) + dx, 6)),
                y_mm=str(round(float(r["y_mm"]) + dy, 6)),
                dx_mm=str(dx),
                dy_mm=str(dy),
                degrees=str(s["deg"]),
            )
        assert (
            tuple(s["xy"]) == (float(r["x_mm"]), float(r["y_mm"]))
            and s["deg"] == float(r["degrees"])
            and s["face"] == r["face"]
            and s["group"] == r["group"]
        )
        wr.writerow(r)
assert len(b.GetFootprints()) == 139
for f in b.GetFootprints():
    if not f.GetReference().startswith("H"):
        continue
    (p,) = list(f.Pads())
    xy = mm(p.GetPosition())
    rad = k.ToMM(p.GetDrillSize().x) / 2
    sites[f.GetReference()] = dict(
        xy=xy,
        model="",
        face="F",
        pads=[],
        holes=[[xy, xy, 2 * rad]],
        court=[xy[0] - rad, xy[1] - rad, xy[0] + rad, xy[1] + rad],
        fit="hole",
        ref=f.GetReference(),
    )
guides = []
draw = b.Drawings()
for i in range(draw.size()):
    if draw[i].Type() == k.PCB_SHAPE_T:
        g = k.Cast_to_PCB_SHAPE(draw[i])
        guides.append(
            [g.GetLayerName(), g.GetShapeStr(), mm(g.GetStart()), mm(g.GetEnd())]
        )
Path("native.json").write_text(
    json.dumps(
        {
            "revision": plan["revision"],
            "tracks": sorted(obs),
            "sites": sites,
            "guides": guides,
        }
    )
)
print("All pad, group and route identities checked:", len(obs), "copper records")
