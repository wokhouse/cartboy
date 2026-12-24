from shapely import Point, LineString, union_all
from shapely.ops import nearest_points


def loss(line, metal, exits):
    return (
        line.difference(union_all([Point(v).buffer(0.65, quad_segs=40) for v in exits]))
        .difference(metal)
        .length
    )


def slot(w, travel):
    return round(w + travel, 6), w >= 0.5 and travel >= w - 1e-7


def room(point, metal, r, offset):
    return point.distance(metal) - r - offset


def edge(a, b):
    x, y = [(z + w) / 2 for z, w in zip(a, b)]
    side = min(x, 34.5 - x) < min(y, 56.5 - y)
    return "parallel" if side == (abs(a[0] - b[0]) < abs(a[1] - b[1])) else "normal"


def parallel(a, b):
    if min(a.length, b.length) < 1e-8:
        return False
    (x, y), (X, Y) = a.coords
    (u, v), (U, V) = b.coords
    if abs((X - x) * (V - v) - (Y - y) * (U - u)) > 1e-8:
        return False
    d = lambda x1, y1: ((x1 - x) * (X - x) + (y1 - y) * (Y - y)) / a.length
    o, p = sorted([d(u, v), d(U, V)])
    t = min(a.length, p) - max(0, o)
    if t < 1e-7:
        return False
    return t


def gap(a, b, w, v, m):
    d = a.distance(b) - (w + v) / 2
    if d < 1e-6 or d >= 0.25 - 1e-7:
        return None
    t = parallel(a, b) if a.geom_type == b.geom_type == "LineString" else False
    if t:
        lo, hi = sorted(a.project(Point(p)) for p in b.coords)
        p = a.interpolate((lo + hi) / 2)
        q = b.interpolate(b.project(p))
    else:
        p, q = nearest_points(a, b)
    c = LineString([p, q])
    seg = LineString([c.interpolate(w / 2), c.interpolate(c.length - v / 2)])
    if seg.length < 1e-7:
        return None
    inside = LineString(
        [seg.interpolate(0.04, normalized=True), seg.interpolate(0.96, normalized=True)]
    )
    if not m.disjoint(inside):
        return None
    return (d, seg.centroid.x, seg.centroid.y, float(t))
