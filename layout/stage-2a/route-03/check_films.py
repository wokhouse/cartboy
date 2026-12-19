"""Check four KiCad 10 plots against independent terminal data. No fab outputs."""

import argparse
import collections
import csv
import itertools
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import shapely as sh
from shapely import LineString, Point, Polygon, box

LAYERS = ("F", "In1", "In2", "B")


def xml(path):
    r = ET.parse(path).getroot()
    for e in r.iter():
        e.tag = e.tag.split("}")[-1]
    return r


def xy(h, x="x", y="y"):
    return (round(float(h.get(x)) - 130, 6), round(-float(h.get(y)) - 85, 6))


def index(folder):
    doc = xml(folder / "copper.xml")
    spans = {
        l.get("name"): l.find("Span").attrib
        for l in doc.findall(".//Layer")
        if l.get("layerFunction") in ("DRILL", "ROUT")
    }
    assert len(spans) == 2 and all(
        v == {"fromLayer": "F.Cu", "toLayer": "B.Cu"} for v in spans.values()
    )
    terminals = {}
    holes = []
    lines = collections.defaultdict(list)
    for lay in doc.findall(".//LayerFeature"):
        layer = lay.get("layerRef")
        if layer in spans:
            for s in lay.findall("Set"):
                for x in s:
                    kind = x.get("platingStatus")
                    net = s.get("net")
                    if x.tag == "Hole":
                        assert kind in ("NONPLATED", "VIA")
                        dia = float(x.get("diameter"))
                        pt = xy(x)
                        geom = Point(pt)
                        assert (kind == "VIA") == (dia == 0.3)
                    else:
                        assert (
                            x.tag == "SlotCavity"
                            and kind == "PLATED"
                            and float(x.find("Xform").get("rotation")) == 90
                        )
                        pt = xy(x.find("Location"))
                        ob = x.find("Oval")
                        dia = float(ob.get("height"))
                        a = (float(ob.get("width")) - dia) / 2
                        geom = LineString([(pt[0], pt[1] - a), (pt[0], pt[1] + a)])
                    assert bool(net) == (kind != "NONPLATED")
                    holes.append((pt, geom.buffer(dia / 2, quad_segs=32), kind, net))
        if layer not in {n + ".Cu" for n in LAYERS}:
            continue
        for s in lay.findall("Set"):
            if layer == "F.Cu":
                for p in s.findall("Pad"):
                    q = p.find("PinRef")
                    if q is not None:
                        key = q.get("componentRef") + "." + q.get("pin")
                        assert key not in terminals
                        terminals[key] = (xy(p.find("Location")), s.get("net"))
            for t in s.findall(".//Line"):
                assert (
                    layer in ("F.Cu", "B.Cu")
                    and t.find("LineDesc").get("lineEnd") == "ROUND"
                )
                w = float(t.find("LineDesc").get("lineWidth"))
                a, b = xy(t, "startX", "startY"), xy(t, "endX", "endY")
                dx, dy = [abs(x - y) for x, y in zip(a, b)]
                assert w >= 0.2 and min(dx, dy, abs(dx - dy)) < 1e-6 and a != b
                lines[s.get("net")].append((layer.split(".")[0], w, LineString([a, b])))
    assert (
        len(holes)
        == len({x[0] for x in holes})
        == len(doc.findall(".//SlotCavity")) + len(doc.findall(".//Hole"))
    )
    assert collections.Counter(h[2] for h in holes) == {
        "VIA": 156,
        "PLATED": 4,
        "NONPLATED": 3,
    }
    assert {k for k, (pt, n) in terminals.items() if n is None} == {
        "J2.PAD0",
        "J2.PAD1",
    }
    assert sum(map(len, lines.values())) == 783
    return terminals, holes, lines


