"""Check four KiCad 10 plots against independent terminal data. No fab outputs."""

import collections
import re
import xml.etree.ElementTree as ET

import shapely as sh
from shapely import LineString, Point, Polygon

LAYERS = ("F", "In1", "In2", "B")


def xml(path):
    r = ET.parse(path).getroot()
    for e in r.iter():
        e.tag = e.tag.split("}")[-1]
    return r


def xy(h, x="x", y="y"):
    return (round(float(h.get(x)) - 100, 6), round(-float(h.get(y)) - 35, 6))


import csv
import json
import sys
from itertools import product
from pathlib import Path

from shapely import box


def index(folder):
    doc = xml(folder / "copper.xml")
    sch = xml(folder / "actual.xml")
    expected = {}
    for n in sch.findall("./nets/net"):
        for p in n.findall("node"):
            key = p.get("ref"), p.get("pin")
            assert key not in expected
            name = n.get("name")
            if key[0] == "U1" and key[1] in ("40", "41", "42", "43"):
                assert name.startswith("unconnected-") and name.count("/") == 1
                name = name.replace("/", "{slash}")
            expected[key] = name
    assert len(expected) == 347 and len(set(expected.values())) == 87
    tools = [
        l
        for l in doc.findall(".//Layer")
        if l.get("layerFunction") in ("DRILL", "ROUT")
    ]
    assert len(tools) == 2
    assert all(
        t.find("Span").attrib == {"fromLayer": "F.Cu", "toLayer": "B.Cu"} for t in tools
    )
    spans = {t.get("name") for t in tools}
    terminals = {}
    holes = []
    lines = collections.defaultdict(list)
    seen = collections.Counter()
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
                            and x.find("Xform") is None
                        )
                        pt = xy(x.find("Location"))
                        ob = x.find("Oval")
                        dia = float(ob.get("height"))
                        a = (float(ob.get("width")) - dia) / 2
                        geom = LineString([(pt[0] - a, pt[1]), (pt[0] + a, pt[1])])
                    assert bool(net) == (kind != "NONPLATED")
                    holes.append((pt, geom.buffer(dia / 2, quad_segs=32), kind, net))
        if layer not in {l + ".Cu" for l in LAYERS}:
            continue
        for s in lay.findall("Set"):
            name = s.get("net")
            for p in s.findall("Pad"):
                q = p.find("PinRef")
                if q is None:
                    continue
                r, pin = q.get("componentRef"), q.get("pin")
                if layer != "F.Cu":
                    assert (
                        r == "J4" and pin in ("13", "14", "15", "16") and name == "GND"
                    )
                    assert xy(p.find("Location")) in {
                        (6.29, 93.675),
                        (6.29, 102.325),
                        (2.11, 93.675),
                        (2.11, 102.325),
                    }
                    continue
                key = r, pin
                if name is None:
                    assert r == "SW1" and pin in ("PAD0", "PAD1", "PAD4", "PAD5")
                else:
                    assert name == expected[key], (key, name, expected.get(key))
                    seen[key] += 1
                site = (r, pin, xy(p.find("Location")))
                assert site not in terminals
                terminals[site] = (site[2], name)
            for t in s.findall(".//Line"):
                assert (
                    layer in ("F.Cu", "B.Cu")
                    and t.find("LineDesc").get("lineEnd") == "ROUND"
                )
                w = float(t.find("LineDesc").get("lineWidth"))
                a, b = xy(t, "startX", "startY"), xy(t, "endX", "endY")
                dx, dy = map(abs, (a[0] - b[0], a[1] - b[1]))
                assert w >= 0.16 and min(dx, dy, abs(dx - dy)) < 1e-6 and a != b, (
                    a,
                    b,
                    w,
                )
                lines[name].append((layer.split(".")[0], w, LineString([a, b])))
    assert (
        len(holes)
        == len({h[0] for h in holes})
        == len(doc.findall(".//Hole")) + len(doc.findall(".//SlotCavity"))
    )
    assert collections.Counter(h[2] for h in holes) == {
        "VIA": 200,
        "PLATED": 4,
        "NONPLATED": 8,
    }
    assert (
        set(seen) == set(expected)
        and sum(seen.values()) == 381
        and len(terminals) == 385
    )
    assert {k: v for k, v in seen.items() if v > 1} == {
        ("U2", "15"): 9,
        ("J5", "SH"): 4,
        **{("J" + str(i), "MP"): 2 for i in range(1, 4)},
        **{("SW" + str(i), str(j)): 2 for i in range(2, 12) for j in "12"},
    }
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
                    if color not in ("#FFFFFF", "#000000"):
                        strokes.append((line, width))
            if color in ("#FFFFFF", "#000000"):
                drill.append(geom)
            else:
                assert color.startswith("#") and geom.area > 0
                positive.append(geom)
                if flash:
                    flashes.append(geom)
    return positive, drill, flashes, strokes


