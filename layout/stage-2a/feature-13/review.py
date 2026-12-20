"""Audit independent plots and mechanical envelopes. Does not authorize production."""

import collections
import csv
import itertools
import json
import math
import re
import sys
from pathlib import Path

import shapely as sh
from contract import bare, check, parts
from films import LAYERS, drill_board, group, index, read_plot, xml
from shapely import LineString, Point, box
from surface import screen


def paste(root, mech):
    with (root / "pos.csv").open(newline="") as f:
        pos = list(csv.DictReader(f, strict=True))
    assert len(pos) == len(parts) and {r["Ref"] for r in pos} == set(parts)
    for r in pos:
        item = mech[r["Ref"]]
        assert (
            r["Side"] == "top"
            and r["Package"] == item["footprint"]
            and r["Val"] == item["value"]
        )
        assert (
            math.dist(item["at"], (float(r["PosX"]) - 130, -float(r["PosY"]) - 85))
            < 1e-5
        )
        assert float(r["Rot"]) == item["rotation"]
    holes = collections.defaultdict(list)
    for side in ("F", "B"):
        ref = None
        for line in (root / f"Minimum-{side}_Paste.gbr").read_text().splitlines():
            if line.startswith("%TO.C,"):
                ref = line[6:].split("*")[0]
            if line == "%TD*%":
                ref = None
            assert not line.startswith(("G36", "G37")) and not line.endswith("D01*"), (
                line
            )
            if not line.endswith("D03*"):
                continue
            assert side == "F" and ref in parts, (side, ref)
            m = re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", line)
            assert m, line
            holes[ref].append(
                [round(int(m[1]) / 1e6 - 130, 6), round(-int(m[2]) / 1e6 - 85, 6)]
            )
    assert set(holes) == set(parts)
    for r, sites in holes.items():
        assert sorted(mech[r]["paste"]) == sorted(sites), r
    assert not read_plot(root / "Minimum-B_Paste.svg")[0]
    apertures = read_plot(root / "Minimum-F_Paste.svg")[0]
    assert len(apertures) == sum(map(len, holes.values())) == 434
    assert len(holes["J1"]) == 12 and len(holes["U4"]) == 7
    return sh.union_all(apertures)


def ink(root, side):
    tree = xml(root / f"Minimum-{side}_Silkscreen.svg")
    items = {}
    dots = []
    for g in tree.findall("g"):
        if "#000000" in g.get("style", ""):
            continue  # drill overlay
        for dot in g.findall("circle"):
            dots.append(
                Point(float(dot.get("cx")), float(dot.get("cy"))).buffer(
                    float(dot.get("r"))
                )
            )
        for z in g.findall("g"):
            assert z.get("class") == "stroked-text" and not z.get("transform")
            name = z.findtext("desc")
            assert name not in items
            m = re.search(r"stroke-width:([0-9.]+)", g.get("style", ""))
            assert m
            width = float(m[1])
            assert width >= 0.15
            lines = []
            for p in z.findall("path"):
                d = p.get("d")
                assert "".join(re.findall("[A-Za-z]", d)) == "ML"
                x, y, u, v = map(float, re.findall(r"-?\d+(?:\.\d+)?", d))
                lines.append(LineString([(x, y), (u, v)]).buffer(width / 2))
            items[name] = sh.union_all(lines)
    assert len(dots) == (20 if side == "F" else 0)
    return items, dots


def closest(objects):
    gap, r, t = min(
        (objects[r].distance(objects[t]), r, t)
        for r, t in itertools.combinations(sorted(objects), 2)
    )
    return [round(gap, 5), r, t]


def geometry(mech, pins):
    bodies = {r: box(*item["body"]) for r, item in mech.items() if r in parts}
    yards = {r: box(*item["yard"]) for r, item in mech.items()}
    envelope = bodies.copy()
    lands = {}
    for r, item in mech.items():
        pads = []
        for number, (x, y), (w, h) in item["pads"]:
            if number:
                assert math.dist((x, y), pins[r + "." + number][0]) < 0.00001
            if r == "U4" and number == "4":
                pads.append(Point(x, y + 0.6).buffer(0.725))
                continue
            if item["rotation"] % 180:
                w, h = h, w
            pads.append(box(x - w / 2, y - h / 2, x + w / 2, y + h / 2))
        lands[r] = sh.union_all(pads)
        if r in parts:
            envelope[r] = sh.union_all([bodies[r], lands[r]])
    return bodies, yards, envelope, lands


def locator(mech):
    for ref, item in mech.items():
        part = parts.get(ref, {})
        yield [
            ref,
            part.get("block", "bare"),
            part.get("mpn", ""),
            part.get("code", ""),
            item["footprint"],
            *(str(v) for v in item["at"]),
            part.get("purpose", bare.get(ref)),
            str(item["rotation"]),
            "front" if ref in parts else "bare",
            "REVIEW ONLY",
        ]


