"""Case references: true axes separated from component origins and mock openings."""

import csv
import json
import math
import os
from pathlib import Path

D = json.loads(Path("native.json").read_text())
s = D["sites"]
base = Path(os.environ["PREV"])
R = []


def site(name, side, x, y, role, size, source):
    R.append([name, side, x, round(34.5 - x, 6), y, role, size, source])


for k in "H1 H2 H3 H4".split():
    site(
        k,
        "both",
        *s[k]["xy"],
        "clearance hole center",
        "3.40 NPTH; front low head 5.50; rear spacer 5.30; boss 7.40 at z=1.8",
        "board",
    )
site(
    "display",
    "front",
    17.25,
    17.25,
    "active center",
    "27.74 square; bezel frame 31.52 square",
    "guide",
)
site("glass", "front", 17.25, 18.79, "panel body", "31.52 x 33.72, top 1.93", "guide")
site(
    "slot",
    "both",
    17.25,
    37.75,
    "router profile center",
    "22.60 x 1.80 obround, end R0.90",
    "board",
)
site(
    "U104 PCB",
    "front",
    *s["U104"]["holes"][0][0],
    "pressure bore",
    "0.50 NPTH, reserve D3.60 / trial seat OD 2.20",
    "board",
)
site(
    "U104 cap",
    "rear",
    17.25,
    52.22,
    "lid opening",
    "D0.50; opposite face, not coaxial with bore",
    "STEP proxy; verify face",
)
site(
    "inlet",
    "bottom",
    17.25,
    58.266667,
    "suggested shell center",
    "rear depth 12 trial, not a PCB cut or sizing rule",
    "case assumption",
)
site(
    "D101",
    "front",
    *s["D101"]["xy"],
    "indicator source",
    "light guide up to y -0.85; clear glass",
    "placement",
)
for j, (tag, size) in enumerate(
    [
        ("slide", "right; approach y32.35-41.35"),
        ("up", ""),
        ("down", ""),
        ("left", ""),
        ("right", ""),
        ("A", "D6.60 cap; D7 swept"),
        ("B", "D6.60 cap; D7 swept"),
        ("select", "left; tip x -0.30"),
        ("start", "left; tip x -0.30"),
        ("boot", "rear tool D1.20"),
        ("reset", "rear tool D1.20"),
    ],
    1,
):
    k = "SW" + str(j)
    site(
        k,
        s[k]["face"],
        *s[k]["xy"],
        tag,
        size,
        "housing datum" if j in (1, 8, 9) else "axis",
    )
site(
    "D-pad",
    "front",
    8.70,
    47.45,
    "pivot",
    "14.40 span, vertical bar 4.50, horizontal 5.20; sweep +0.49 per side",
    "guide",
)
for k, tag, size in [
    ("J2", "rear flex", "south entry; first and last pad midpoint y16.835"),
    ("J3", "speaker header", "vertical; measure mated lead height"),
    ("J4", "USB-C", "left; body y26.98-35.92; verify shell"),
    ("J5", "microSD", "right; body y18.725-30.675; check ejection"),
    ("J102", "pack", "side exit / plug envelope to check"),
]:
    site(k, s[k]["face"], *s[k]["xy"], tag, size, "component origin; not cut size")
site(
    "speaker",
    "rear",
    28.0,
    45.50,
    "separate chamber",
    "11 x 15 x 2.5 at z7.25; sound outlet TBD",
    "trial",
)
site(
    "tray",
    "rear",
    13.6,
    17.7,
    "pack reserve",
    "26 x 33 x 7.7 at z7.25; not qualified",
    "trial",
)
site(
    "socket",
    "rear",
    15.5,
    44.4,
    "seat at cartridge end",
    "axis z21.95; D12 x 8 reserve, not a vendor cutout",
    "trial",
)
for k in sorted(s):
    if k.startswith("TP") or k in ("P101", "P102"):
        site(
            k,
            s[k]["face"],
            *s[k]["xy"],
            s[k]["pads"][0]["net"].split("/")[-1],
            "program before fit" if k.startswith("TP") else "lead exit",
            "land center",
        )
assert len(R) == len(set(v[0] for v in R))
with open("interfaces.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        "feature face x_front x_rear y_down datum size_or_access_mm basis".split()
    )
    w.writerows(R)
# A chord is a placement metric, not a routed length. Read old terminals from the actual 11 board export.
old = json.loads(Path("before.json").read_text())


def pins(v):
    return {k + "." + t["pin"]: t for k, q in v.items() for t in q["pads"]}


A = pins(old)
B = pins(s)
assert {k: t["net"] for k, t in A.items()} == {k: t["net"] for k, t in B.items()}
rows = list(csv.DictReader((base.parent / "pocket-05/pairs.csv").open()))
assert len(rows) == 60
with open("chords.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["from", "to", "net", "2c.11_mm", "2c.12_mm", "delta_mm"])
    for a in rows:
        m, n = a["from_pin"], a["to_pin"]
        ds = [math.dist(p[m]["pos"], p[n]["pos"]) for p in (A, B)]
        assert B[m]["net"] == B[n]["net"]
        w.writerow([m, n, B[m]["net"], *[round(t, 5) for t in ds + [ds[1] - ds[0]]]])


def routes(p):
    return {v["net"]: v for v in csv.DictReader(p.open())}


o = routes(base / "lengths.csv")
n = routes(Path("lengths.csv"))
assert o.keys() == n.keys()
with open("routes.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["net", "2c.11_mm", "2c.12_mm", "delta_mm", "2c.11_vias", "2c.12_vias"])
    for k in sorted(o):
        if o[k] != n[k]:
            w.writerow(
                [
                    k,
                    o[k]["length"],
                    n[k]["length"],
                    round(float(n[k]["length"]) - float(o[k]["length"]), 6),
                    o[k]["vias"],
                    n[k]["vias"],
                ]
            )
print(len(R), "interface entries,", len(rows), "pin pair checks")
