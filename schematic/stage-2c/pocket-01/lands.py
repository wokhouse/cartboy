"""Read-only package contact checks, executed using the installed KiCad MCP Python."""

from collections import defaultdict
from pathlib import Path

from kicad_mcp import sexpr as sx

from scope import BASE, HERE, P, design

get = sx.get_first


def xy(field):
    return tuple(float(i) for i in field[1:3])


def footprint(s):
    lib, part = s.split(":")
    d = HERE / (lib + ".pretty")
    if not d.is_dir():
        d = Path("/usr/share/kicad/footprints") / d.name
    return d / (part + ".kicad_mod")


def groups(path):
    lands = defaultdict(list)
    for k in sx.get_all(sx.load_file(path), "pad"):
        if not k[1]:
            continue
        lands[str(k[1])].append((xy(get(k, "at")), xy(get(k, "size"))))
    return dict(lands)


def main():
    parts, nets, _ = design()
    total = 0
    for r, part in parts.items():
        path = footprint(part["footprint"])
        lands = groups(path)
        scope = {p for ref, p in nets if r == ref}
        assert lands.keys() == scope, (r, "pin/pad", lands.keys() ^ scope)
        total += sum(len(g) for g in lands.values())
        if path.parent.parent == HERE and r != "U7":
            orig = (
                BASE / "layout/stage-2a/vape-14"
                if path.parent.name == "Trial65.pretty"
                else P
            )
            assert groups(orig / path.parent.name / path.name) == lands, r
    uart = groups(footprint(parts["U7"]["footprint"]))
    for p in range(1, 9):
        assert uart[str(p)] == [
            (
                (-1.55 if p <= 4 else 1.55, -0.75 + 0.5 * (p - 1 if p <= 4 else 8 - p)),
                (0.85, 0.3),
            )
        ]
    flex = groups(footprint(parts["J2"]["footprint"]))
    assert len(flex["MP"]) == 2
    assert [flex[str(p)][0][0][0] for p in range(1, 31)] == [
        -7.25 + 0.5 * i for i in range(30)
    ]
    assert len({flex[str(p)][0][0][1] for p in range(1, 31)}) == 1
    print(
        len(parts),
        "references with matching pad sets,",
        total,
        "numbered lands including repeats. Pin 1 at local x = -7.25 mm.",
    )


if __name__ == "__main__":
    main()