def read_plot(path):
    """The plot uses mm and the upper-left corner of Edge.Cuts as (0,0)."""
    root = xml(path)
    positive = []
    drill = []
    flashes = []
    strokes = []
    for group in root:
        if group.tag in ("desc", "title"):
            continue
        assert group.tag == "g" and group.get("transform") in (
            None,
            "translate(0 0) scale(1 1)",
        )
        for e in group:
            assert not e.get("transform")
            attr = {
                k.strip(): v.strip()
                for x in (group.get("style", "") + ";" + e.get("style", "")).split(";")
                if ":" in x
                for k, v in [x.split(":")]
            }
            fill = attr.get("fill", "none") != "none"
            color = attr["fill" if fill else "stroke"]
            flash = True
            if e.tag == "circle":
                assert fill
                geom = Point(float(e.get("cx")), float(e.get("cy"))).buffer(
                    float(e.get("r")), quad_segs=32
                )
            else:
                assert e.tag == "path"
                d = e.get("d")
                nums = [float(q) for q in re.findall(r"-?\d+(?:\.\d+)?", d)]
                assert len(nums) % 2 == 0
                pts = list(zip(nums[::2], nums[1::2]))
                commands = "".join(re.findall("[A-Za-z]", d))
                if fill:
                    assert commands == "MZ" and attr["fill-rule"] == "evenodd"
                    geom = sh.make_valid(Polygon(pts))
                    if geom.geom_type == "GeometryCollection":
                        geom = sh.union_all(
                            [g for g in sh.get_parts(geom) if g.area > 0]
                        )
                else:
                    assert (
                        commands == "ML"
                        and len(pts) == 2
                        and attr["stroke-linecap"] == "round"
                    )
                    line = LineString(pts)
                    width = float(attr["stroke-width"])
                    geom = line.buffer(width / 2, quad_segs=32)
                    flash = False
                    if color != "#FFFFFF":
                        strokes.append((line, width))
            if color in ("#FFFFFF", "#000000"):
                drill.append(geom)
            else:
                assert color.startswith("#") and geom.area > 0
                positive.append(geom)
                if flash:
                    flashes.append(geom)
    return positive, drill, flashes, strokes


