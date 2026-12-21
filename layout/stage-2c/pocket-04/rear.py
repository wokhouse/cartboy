"""Nominal carrier study. Rear z starts at the PCB. All x coordinates use the front datum."""

import csv
import json
import math
from pathlib import Path

from shapely import LineString, Point, box, union_all
from shapely.affinity import translate

W = 34.50
H = 56.733333
FACE = 37.50 * 148 / 90
INSET = (
    3.4  # Match the asymmetric top of the inherited trial face, not a centered board.
)
CART_X = 15.5
OD = 10.5
LENGTH = 61.9
EXPOSE = 16
SOCKET_DEPTH = 8
SOCKET_OD = 12
TRAY = 6.25
BAT = 7.7
AXIS = 20.95
WIRE_Z = 3.65
RADIUS = 0.70
TURN = 54.75


def layout(k):
    raw = json.loads(Path(k, "readback.json").read_text())
    rows = csv.DictReader(Path(k, "setbacks.csv").read_text().splitlines())
    raw["heights"] = {r["ref"]: float(r["height"]) for r in rows if r["face"] == "B"}
    return raw


def rect(scene, side, x, y):
    (item,) = [v for v in scene["guides"] if v[:3] == [side + "-study", "Rect", [x, y]]]
    return box(*item[2], *item[3])


def seat(exposed):
    end = LENGTH - INSET - exposed
    base = end + SOCKET_DEPTH
    return dict(
        exposed=exposed,
        end=end,
        base=base,
        bottom_space=FACE - INSET - base,
        after_turn=TURN - base - RADIUS,
    )


def inspect_wires(scene, tray_z):
    # 1.4 mm gauge, not a wire specification. A vertical exit and a flat run,
    # then a rise past the bottom of the socket. Contacts and bends are unmodelled.
    sites = scene["sites"]
    tray = rect(scene, "Rear", 0.6, 1.2)
    tools = {
        r: Point(sites[r]["xy"]).buffer(0.6, quad_segs=64) for r in ["SW10", "SW11"]
    }
    regions = {
        "tray": (tray, tray_z, float("inf")),
        "speaker": (box(22.5, 38, 33.5, 53), tray_z, float("inf")),
        "ribbon": (rect(scene, "Rear", 8.55, -1.8), 0, 2.8),
        "latch": (rect(scene, "Rear", 7.3, 8.15), 0, 2.8),
        "pressure": (rect(scene, "Rear", 30.5, 0.3), 0, float("inf")),
        **{r + " tool": (tool, 0, float("inf")) for r, tool in tools.items()},
    }
    for r, h in scene["heights"].items():
        regions[r] = (box(*sites[r]["court"]), 0, h)
    paths = []
    rows = []
    sections = []
    for ref, sign in [("P101", -1), ("P102", 1)]:
        x, y = sites[ref]["xy"]
        u = CART_X + sign * 1.95
        # Exact centers and a deliberately square corner: not a cut list.
        line = [
            (x, y, 0),
            (x, y, WIRE_Z),
            (x + sign * 1.95, y + 0.75, WIRE_Z),
            (u, 50, WIRE_Z),
            (u, TURN, WIRE_Z),
            (u, TURN, AXIS),
            (u, seat(EXPOSE)["base"], AXIS),
        ]
        runs = []
        paths.append(line)
        for a, b in zip(line, line[1:]):
            geo = LineString([a[:2], b[:2]]) if a[:2] != b[:2] else Point(a[:2])
            lo, hi = sorted([a[2], b[2]])
            runs.append((geo, lo, hi))
            for r, (item, z, v) in regions.items():
                # A square z/x-y product around the line overbounds a round cable.
                rows.append((max(geo.distance(item), z - hi, lo - v) - RADIUS, ref, r))
            rows.append(
                (
                    geo.distance(box(0, 0, W, H).boundary) - RADIUS
                    if box(0, 0, W, H).covers(geo)
                    else -RADIUS,
                    ref,
                    "outline",
                )
            )
        sections.append(runs)
    for g, lo, hi in sections[0]:
        for h, z, v in sections[1]:
            rows.append(
                (max(g.distance(h), z - hi, lo - v) - 2 * RADIUS, "P101", "P102")
            )
    d, ref, other = min(rows)
    return dict(
        clear=d > 0,
        minimum=round(d, 4),
        limiting=[ref, other],
        failures=sorted({r + ":" + s for g, r, s in rows if g <= 0}),
        wire_to_wire=round(min(v for v, r, s in rows if s == "P102"), 4),
        lengths=[
            round(sum(math.dist(a, b) for a, b in zip(seq, seq[1:])), 4)
            for seq in paths
        ],
        points=paths,
    )


