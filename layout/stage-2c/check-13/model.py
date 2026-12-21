"""FXL0630 · block proxy from cjiang FXL series p.5; nominal ends, maximum height."""

import cadquery as cq


def block(w, d, h, x, y, z):
    return cq.Workplane("XY").box(w, d, h).translate((x, y, z + h / 2))


def create():
    group = cq.Assembly(name="FXL0630")
    # Board at 90 degrees: local Y runs between the two 3 mm wide end terminals.
    group.add(
        block(6.6, 7, 2.90, 0, 0, 0.1).edges("|Z").fillet(0.34),
        name="case",
        color=cq.Color(0.248, 0.245, 0.256),
    )
    for i, y in [(1, -2.70), (2, 2.70)]:
        group.add(
            block(3, 1.6, 0.1, 0, y, 0),
            name=f"end_{i}",
            color=cq.Color(0.72, 0.72, 0.72),
        )
    group.export("Shapes/FXL0630.step")


def bounds(s):
    a = s.BoundingBox()
    return tuple(round(v, 4) for v in (a.xmin, a.ymin, a.zmin, a.xmax, a.ymax, a.zmax))


if __name__ == "__main__":
    create()
    a = cq.importers.importStep("Shapes/FXL0630.step").val()
    assert bounds(a) == (-3.3, -3.5, 0, 3.3, 3.5, 3)
    assert sorted(bounds(s) for s in a.Solids() if s.BoundingBox().zmin < 0.01) == [
        (-1.5, -3.5, 0, 1.5, -1.9, 0.1),
        (-1.5, 1.9, 0, 1.5, 3.5, 0.1),
    ]
