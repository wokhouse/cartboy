"""Audit the three reopened boards in front coordinates. All distances are in mm."""

import csv
import json
import math
import statistics
from pathlib import Path

from shapely import box

VARIANTS = ("origin", "a", "b")


def load(name):
    return json.loads(Path(name).read_text())


def table(file):
    return list(csv.DictReader(Path(file).read_text().splitlines()))


def save(file, rows):
    with open(file, "w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def rnd(v):
    return round(v, 5)


def change(a, b):
    return rnd(float(b) - float(a))


def classify(ref, purpose):
    if ref.startswith(("J", "SW", "TP")) or ref in ("D101", "U104"):
        kind = "fixed"
        reason = (
            "fixture pitch"
            if ref.startswith("TP")
            else "actuator axis"
            if ref.startswith("SW")
            else "panel, edge or plug access"
            if ref.startswith("J")
            else "light pipe"
            if ref == "D101"
            else "front bore and rear seal"
        )
    elif (
        ref
        in "R3 R4 R5 R8 R13 R14 R15 R16 R19 R20 R21 R22 R23 RN1 RN2 RN3 RN102 RN103 RN113 R112".split()
    ):
        kind, reason = "align", "align locally after checking signal access"
    else:
        kind = "pin"
        reason = (
            "regulator reservoir and wire exit"
            if ref.startswith("P")
            else "pin escape and local return"
        )
    return dict(constraint=kind, reason=reason + " / " + purpose)


def body(k):
    # Compare modeled body edges. A bare pad has no model, so use its land edges.
    boxes = {
        r["ref"]: box(
            float(r["left"]),
            float(r["top"]),
            34.5 - float(r["right"]),
            56.73333 - float(r["bottom"]),
        )
        for r in table(k + "/setbacks.csv")
    }
    for r, s in sites[k].items():
        if r in boxes:
            continue
        pts = [p for pad in s["pads"] for poly in pad["poly"] for p in poly[0]]
        x, y = zip(*pts)
        boxes[r] = box(min(x), min(y), max(x), max(y))
    return boxes


LINES = [
    ("core north", 1, "C11 C12 C17 C10 R7 C9"),
    ("usb series", 0, "R9 R10"),
    ("card edge", 3, "C31 C32"),
    ("ribbon", 1, "C24 C30 R19 R20 R22"),
    ("backlight", 1, "R21 Q1"),
    ("game input", 0, "C18 C19"),
    ("game feedback", 0, "R17 R18"),
    ("audio control", 0, "R8 C25"),
    ("port sense", 1, "R13 R14"),
    ("port defaults", 1, "R15 R16"),
    ("charger", 1, "R112 R111 C110"),
    ("controller", 1, "C106 C108"),
    ("controller supply", 0, "C113 C115"),
    ("cart", 0, "P101 P102"),
    ("service 1", 1, "TP1 TP2 TP3"),
    ("service 2", 0, "TP101 TP103 TP105 TP107"),
]


def alignment(k, name, axis, refs):
    boxes = [bodies[k][r].bounds for r in refs.split()]
    off = [(b[axis] + b[axis + 2]) / 2 if axis < 2 else b[axis] for b in boxes]
    dim = 1 - axis % 2
    intervals = sorted((b[dim], b[dim + 2]) for b in boxes)
    gaps = [v[0] - u[1] for u, v in zip(intervals, intervals[1:])]
    return dict(
        variant=k,
        line=name,
        datum={0: "x", 1: "y", 3: "bottom"}[axis],
        offset_range_mm=rnd(max(off) - min(off)),
        gap_range_mm=rnd(max(gaps) - min(gaps)) if len(gaps) > 1 else "",
        gaps_mm=" ".join(str(rnd(s)) for s in gaps),
        refs=refs,
    )


def inventory():
    parts = {r["ref"]: r for r in table("origin/parts.csv")}
    audit = []
    near = []
    moves = []
    for ref, t in sites["origin"].items():
        item = dict(
            ref=ref,
            face=t["face"],
            owner=t["group"],
            cell=t["subgroup"],
            **classify(ref, parts[ref]["purpose"]),
        )
        for k in VARIANTS:
            node = sites[k][ref]
            x, y = node["xy"]
            d = rnd(math.dist(t["xy"], (x, y)))
            if d:
                moves.append((ref, k))
            item.update({k + "_x": x, k + "_y": y, k + "_move_mm": d})
        audit.append(item)
    save("audit.csv", audit)
    for k in VARIANTS:
        for name in sorted({s["group"] for s in sites[k].values()}):
            members = [r for r, t in sites[k].items() if t["group"] == name]
            gaps = []
            aisles = []
            alone = []
            for r in members:
                others = [
                    n
                    for n, t in sites[k].items()
                    if n != r and t["face"] == sites[k][r]["face"]
                ]
                gap = [
                    bodies[k][r].distance(bodies[k][n]) for n in others if n in members
                ]
                if not gap or min(gap) > 3:
                    alone.append(r)
                if gap:
                    gaps.append(min(gap))
                aisles.extend(
                    (
                        box(*sites[k][r]["court"]).distance(box(*sites[k][n]["court"])),
                        r,
                        n,
                    )
                    for n in others
                    if n not in members
                )
            space, inside, outside = min(aisles)
            near.append(
                dict(
                    variant=k,
                    owner=name,
                    count=len(members),
                    moved=sum((r, k) in moves for r in members),
                    median_peer_body_mm=rnd(statistics.median(gaps)) if gaps else "",
                    isolated_over_3mm=" ".join(alone),
                    court_aisle_mm=rnd(space),
                    nearest_pair=inside + " " + outside,
                )
            )
    save("neighbours.csv", near)
    save("lines.csv", [alignment(k, *z) for k in VARIANTS for z in LINES])


LINKS = [
    ("reservoir out", "C102.1", "P101.1"),
    ("reservoir return", "C102.2", "P102.1"),
    ("inductor to pad", "L101.2", "P101.1"),
    ("return to converter", "P102.1", "U101.4"),
    ("return local", "C102.2", "U101.4"),
    ("feed", "J102.1", "C101.1"),
    ("feed return", "C101.2", "J102.3"),
    ("pack to regulator", "J102.1", "U101.6"),
    ("regulator ground", "U101.4", "J102.3"),
    ("pack to slide", "J102.1", "SW1.3"),
    ("pack to game", "J102.1", "U2.10"),
    ("charger to pack", "U105.2", "J102.1"),
    ("pressure to controller", "U104.2", "U103.20"),
    ("pressure to bias", "U104.2", "RN109.4"),
    ("usb clamp n", "D1.6", "U4.6"),
    ("usb clamp p", "D1.4", "U4.7"),
]


def links():
    def pin(k, name):
        ref, pin = name.split(".")
        (p,) = [q for q in sites[k][ref]["pads"] if q["pin"] == pin]
        return p

    out = []
    for label, a, b in LINKS:
        p = pin("origin", a)
        item = dict(
            check=label,
            from_pin=a,
            to_pin=b,
            net=p["net"],
            faces=p["faces"] + pin("origin", b)["faces"],
        )
        for k in VARIANTS:
            u = pin(k, a)
            v = pin(k, b)
            assert u["net"] == v["net"] == item["net"]
            item[k + "_mm"] = rnd(math.dist(u["pos"], v["pos"]))
        out.append(item)
    save("links.csv", out)
    nets = {k: {r["net"]: r for r in table(k + "/spans.csv")} for k in VARIANTS}
    assert nets["origin"].keys() == nets["a"].keys() == nets["b"].keys()
    result = []
    for name, v in nets["origin"].items():
        row = {"net": name}
        for k in VARIANTS:
            n = nets[k][name]
            assert n["opens"] == v["opens"] and n["contacts"] == v["contacts"]
            row[k + "_mm"] = n["chord_mm"]
            row[k + "_ends"] = n["pin_a"] + " " + n["pin_b"]
            if k != "origin":
                row[k + "_increase_mm"] = change(v["chord_mm"], n["chord_mm"])
        result.append(row)
    save("spans-all.csv", result)


def power_budget():
    windows = load("windows.json")
    stack = load("stack.json")
    wire_area = 0.326  # sensitivity assumption, mm² of copper per insulated lead
    sheet = 1.724e-5  # ohm mm, ideal copper at 20 C
    report = {}
    for k in VARIANTS:
        out, ret = [windows[k][leg] for leg in ("out", "return")]
        harness = (
            stack["origin_same_access_trial"] if k == "origin" else stack[k]["wires"]
        )
        length = sum(harness["lengths"])
        span = out["span"] + ret["span"]
        report[k] = dict(
            cap_to_pad_xy_sum_mm=rnd(span),
            external_polyline_sum_mm=rnd(length),
            external_mOhm=rnd(1000 * sheet * length / wire_area),
        )
        if not (out["width"] and ret["width"]):
            continue
        for label, legs in [
            ("cart", ("out", "return")),
            ("pack", ("pack", "negative")),
        ]:
            vals = [windows[k][i] for i in legs]
            squares = sum(v["surface"] / v["width"] for v in vals)
            # No barrels, contact resistance, transition necks, planes, current spreading or heat.
            report[k][label] = dict(
                sum_surface_mm=rnd(sum(v["surface"] for v in vals)),
                trial_35um_mOhm=rnd(sheet * 1000 * squares / 0.035),
                trial_18um_mOhm=rnd(sheet * 1000 * squares / 0.018),
            )
    Path("sensitivity.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    sites = {k: load(k + "/readback.json")["sites"] for k in VARIANTS}
    bodies = {k: body(k) for k in VARIANTS}
    inventory()
    links()
    power_budget()