def study(k):
    s = layout(k)
    sites = s["sites"]
    old = layout("origin")["sites"]
    tray = rect(s, "Rear", 0.6, 1.2)
    air = rect(s, "Rear", 30.5, 0.3)
    vent = rect(s, "Face", 30.3, 0.2)
    panel = rect(s, "Face", 1.49, 4.6)
    spk = rect(s, "Rear", 22.5, 38)
    x = CART_X
    cart = box(x - OD / 2, -INSET - EXPOSE, x + OD / 2, seat(EXPOSE)["end"])
    base = box(
        x - SOCKET_OD / 2, seat(EXPOSE)["end"], x + SOCKET_OD / 2, seat(EXPOSE)["base"]
    )
    body = union_all([cart, base])
    tools = union_all(
        [Point(sites[r]["xy"]).buffer(0.6, quad_segs=64) for r in ["SW10", "SW11"]]
    )
    assert body.intersects(tray) and body.disjoint(spk) and body.disjoint(tools)
    assert base.disjoint(tray) and cart.disjoint(air)
    # Vertical extraction sweeps the sleeve north. Socket stays on the carrier.
    assert cart.disjoint(tools) and cart.disjoint(spk)
    gap = AXIS - OD / 2 - TRAY - BAT
    assert gap > 0 and seat(EXPOSE)["after_turn"] > 0 and TURN + RADIUS < H
    assert min(seat(EXPOSE)["bottom_space"], body.distance(spk), body.distance(air)) > 0
    # Apply the P101 vertical displacement to the air module and both vent guides.
    # No assumption that a clear x/y projection would demonstrate a seal.
    dy = sites["P101"]["xy"][1] - old["P101"]["xy"][1]
    shifted = translate(vent, yoff=dy)
    hits = [
        r
        for r, i in sites.items()
        if i["face"] == "B"
        and r not in ["U104", "C109"]
        and any(
            translate(box(*sites[t]["court"]), yoff=dy).intersects(box(*i["court"]))
            for t in ["U104", "C109"]
        )
    ]
    joint = dict(
        dropped_mm=dy,
        panel_clear=round(panel.bounds[1] - shifted.bounds[3], 5),
        overlap=round(panel.intersection(shifted).area, 5),
        rear_conflicts=sorted(hits),
    )
    assert joint["overlap"] > 0
    assert sites["U104"] == old["U104"] and sites["C109"] == old["C109"]
    assert (spk.bounds[2] - spk.bounds[0], spk.bounds[3] - spk.bounds[1]) == (11, 15)
    return dict(
        cart=list(cart.bounds),
        socket=list(base.bounds),
        speaker=list(spk.bounds),
        front_vent_clear=vent.distance(panel),
        joint=joint,
        mouth_tests=[seat(n) for n in [12, 16, 20]],
        low_z_gap=14 - OD / 2 - TRAY - BAT,
        high_z_gap=gap,
        axis=AXIS,
        socket_back=AXIS + SOCKET_OD / 2,
        tool_gap=body.distance(tools),
        speaker_gap=body.distance(spk),
        speaker_header=Point(sites["J3"]["xy"]).distance(spk),
        speaker_box_depth=1000 / spk.area,
        lead_headroom=TRAY - WIRE_Z - RADIUS,
        shift_from_old=[sites[r]["xy"][1] - old[r]["xy"][1] for r in ["P101", "P102"]],
        wires=inspect_wires(s, TRAY),
    )


if __name__ == "__main__":
    results = {k: study(k) for k in ["a", "b"]}
    results["origin_same_access_trial"] = inspect_wires(layout("origin"), TRAY)
    for k in ("a", "b"):
        assert results[k]["wires"]["clear"], results[k]["wires"]
    Path("stack.json").write_text(json.dumps(results, indent=2) + "\n")
