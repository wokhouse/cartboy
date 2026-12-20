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
                assert w >= 0.16 and min(dx, dy, abs(dx - dy)) < 1e-6 and a != b
                lines[s.get("net")].append((layer.split(".")[0], w, LineString([a, b])))
    assert (
        len(holes)
        == len({x[0] for x in holes})
        == len(doc.findall(".//SlotCavity")) + len(doc.findall(".//Hole"))
    )
    assert collections.Counter(h[2] for h in holes) == {
        "VIA": 366,
        "PLATED": 4,
        "NONPLATED": 3,
    }
    assert {k for k, (pt, n) in terminals.items() if n is None} == {
        "J2.PAD0",
        "J2.PAD1",
    }
    assert sum(map(len, lines.values())) == 1923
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
                assert pt == (32.1, 9.11)  # KiCad anchor at the top of the annulus
            t = locate("F", pt)
        label = n or k
        owners[root(t)].add(label)
        components[label].add(root(t))
    shorts = [sorted(v) for v in owners.values() if len(v) > 1]
    opens = sorted(k for k, v in components.items() if len(v) > 1)
    if shorts or opens:
        return shorts, opens, None
    assert len(owners) == 103 and set(owners) == {root(k) for k in parent}, (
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