def expected(folder, model, pins):
    with (model / "terminals.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    grouped = collections.Counter(r["net"] for r in rows)
    mapped = {}
    for r in rows:
        key = {"P+": "P1", "P-": "P2"}.get(r["ref"], r["ref"]) + "." + r["pin"]
        assert key not in mapped
        mapped[key] = r["net"]
    sx = {}
    for n in xml(folder / "nets.xml").findall("./nets/net"):
        for p in n.findall("node"):
            key = p.get("ref") + "." + p.get("pin")
            assert key not in sx
            sx[key] = n.get("name")
    assert len(rows) == len(sx) == len(mapped) == 278 and set(sx) == set(mapped) == {
        k for k, v in pins.items() if v[1]
    }
    for k, n in sx.items():
        assert pins[k][1] == n, (k, n, pins[k])
        name = mapped[k]
        if grouped[name] == 1:
            assert n.startswith("unconnected-(") and n.endswith(
                "-Pad" + k.split(".")[1] + ")"
            )
        else:
            assert n == "/" + name
    assert len(set(sx.values())) == 71 and sum(v == 1 for v in grouped.values()) == 20


def drill_board(folder, holes, lines):
    negative = sh.union_all([h[1] for h in holes])
    copper = {}
    raw = {}
    inks = {}
    for l in LAYERS:
        pos, dr, flashes, tracks = read_plot(folder / f"Minimum-{l}_Cu.svg")
        raw[l] = pos
        assert (
            len(dr) == len(holes)
            and sh.symmetric_difference(sh.union_all(dr), negative).area < 0.00001
        ), l
        assert len(tracks) == 4 + sum(z == l for n in lines.values() for z, w, t in n)
        copper[l] = sh.union_all(pos).difference(negative)
        inks[l] = (flashes, tracks)
    assert copper["In1"].equals(copper["In2"])
    return copper, raw, inks, negative


def group(copper, holes, terminals):
    # Join geometric surfaces at actual plated bores, not by declared net.
    faces = {l: list(sh.get_parts(x)) for l, x in copper.items()}
    parent = {id(p): id(p) for ls in faces.values() for p in ls}

    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i

    def locate(l, pt):
        p = Point(pt)
        match = [g for g in faces[l] if g.covers(p)]
        assert len(match) == 1, (l, pt, len(match))
        return id(match[0])

    plated = {}
    via = {}
    for (x, y), g, kind, net in holes:
        if kind == "NONPLATED":
            continue
        # Sample the annulus just outside the right wall of the bore.
        a = (g.bounds[2] + 0.05, y)
        links = [locate(l, a) for l in LAYERS]
        for i in links[1:]:
            parent[root(i)] = root(links[0])
        plated[x, y] = links[0]
        via[(x, y)] = net
    owners = collections.defaultdict(set)
    components = collections.defaultdict(set)
    for k, (pt, n) in terminals.items():
        if pt in plated:
            t = plated[pt]
        else:
            if k == "U4.4":
                assert pt == (33.2, 10.66)  # KiCad anchor at the top of the annulus
            t = locate("F", pt)
        label = n or k
        owners[root(t)].add(label)
        components[label].add(root(t))
    shorts = [sorted(v) for v in owners.values() if len(v) > 1]
    opens = sorted(k for k, v in components.items() if len(v) > 1)
    if shorts or opens:
        return shorts, opens, None
    assert len(owners) == 73 and set(owners) == {root(k) for k in parent}, (
        "Unexpected floating copper"
    )
    for p, j in plated.items():
        assert owners[root(j)] == {via[p]}, (p, owners[root(j)], via[p])
    bynet = {l: collections.defaultdict(list) for l in LAYERS}
    for l in LAYERS:
        for g in faces[l]:
            bynet[l][next(iter(owners[root(id(g))]))].append(g)
    return (
        shorts,
        opens,
        {l: {n: sh.union_all(v) for n, v in d.items()} for l, d in bynet.items()},
    )


def route_path(lines, net, source, target):
    # Trace only the named positive trunk on the face. No branches as parallel width.
    graph = collections.defaultdict(list)
    for layer, w, g in lines[net]:
        if layer != "F":
            continue
        a, b = list(g.coords)
        graph[a].append((b, w, g.length))
        graph[b].append((a, w, g.length))
    queue = [(source, [])]
    seen = set()
    while queue:
        pt, path = queue.pop(0)
        if pt == target:
            return path
        if pt in seen:
            continue
        seen.add(pt)
        queue.extend((q, path + [(w, l)]) for q, w, l in graph[pt] if q not in seen)
    raise AssertionError((net, source, target))


def metrics(folder, model, write=False):
    pins, holes, lines = index(folder)
    expected(folder, model, pins)
    cu, _raw, ink, neg = drill_board(folder, holes, lines)
    shorts, opens, by = group(cu, holes, pins)
    assert not shorts and not opens, (shorts, opens)
    results = {}

    def save(k, v):
        results[k] = v

    save("terminal_groups", len({v[1] for v in pins.values() if v[1]}))
    save(
        "plated_vias_by_net",
        dict(
            sorted(collections.Counter(n for p, g, k, n in holes if k == "VIA").items())
        ),
    )
    save(
        "trace_count",
        dict(collections.Counter(l for net in lines.values() for l, w, t in net)),
    )
    print(
        "drilled plots: 278 numbered terminals in 71 groups; 2 isolated mechanical lands; 0 floating islands"
    )
    # Make an actual loss of one plating link test, without removing the surface rings.
    islands = list(sh.get_parts(by["F"]["/0"]))
    links = collections.defaultdict(set)
    ground_pads = collections.defaultdict(list)
    for (x, y), dr, kind, n in holes:
        if n != "/0":
            continue
        marker = Point(dr.bounds[2] + 0.05, y)
        assert all(by[l]["/0"].covers(marker) for l in LAYERS)
        owners = [i for i, g in enumerate(islands) if g.covers(marker)]
        assert len(owners) == 1
        links[owners[0]].add((x, y))
    assert len(links) == len(islands)
    for name, (p, n) in pins.items():
        if n != "/0" or p in set().union(*links.values()):
            continue
        owners = [i for i, g in enumerate(islands) if g.covers(Point(p))]
        assert len(owners) == 1
        ground_pads[owners[0]].append(name)
    assert all(len(sh.get_parts(by[l]["/0"])) == 1 for l in ["In1", "In2"])
    assert all(links[i] for i in ground_pads)
    losses = []
    for xy0 in set().union(*links.values()):
        lost = [
            k for i, keys in ground_pads.items() if not links[i] - {xy0} for k in keys
        ]
        if lost:
            losses += lost
    counts = {p: len(links[i]) for i, ls in ground_pads.items() for p in ls}
    # In-memory comparison: suppress the *plating* of ten specific second links.
    # Do not re-pour copper or change hole geometry in the control.
    secondary = {
        (1.86, 19.77),
        (27.08, 30.58),
        (23.16, 8.38),
        (18.855, 28.35),
        (7.47, 29.35),
        (21.36, 14.54),
        (34.06, 23.56),
        (5.78, 22.72),
        (26.62, 6.95),
        (32.24, 6.15),
    }
    assert secondary <= set().union(*links.values())
    reduced = {i: s - secondary for i, s in links.items()}
    assert all(reduced.values())
    newly_exposed = sorted(
        k
        for i, keys in ground_pads.items()
        if len(reduced[i]) == 1 and len(links[i]) > 1
        for k in keys
    )
    assert set(newly_exposed) == {
        "RN4.5",
        "RN4.6",
        "RN4.7",
        "R8.2",
        "R4.2",
        "R6.2",
        "R11.2",
        "R12.2",
        "U2.4",
        "RN2.5",
        "C12.2",
        "C2.2",
        "C3.2",
    }
    save("control_disable_ten_secondary_links_mm", sorted(secondary))
    save("ground_lands_improved_by_ten_links", newly_exposed)
    print(
        "ten secondary ground links remove",
        len(newly_exposed),
        "single-link dependencies at front lands",
    )
    save("local_ground_links", dict(sorted(counts.items())))
    save("single_link_sensitive_lands", sorted(losses))
    critical = [
        "J2.3",
        "U7.5",
        "U7.9",
        "U8.7",
        "U9.4",
        "U10.12",
        "R14.2",
        "R16.2",
        "R21.2",
        "R23.2",
        "P2.1",
        "U1.4",
        "U2.4",
        "U3.7",
        "U4.4",
        "U5.5",
        "U5.11",
        "U6.3",
        "U6.9",
        "U6.11",
        "R4.2",
        "R6.2",
        "R8.2",
        "R11.2",
        "R12.2",
        "RN1.7",
        "RN4.5",
        "RN4.6",
        "RN4.7",
        "RN2.5",
        "C1.2",
        "C2.2",
        "C3.2",
        "C6.2",
        "C9.2",
        "C10.2",
        "C11.2",
        "C12.2",
        "C13.2",
        "C14.2",
        "C15.2",
    ]
    assert min(counts[k] for k in critical) >= 2
    print(
        "ground: one plated link removed at a time;",
        len(critical),
        "selected lands retain plane access; exposed:",
        *sorted(losses),
    )
    # Areas from native F.Fab rectangles, nominal only.
    windows = {
        "U1": (21.85, 4.63, 23.35, 6.13),
        "U5": (8.65, 24.4, 10.65, 26.6),
        "U6": (9.65, 13.6, 12.15, 16.1),
        "L1": (24.6, 4.58, 26.6, 6.18),
        "L2": (1.60, 11.55, 8.60, 18.15),
    }
    for k, b in windows.items():
        a = box(*b)
        assert all(by[l]["/0"].covers(a) for l in ["In1", "In2"]), k
        if k.startswith("L"):
            assert not a.intersects(cu["B"])
    save("full_ground_projection_both_inner", list(windows))
    # KiCad's plotted lands and strokes include the plated slots on all layers.
    # Match by positive area, not by the centre of a drilled joint.
    mask = read_plot(folder / "Minimum-F_Mask.svg")[0]
    details = {}
    mask_idx = sh.STRtree(mask)
    for l in LAYERS:
        lands, strokes = ink[l]
        pieces = []
        for center, w in strokes:
            shape = center.buffer(w / 2, quad_segs=32)
            is_slot = any(
                kind == "PLATED" and hole.intersection(shape).area > 1e-8
                for pt, hole, kind, n in holes
            )
            pieces.append(("pad" if is_slot else "track", shape))
        pieces.extend(
            (
                "via"
                if abs(g.area - math.pi * 0.3**2) < 0.001
                else "plane"
                if l.startswith("In")
                else "pad",
                g,
            )
            for g in lands
        )
        samples = []
        drill_gap = 1e3
        mask_gap = 1e3
        names = list(by[l])
        local = list(by[l].values())
        tree = sh.STRtree(local)
        for kind, piece in pieces:
            ns = [
                names[q]
                for q in tree.query(piece, predicate="intersects")
                if piece.intersection(local[q]).area > 1e-7
            ]
            assert len(ns) == 1, (l, kind, ns)
            samples.append((kind, ns[0], piece))
        # Bore-to-foreign-copper includes NPTH locators, excluding the hole's own net.
        for pt, hole, kind, n in holes:
            for i in tree.query(hole, predicate="dwithin", distance=1.0):
                if names[i] != n:
                    drill_gap = min(drill_gap, hole.distance(local[i]))
        for n, ss in lines.items():
            for ll, w, t in ss:
                if ll == l == "F":
                    strip = t.buffer(w / 2, quad_segs=32)
                    for idx in mask_idx.query(strip, predicate="dwithin", distance=1.0):
                        a = mask[idx]
                        if not a.intersects(by[l][n]):
                            mask_gap = min(mask_gap, strip.distance(a))
        d = {}
        for first, second in (("pad", "pad"), ("pad", "track"), ("track", "track")):
            left = [(n, p) for k, n, p in samples if k == first]
            right = [(n, p) for k, n, p in samples if k == second]
            if not left or not right:
                continue
            tree = sh.STRtree([p for n, p in right])
            best = 1e3
            for n, p in left:
                for i in tree.query(p, predicate="dwithin", distance=min(best, 5.0)):
                    z, g = right[i]
                    if z != n:
                        best = min(best, p.distance(g))
            if best < 1e3:
                d[first + "-" + second] = round(best, 6)
        d["drill-foreign"] = round(drill_gap, 6)
        if l == "F":
            d["mask-foreign-track"] = round(mask_gap, 6)
        details[l] = d
    save("plot_checks_mm", details)
    sections = {}
    for n, y in [("/pack", 4.779), ("/0", 5.981)]:
        sections[n] = round(
            by["F"][n].intersection(LineString([(22.40, y), (23.70, y)])).length, 6
        )
    sections["/sw"] = round(
        by["F"]["/sw"]
        .intersection(LineString([(23.551, 4.60), (23.551, 6.30)]))
        .length,
        6,
    )
    save("u1_face_just_outside_lands_mm", sections)
    assert sections["/sw"] >= 0.38 and min(sections["/pack"], sections["/0"]) > 0.73
    assert {n for n in by["B"]}.isdisjoint({"/sw", "/lx1", "/lx2", "/out", "/lead"})
    gap = by["F"]["/sw"].distance(by["F"]["/fb"])
    save("front_sw_fb_mm", round(gap, 6))
    assert gap > 0.44
    print(
        f"solid ground under U1 U5 U6 L1 L2 on both inner plots; SW to FB front edge gap {gap:.4f} mm"
    )
    # Film resolution is 0.0001 mm. The circular approximation and rounding are not a process tolerance.
    outline = box(1.6, 1.6, 44.4, 38.4).buffer(1.6, quad_segs=128)
    via_mask = min(h.distance(m) for _, h, k, _ in holes if k == "VIA" for m in mask)
    assert via_mask > 0
    save("min_via_bore_to_mask_opening_mm", round(via_mask, 6))
    plane = by["In1"]["/0"]
    save("inner_ground_mm2_each", round(plane.area, 5))
    metrics = {}
    for l in LAYERS:
        close = min(
            (a.distance(b), n, m)
            for (n, a), (m, b) in itertools.combinations(by[l].items(), 2)
        )
        edge = cu[l].distance(outline.exterior)
        assert outline.covers(cu[l]) and edge > 0.499 and close[0] > 0.199, (
            l,
            edge,
            close,
        )
        metrics[l] = {
            "min_mm": round(close[0], 6),
            "nets": list(close[1:]),
            "to_edge_mm": round(edge, 6),
        }
    save("different_net_gaps", metrics)
    # Count all straight centerline lengths in the current path, including their in-land portions.
    paths = {}
    for n, k, z in [
        ("/pack", "J2.1", "U1.6"),
        ("/sw", "U1.5", "L1.1"),
        ("/out", "L1.2", "U7.1"),
        ("/out", "L1.2", "U7.2"),
        ("/lead", "U7.7", "P1.1"),
        ("/lead", "U7.8", "P1.1"),
        ("/lx1", "U6.4", "L2.1"),
        ("/lx2", "U6.2", "L2.2"),
    ]:
        pp = route_path(lines, n, pins[k][0], pins[z][0])
        length = sum(d for w, d in pp)
        squares = sum(d / w for w, d in pp)
        paths[k + " to " + z] = {
            "length_mm": round(length, 5),
            "min_width_mm": min(w for w, d in pp),
            "max_width_mm": max(w for w, d in pp),
            "strip_mohm_35um": round(1.724e-8 / 35e-6 * 1000 * squares, 5),
        }
    save("front_paths", paths)
    print("strip screen at 35 um, no joint, via or return allowance:")
    for k, r in paths.items():
        print(
            k, "{:.3f} mm; {:.2f} to {:.2f} mm; {:.3f} mohm".format(*tuple(r.values()))
        )
    with (model.parent / "minimum-01/limits.csv").open() as f:
        upper = next(r for r in csv.DictReader(f) if r["level"] == "high")
    ip = float(upper["max_a"]) + 0.00025
    rise = {
        str(um): round(
            (ip / (0.048 * (0.38 * um * 0.001 / (0.0254**2)) ** 0.725)) ** (1 / 0.44), 3
        )
        for um in (25, 35, 70)
    }
    save("isolated_0.38mm_external_strip_sensitivity_K", rise)
    save(
        "ideal_bank_uJ_nominal_C_at_high_corner",
        round(0.5 * 20 * float(upper["max_v"]) ** 2, 3),
    )
    # Bounds for the SVG/IPC registration: distinguish signal vias from drill clearances.
    for n, ss in lines.items():
        envelope = {l: by[l][n].buffer(0.0002) for l in {x[0] for x in ss}}
        for l, w, s in ss:
            rem = s.buffer(w / 2, quad_segs=32).difference(neg)
            assert rem.area > 0 and rem.difference(envelope[l]).area < 1e-7, (n, s)
    if write:
        (folder / "measurements.json").write_text(
            json.dumps(results, indent=2, sort_keys=True) + "\n"
        )
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("model", type=Path)
    p.add_argument("--refill", type=Path)
    args = p.parse_args()
    assert __debug__
    m = metrics(args.folder, args.model, True)
    if args.refill:
        assert metrics(args.refill, args.model) == m
        for l in LAYERS:
            name = f"Minimum-{l}_Cu.svg"
            a, b = (read_plot(folder / name) for folder in [args.folder, args.refill])
            assert all(sh.union_all(a[i]).equals(sh.union_all(b[i])) for i in (0, 1)), l
        print("saved and re-filled copper and opening geometry agree")