def edge_clearance(mech):
    # Nominal bodies versus profile centerline, including all four rounded corners.
    profile = box(1.6, 1.6, 48.4, 42.4).buffer(1.6, quad_segs=128)
    assert {k for k, v in mech.items() if "body" in v} == set(parts)
    distances = {}
    for key in parts:
        body = box(*mech[key]["body"])
        if profile.covers(body):
            dist = body.distance(profile.boundary)
        else:
            dist = -max(Point(x, y).distance(profile) for x, y in body.exterior.coords)
        distances[key] = round(dist, 6)
    exceptions = {k: v for k, v in distances.items() if v < 2.5}
    assert exceptions == {"J1": -0.5}, exceptions
    return distances


def inspect(root):
    mech = json.loads((root / "geometry.json").read_text())
    sch = check(root / "nets.xml")
    pins, holes, lines = index(root)
    assert set(pins) == {r + "." + n for r, n in sch} | {"J2.PAD0", "J2.PAD1"}
    for (r, p), net in sch.items():
        assert pins[r + "." + p][1] == net
    cu, _raw, _inks, drills = drill_board(root, holes, lines)
    shorts, opens, by = group(cu, holes, pins)
    assert not shorts and not opens and by, (shorts, opens)
    assert all(len(sh.get_parts(by[l]["/0"])) == 1 for l in ("In1", "In2"))
    with Path(__file__).with_name("locator.csv").open(newline="") as f:
        assert list(csv.reader(f, strict=True))[1:] == list(locator(mech))
    bodies, yards, envelope, lands = geometry(mech, pins)
    paste_areas = paste(root, mech)
    assert paste_areas.distance(drills) > 0
    assert all(not paste_areas.intersects(lands[p]) for p in bare)
    assert not any(
        n in by["B"] for n in ("/sw", "/out", "/lead", "/rsock", "/fb", "/lx1", "/lx2")
    )
    for n, r, t in [
        ("pack", "J2.1", "U7.1"),
        ("drive_in", "U7.7", "U1.6"),
        ("sw", "U1.5", "L1.1"),
        ("out", "L1.2", "R22.1"),
        ("lead", "R22.2", "P1.1"),
        ("rsock", "P2.1", "R32.1"),
    ]:
        assert any(
            all(g.covers(Point(pins[k][0])) for k in [r, t])
            for g in sh.get_parts(by["F"]["/" + n])
        ), n
    # Non-saving fault controls on the actual drilled top. Deliberate wire cut, then a bypass.
    bad = {**cu, "F": cu["F"].difference(box(38.92, 2.30, 39.07, 4.58))}
    assert group(bad, holes, pins)[:2] == ([], ["/rsock"])
    bad = {**cu, "F": cu["F"].union(box(41.1, 4.20, 45.3, 4.40))}
    assert group(bad, holes, pins)[:2] == ([["/0", "/rsock"]], [])
    front, dots = ink(root, "F")
    rear, _ = ink(root, "B")
    mask = sh.union_all(read_plot(root / "Minimum-F_Mask.svg")[0])
    paint = sh.union_all(list(front.values()) + dots)
    back = sh.union_all(list(rear.values()))
    assert {
        "P+",
        "P-",
        *map(str, range(1, 8)),
        "AIR",
        "SELECT",
        "LED",
        "PACK",
        "USB",
        "+",
        "-",
    } <= set(front)
    for number in range(1, 8):
        x = front[str(number)].centroid
        nearest = min((x.distance(Point(pins[f"TP0{t}.1"][0])), t) for t in range(1, 8))
        assert nearest[1] == number and nearest[0] < 1.85
    cues = {}
    for r in parts:
        if r[0] not in "UQD":
            continue
        dd = [
            (g.centroid.distance(Point(pins[r + ".1"][0])), i)
            for i, g in enumerate(dots)
        ]
        distance, j = min(dd)
        assert j not in cues and distance < 1.7, r
        cues[j] = r
        assert all(
            dots[j].centroid.distance(Point(x)) > distance
            for k, x, _ in mech[r]["pads"]
            if k != "1"
        ), r
    others = {n: z for n, z in by["F"].items() if n not in ("J2.PAD0", "J2.PAD1")}
    loops = {}
    for ref in ("U1", "U5", "U6", "U7", "L1", "L2"):
        region = bodies[ref]
        loops[ref] = [
            round(100 * by[l]["/0"].intersection(region).area / region.area, 3)
            for l in ("In1", "In2")
        ]
    close = {}
    for a, b in [
        ("C1.1", "U1.6"),
        ("C10.1", "U5.10"),
        ("C11.1", "U5.1"),
        ("C12.1", "U5.2"),
        ("C13.1", "U6.5"),
        ("C14.1", "U6.8"),
        ("C15.1", "U6.1"),
        ("C18.1", "U9.5"),
        ("C6.1", "U3.6"),
        ("C9.1", "U4.3"),
        ("C16.1", "U7.4"),
        ("C17.1", "U8.14"),
        ("C19.1", "U10.3"),
        ("C22.1", "U11.14"),
        ("C24.1", "U12.3"),
        ("C33.1", "U15.3"),
        ("C34.1", "U16.14"),
        ("C35.1", "U17.14"),
        ("C36.1", "U18.6"),
    ]:
        assert pins[a][1] == pins[b][1]
        close[a + " to " + b] = round(math.dist(pins[a][0], pins[b][0]), 3)
    gnd = by["In1"]["/0"]
    assert gnd.equals(by["In2"]["/0"])
    returns = [(point, g, n) for point, g, kind, n in holes if n == "/0"]
    assert all(gnd.covers(Point(g.bounds[2] + 0.05, pt[1])) for pt, g, n in returns)
    # A pad retaining another barrel is not a claim about a cracked trace or failed joint.
    links = {}
    for island in sh.get_parts(by["F"]["/0"]):
        barrels = [
            pt
            for pt, g, n in returns
            if island.covers(Point(g.bounds[2] + 0.05, pt[1]))
        ]
        assert barrels
        for label, (point, n) in pins.items():
            if n == "/0" and (point in barrels or island.covers(Point(point))):
                links[label] = len(barrels)
    assert len(links) == sum(n == "/0" for xy, n in pins.values())
    prof = box(1.6, 1.6, 48.4, 42.4).buffer(1.6, quad_segs=128)
    stats = {
        "terminals": len(sch),
        "groups": len(set(sch.values())),
        "routed_nets": len(lines),
        "track_segments": sum(map(len, lines.values())),
        "drills": dict(collections.Counter(i[2] for i in holes)),
        "gnd_vias": sum(kind == "VIA" and n == "/0" for _, g, kind, n in holes),
        "gnd_area_each_mm2": round(gnd.area, 3),
        "profile_mm2": round(prof.area, 3),
        "ground_percent": round(100 * gnd.area / prof.area, 3),
        "body_ground_percent": loops,
        "front_return_links": dict(sorted(links.items())),
        "fitted_bodies_min_mm": closest(bodies),
        "body_land_union_min_mm": closest(envelope),
        "land_boxes_between_refs_mm": closest(lands),
        "courtyards_including_bare_mm": closest(yards),
        "nearest_plotted_front_nets_mm": closest(others),
        "min_copper_to_profile_mm": round(
            min(prof.boundary.distance(s) for s in cu.values()), 4
        ),
        "shunt_to_sensor_body_mm": round(bodies["R32"].distance(bodies["U4"]), 4),
        "usb_tail_to_bore_mm": round(
            min(
                g.distance(lands["J1"])
                for p, g, k, n in holes
                if k == "NONPLATED" and p[1] > 35
            ),
            4,
        ),
        "sensor_bore_to_ring_mm": round(
            next(g for p, g, k, n in holes if k == "NONPLATED" and p[1] < 35).distance(
                by["F"]["/0"]
            ),
            4,
        ),
        "paste_to_drill_mm": round(paste_areas.distance(drills), 4),
        "front_text_count": len(front),
        "front_ink_to_mask_mm": round(paint.distance(mask), 4),
        "front_ink_to_body_mm": round(
            paint.distance(sh.union_all(list(bodies.values()))), 4
        ),
        "ink_to_drill_mm": round(min(paint.distance(drills), back.distance(drills)), 4),
        "pad_centres_mm": close,
        "paste_flashes": {"front": 434, "rear": 0},
        "placements": {"front": len(parts), "rear": 0},
        "negative_controls": ["P2 trace open", "R32 bypass"],
    }
    stats.update(screen(root, mech, envelope, by))
    stats["body_setback_mm"] = edge_clearance(mech)
    # Keep the 0.25 mm screen. Report failures by hole (not a waiver).
    gaps = [(pt, k, paste_areas.distance(g)) for pt, g, k, _ in holes]
    stats["paste_screen_misses"] = [
        {"at": pt, "actual_mm": round(d, 5), "kind": k}
        for pt, k, d in sorted(gaps)
        if d < 0.25 - 1e-7
    ]
    assert all(k == "NONPLATED" or d >= 0.25 - 1e-7 for _, k, d in gaps)
    assert min(d for pt, k, d in gaps if k == "NONPLATED") >= 0.225
    assert {pt for pt, k, d in gaps if d < 0.25 - 1e-7} == {
        (32.1, 9.71),
        (8.71, 38.21),
        (14.49, 38.21),
    }
    assert all(v == [100.0, 100.0] for v in loops.values())
    assert stats["front_ink_to_mask_mm"] >= 0.2 and stats["ink_to_drill_mm"] >= 0.19
    assert stats["body_land_union_min_mm"][0] >= 0.65
    return cu, stats


if __name__ == "__main__":
    assert __debug__
    first, stats = inspect(Path(sys.argv[1]))
    if len(sys.argv) > 2:
        second, test = inspect(Path(sys.argv[2]))
        assert test == stats
        assert all(first[l].equals(second[l]) for l in LAYERS)
    print(json.dumps(stats, indent=2, sort_keys=True))