def drill_board(folder, holes, lines):
    negative = sh.union_all([h[1] for h in holes])
    copper = {}
    features = {}
    for l in LAYERS:
        pos, dr, flashes, tracks = read_plot(folder / f"Pocket-{l}_Cu.svg")
        assert (
            len(dr) == len(holes)
            and sh.symmetric_difference(sh.union_all(dr), negative).area < 0.00001
        ), l
        assert len(tracks) == 4 + sum(z == l for n in lines.values() for z, w, t in n)
        copper[l] = sh.union_all(pos).difference(negative)
        features[l] = flashes
    return copper, features, negative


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
            t = locate("F", pt)
        label = n or k[0] + "." + k[1]
        owners[root(t)].add(label)
        components[label].add(root(t))
    shorts = [sorted(v) for v in owners.values() if len(v) > 1]
    opens = sorted(k for k, v in components.items() if len(v) > 1)
    if shorts or opens:
        return shorts, opens, None
    assert len(owners) == 91 and set(owners) == {root(k) for k in parent}, (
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


def keys(terminals):
    expected = ["UP", "DOWN", "LEFT", "RIGHT", "A", "B", "SELECT", "START"]
    lookup = {(r, i): name for (r, i, pt), (pt, name) in terminals.items()}
    actual = []
    for j, pin in enumerate((4, 5, 7, 8, 9, 10, 14, 15)):
        sw = "SW" + str(j + 2)
        rn = "RN" + str(1 + j // 4)
        assert lookup[sw, "2"] == "GND" and lookup[rn, str(1 + j % 4)] == "SYS_3V3"
        assert (
            lookup["U1", str(pin)] == lookup[rn, str(8 - j % 4)] == "KEY_" + expected[j]
        )
        actual.append(lookup[sw, "1"])
    for chord in product((0, 1), repeat=8):
        low = {k for k, x in zip(actual, chord) if x}
        assert low == {"KEY_" + key for key, x in zip(expected, chord) if x}
    return 2 ** len(actual)


def inspect_board(folder):
    terminals, holes, lines = index(folder)
    copper, _features, negative = drill_board(folder, holes, lines)
    for pt, shape, kind, net in holes:
        if kind != "NONPLATED":
            continue
        for layer in LAYERS:
            gap = shape.distance(copper[layer])
            if layer == "F" and pt in {(5.79, 95.11), (5.79, 100.89)}:
                assert 0.23 < gap < 0.25
            else:
                assert gap >= 0.25, (layer, pt, gap)
    shorts, opens, by = group(copper, holes, terminals)
    assert not shorts and not opens, (shorts, opens)
    assert all(by[l][n].area > 12000 for l, n in [("In1", "GND"), ("In2", "SYS_3V3")])
    with (folder / "pos.csv").open() as f:
        loc = list(csv.DictReader(f))
    with (folder / "parts.csv").open() as f:
        parts = {p["ref"]: p for p in csv.DictReader(f) if p["fit"] == "fit"}
    assert len(loc) == len(parts) == 84 and {p["Ref"] for p in loc} == set(parts)
    assert all(
        p["Side"] == "top"
        and p["Package"] == parts[p["Ref"]]["footprint"].split(":")[1]
        and p["Val"] == parts[p["Ref"]]["value"]
        for p in loc
    )
    paste, _, ap, strokes = read_plot(folder / "Pocket-F_Paste.svg")
    assert not strokes and len(ap) == len(paste) == 387
    assert not read_plot(folder / "Pocket-B_Paste.svg")[0]
    printed = sh.union_all(paste)
    assert all(
        not printed.covers(Point(pt)) for (r, i, pt) in terminals if r.startswith("TP")
    )
    assert all(
        any(printed.distance(Point(pt)) < 0.5 for r, i, pt in terminals if r == name)
        for name in parts
    )
    allcu = sh.union_all(list(copper.values()))
    edge = box(6, 6, 90, 130).buffer(6, quad_segs=64)
    assert edge.contains(allcu) and edge.exterior.distance(allcu) >= 0.499
    active_names = {
        n for _, n in terminals.values() if n and not n.startswith("unconnected-")
    }
    assert active_names.issubset(lines.keys()) and len(active_names) == 60
    assert {n for n, groups in lines.items() if n.startswith("unconnected-")} == {
        "unconnected-(J1-MT-PadMP)",
        "unconnected-(J3-MT-PadMP)",
    }
    data_pair = {"USB_N", "USB_P", "LINK_N", "LINK_P", "USB_DM", "USB_DP"}
    routes = {
        key.split("/")[-1]: seq
        for key, seq in lines.items()
        if key.split("/")[-1] in data_pair
    }
    assert set(routes) == data_pair
    for n, segments in routes.items():
        for layer, width, seg in segments:
            assert layer == "F" and by["In1"]["GND"].covers(seg.buffer(width / 2)), (
                n,
                seg.wkt,
            )
    metrics = {
        "usb_traces_over_ground": len(routes),
        "size_mm": [96, 136],
        "front_sites": len(loc),
        "functional_nets": len(active_names),
        "numbered_lands": sum(bool(n) for _, n in terminals.values()),
        "schematic_terminals": len(
            {(r, i) for (r, i, x), (pt, n) in terminals.items() if n}
        ),
        "key_combinations": keys(terminals),
        "vias": sum(h[2] == "VIA" for h in holes),
        "segments": sum(map(len, lines.values())),
        "paste_to_bore_mm": round(printed.distance(negative), 4),
        "edge_to_copper_mm": round(edge.exterior.distance(allcu), 4),
        "front_apertures": len(paste),
        "copper_mm2": {k: round(v.area, 4) for k, v in copper.items()},
        "tracks_mm": {},
    }
    for net, tracks in sorted(lines.items()):
        if net in (
            "SPI_SCK",
            "SPI_MOSI",
            "CARD_MISO",
            "CORE_LX",
            "/XIN",
            "/XOUT",
            "/XTAL_RET",
            "BUS_MOSI",
            "USB_DM",
            "USB_DP",
            "/05    USB-C/LINK_P",
            "/05    USB-C/LINK_N",
            "/05    USB-C/USB_N",
            "/05    USB-C/USB_P",
            "BUS_SCK",
            "/03    Display and audio/SPK_P",
            "/03    Display and audio/SPK_N",
        ):
            metrics["tracks_mm"][net] = {
                "length": round(sum(g.length for l, w, g in tracks), 4),
                "vias": sum(n == net for pt, g, t, n in holes),
            }
    return {
        "copper": copper,
        "holes": holes,
        "terminals": terminals,
        "metrics": metrics,
    }


if __name__ == "__main__":
    saved, refill = [inspect_board(Path(d)) for d in sys.argv[1:]]
    assert (
        saved["metrics"] == refill["metrics"]
        and saved["terminals"] == refill["terminals"]
    )
    for l in LAYERS:
        assert (
            saved["copper"][l].symmetric_difference(refill["copper"][l]).area < 1e-7
        ), l
    print(json.dumps(saved["metrics"], indent=2))
