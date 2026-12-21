"""Compare saved board to its exact path edit and the 09 reference. Run with KiCad Python."""

import csv
import json
import os
from collections import Counter
from pathlib import Path

import pcbnew as k
from change import routing
from extract import mm, read_part
from native import key

if not __debug__:
    raise SystemExit("normal Python required")
base = Path(os.environ["BASE09"])
plan = json.loads(Path("copper.json").read_text())
old = json.loads((base / "copper.json").read_text())
assert plan == {
    **old,
    "revision": "2c.10",
    "moves": {**old["moves"], "J2": [0, 1.385]},
    "paths": routing(old["paths"]),
}
b = k.LoadBoard(str(Path("Pocket.kicad_pcb").resolve()))
assert (
    b.GetTitleBlock().GetRevision() == plan["revision"] and b.GetCopperLayerCount() == 4
)
assert len(b.Groups()) == 26 and not b.GroupsSanityCheck(False)
sites = {f.GetReference(): read_part(f) for f in b.GetFootprints()}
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
assert Counter(obs) == Counter(key(plan)) and sum(l == 4 for n, l, *_ in obs) == 311
assert all(
    z.IsFilled() and z.GetFilledPolysList(z.GetLayer()).OutlineCount() > 0
    for z in b.Zones()
)
assert Counter(
    (z.GetNetname().split("/")[-1], layers.index(z.GetLayer())) for z in b.Zones()
) == Counter((n, z) for n, z, _ in old["zones"])
with (base / "positions.csv").open() as f:
    rows = list(csv.DictReader(f))
with open("positions.csv", "w") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    wr.writeheader()
    for r in rows:
        ref = r["ref"]
        s = sites[ref]
        if ref == "J2":
            r.update(y_mm="18.935", dy_mm="1.385")
        assert (
            tuple(s["xy"]) == (float(r["x_mm"]), float(r["y_mm"]))
            and s["deg"] == float(r["degrees"])
            and s["face"] == r["face"]
            and s["group"] == r["group"]
        )
        wr.writerow(r)
Path("native.json").write_text(
    json.dumps({"revision": plan["revision"], "tracks": sorted(obs), "sites": sites})
)
print("All pad, group and route identities checked:", len(obs), "copper records")
