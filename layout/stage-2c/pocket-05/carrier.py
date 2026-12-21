"""Nominal carrier study. Rear z starts at the PCB. All x coordinates use the front datum."""

import csv
import itertools
import json
import math
from pathlib import Path

from shapely import LineString, Point, box, union_all

W = 34.50
H = 56.733333
FACE = 59.766667
INSET = (
    1.5  # Match the asymmetric top of the inherited trial face, not a centered board.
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
WIRE_Z = 4.45
RADIUS = 0.70
TURN = 54.75


def rect(scene, side, x, y):
    (item,) = [v for v in scene["guides"] if v[:3] == [side + "-study", "Rect", [x, y]]]
    return box(*item[2], *item[3])


def seat(exposed):
    end = LENGTH - INSET - exposed
    base = end + SOCKET_DEPTH
    return {
        "exposed": exposed,
        "end": end,
        "base": base,
        "bottom_space": FACE - INSET - base,
        "after_turn": TURN - base - RADIUS,
    }


def inspect_wires(scene, tray_z, diagonal=False):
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
        "ribbon": (rect(scene, "Rear", 8.90, 25.60), 0, 2.87),
        "latch": (rect(scene, "Rear", 7.3, 22.60), 0, 2.87),
        "mating gauge": (box(0.15, 18.20, 6.85, 26.35), 0, float("inf")),
        "pressure": (rect(scene, "Rear", 12.75, 39.74), 0, float("inf")),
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
        lane = 9.15 + sign * 1.15
        # Exact centers and a deliberately square corner: not a cut list.
        line = [
            (x, y, 0),
            (x, y, WIRE_Z),
            (lane, y, WIRE_Z),
            (lane, 45.8, WIRE_Z),
            (u, 53.1, WIRE_Z),
            (u, TURN, WIRE_Z),
            (u, TURN, AXIS),
            (u, seat(EXPOSE)["base"], AXIS),
        ]
        if diagonal:
            # Rise behind the bottom of the tray, before reaching the socket. No tie point under the pouch.
            line = line[:3] + [
                (lane, 35.20, WIRE_Z),
                (lane + 0.75, 45.8, 10.5),
                (u, 53.40, 13.85),
                (u, TURN, AXIS),
                line[-1],
            ]
        runs = []
        paths.append(line)
        for a, b in itertools.pairwise(line):
            geo = LineString([a[:2], b[:2]]) if a[:2] != b[:2] else Point(a[:2])
            lo, hi = sorted([a[2], b[2]])
            runs.append((geo, lo, hi))
            for r, (item, z, v) in regions.items():
                if ref == r:
                    continue  # wire begins inside its own solder pad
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
                (max(g.distance(h), z - hi, lo - v) - 2 * RADIUS, "P101", "peer")
            )
    d, ref, other = min(rows)
    return {
        "clear": d > 0,
        "minimum": round(d, 4),
        "limiting": [ref, other],
        "failures": sorted({r + ":" + s for g, r, s in rows if g <= 0}),
        "wire_to_wire": round(min(v for v, r, s in rows if s == "peer"), 4),
        "lengths": [
            round(sum(math.dist(a, b) for a, b in itertools.pairwise(seq)), 4)
            for seq in paths
        ],
        "points": paths,
    }


def examine(data):
    sites = data["sites"]
    heights = {
        row["model"]: float(row["top"])
        for row in csv.DictReader(Path("models.csv").read_text().splitlines())
    }
    s = dict(
        data,
        heights={
            r: heights.get(p["model"], 0) for r, p in sites.items() if p["face"] == "B"
        },
    )
    tray = rect(s, "Rear", 0.6, 1.2)
    spk = rect(s, "Rear", 22.5, 38)
    air = rect(s, "Rear", 12.75, 39.74)
    guide = rect(s, "Face", 12.50, 39.64)
    tip = seat(EXPOSE)
    x = CART_X
    cart = box(x - OD / 2, -INSET - EXPOSE, x + OD / 2, tip["end"])
    mount = box(x - SOCKET_OD / 2, tip["end"], x + SOCKET_OD / 2, tip["base"])
    tool = union_all([Point(sites[n]["xy"]).buffer(0.6) for n in ("SW10", "SW11")])
    assert cart.intersects(tray) and mount.disjoint(tray) and cart.intersects(air)
    assert air.disjoint(tray) and air.disjoint(spk) and air.disjoint(tool)
    assert min(tool.distance(g) for g in (cart, mount, spk, tray)) > 0
    assert min(spk.distance(g) for g in (mount, cart, tray)) > 0
    assert guide.contains(Point(*sites["U104"]["holes"][0][0]).buffer(0.25))
    assert tip["after_turn"] > 0 and tip["bottom_space"] > 0
    assert TURN + RADIUS < H
    gap = AXIS - OD / 2 - TRAY - BAT
    assert gap > 0 and AXIS - SOCKET_OD / 2 > TRAY + BAT
    wires = inspect_wires(s, TRAY)
    assert wires["clear"], wires
    assert not inspect_wires(s, 4.9)["clear"]
    # A plugged projection is not proof of a seal. Reserve a riser only
    # up to z=13.95; no guide enters the cartridge body itself.
    riser_top = TRAY + BAT
    assert air.intersects(mount) and AXIS - SOCKET_OD / 2 > riser_top
    alt = inspect_wires(s, TRAY, True)
    for entry in (wires, alt):
        # Maximum over the independent x/y and z lower bounds is conservative.
        # Stop before final connection to the socket face, never before passing the turn.
        gaps = []
        for line in entry["points"]:
            assert line[-1][1] == tip["base"] and line[-1][2] == AXIS
            for p, q in itertools.pairwise(line[:-1]):
                seg = LineString([p[:2], q[:2]]) if p[:2] != q[:2] else Point(p[:2])
                for obj, depth in [(cart, OD), (mount, SOCKET_OD)]:
                    gaps.append(
                        max(obj.distance(seg), AXIS - depth / 2 - max(p[2], q[2]))
                        - RADIUS
                    )
        assert min(gaps) > 0 and entry["clear"], entry
        entry.update(
            socket_margin=round(min(gaps), 4), total=round(sum(entry["lengths"]), 4)
        )
    return {
        "shorter": alt,
        "gap": gap,
        "low_axis_overlap": TRAY + BAT + OD / 2 - 14,
        "axis": AXIS,
        "rear": AXIS + SOCKET_OD / 2,
        "pressure_to_seat_z": AXIS - SOCKET_OD / 2 - riser_top,
        "riser_limit": riser_top,
        "mouth": EXPOSE,
        "cart": cart.bounds,
        "socket": mount.bounds,
        "tool_gap": min(tool.distance(cart), tool.distance(mount)),
        "speaker": spk.bounds,
        "air": air.bounds,
        "speaker_gap": mount.distance(spk),
        "turns": [round(seat(i)["after_turn"], 4) for i in (12, 16, 20)],
        "wires": wires,
        "clear": wires["minimum"],
        "wire_total": round(sum(wires["lengths"]), 4),
    }


if __name__ == "__main__":
    Path("stack.json").write_text(
        json.dumps(examine(json.loads(Path("readback.json").read_text())), indent=2)
        + "\n"
    )
