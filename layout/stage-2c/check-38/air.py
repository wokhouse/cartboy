"""Verify the native air guide against both Gerber semicircles and the physical drill."""

import re
from shapely import Point


def split_ring(label, d):
    assert "%MOMM*%" in label and "%FSLAX46Y46*%" in label
    # KiCad 10 writes a native circle as two clockwise 180-degree arcs.
    pattern = (
        r"(?m)^D(\d+)\*\nX117655000Y-87810000D02\*\nG75\*\nG02\*\n"
        r"X113745000Y-87810000I-1955000J0D01\*\nG01\*\n"
        r"X113745000Y-87810000D02\*\nG75\*\nG02\*\n"
        r"X117655000Y-87810000I1955000J0D01\*\nG01\*\n"
    )
    a = re.findall(pattern, label)
    assert len(a) == 1 and label.count("G02*") == 2, (
        "air guide: expected two matching half arcs"
    )
    assert label.count("%ADD" + a[0] + "C,0.170000*%") == 1
    drill = (d / "drills/Pocket-NPTH.drl").read_text()
    assert (
        "METRIC" in drill
        and "T1C0.500\n" in drill
        and "\nT1\nX115.7Y-87.81\nT2\n" in drill
    )
    return re.sub(pattern, "", label)


def ring(f):
    assert f.data["circles"] == [["F", 15.7, 52.81, 1.955, 0.17]] and f.s == "F"
    _, x, y, r, width = f.data["circles"][0]
    ctr = Point(x, y)
    inner = r - width / 2
    outer = r + width / 2
    # Bound polygonization by enclosing the exact circle with a 1 micron guard.
    shape = ctr.buffer(outer, quad_segs=256).difference(
        ctr.buffer(inner, quad_segs=256)
    )
    assert shape.is_valid and len(shape.interiors) == 1
    gap = f.gap(shape)
    assert all(
        gap[k] >= v + 0.001
        for k, v in dict(edge=0.3, mask=0.15, drill=0.08, body=0.1, seat=0.05).items()
    ), gap
    assert inner - 1.8 >= 0.05
    ink = min(shape.distance(g) for _, g in f.words + f.lines)
    assert ink > 0.151, ink
    return shape, dict(
        center_mm=[x, y],
        stroke_mm=width,
        outer_diameter_mm=round(2 * outer, 4),
        inner_diameter_mm=round(2 * inner, 4),
        gap_to_drill_mm=round(inner - 0.25, 4),
        gap_to_seat_mm=round(inner - 1.8, 4),
        gap_to_other_ink_mm=round(ink, 5),
    )
