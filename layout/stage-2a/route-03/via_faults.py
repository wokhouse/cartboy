"""Remove one plating path from the actual exported copper, leaving the holes in place."""

import collections
import sys
from pathlib import Path

import shapely as sh
from shapely import Point, box

import check_films as films


def check(folder):
    pins, holes, lines = films.index(folder)
    copper, *_ = films.drill_board(folder, holes, lines)
    short, opens, by = films.group(copper, holes, pins)
    assert not short and not opens

    def graph(net, cut=None):
        faces = {
            layer: list(
                sh.get_parts(
                    poly[net].difference(cut)
                    if cut is not None and layer == "B"
                    else poly[net]
                )
            )
            for layer, poly in by.items()
            if net in poly
        }

        def node(layer, xy):
            p = Point(xy)
            ids = [i for i, g in enumerate(faces[layer]) if g.covers(p)]
            assert len(ids) == 1, (net, layer, xy, ids)
            return layer, ids[0]

        pads = {k: node("F", pt) for k, (pt, n) in pins.items() if n == net}
        barrels = {
            pt: [node(layer, (hole.bounds[2] + 0.05, pt[1])) for layer in faces]
            for pt, hole, kind, n in holes
            if kind == "VIA" and n == net
        }

        def connected(lost, source):
            reach = {pads[source]}
            while True:
                more = reach.copy()
                for pt, ends in barrels.items():
                    if pt != lost and reach.intersection(ends):
                        more.update(ends)
                if more == reach:
                    break
                reach = more
            return {k for k, item in pads.items() if item in reach}

        return barrels, connected

    findings = collections.defaultdict(list)
    total = 0
    for net, pin in [
        ("usb", "U5.10"),
        ("cc1", "J1.4"),
        ("cc2", "J1.10"),
        ("clear", "U8.1"),
        ("window", "U7.3"),
    ]:
        barrels, connected = graph("/" + net)
        good = connected(None, pin)
        for xy in barrels:
            total += 1
            seen = connected(xy, pin)
            if seen != good:
                findings[net].append((xy, sorted(good - seen)))
            if net == "usb":
                if seen & {"J1.2", "J1.11"}:
                    assert seen & {"R7.1", "R15.1"}, (xy, seen)
            elif net == "cc1":
                assert seen & {"U3.10", "U10.4"}, (xy, seen)
            elif net == "cc2":
                assert seen & {"U3.11", "U10.6"}, (xy, seen)
            elif net == "clear":
                assert seen == good, (xy, seen)
            else:
                assert seen & {"R21.1", "U9.5"}, (xy, seen)
        if net == "usb":
            assert (20.68, 29.5) in barrels
            loss = connected((20.68, 29.5), pin)
            assert "R15.1" in loss and "R7.1" not in loss
            # Sever the original back trunk and retain the second branch.
            _, cut = graph("/usb", box(19.05, 29.18, 19.15, 29.82))
            loss = cut(None, pin)
            assert "R15.1" in loss and "R7.1" not in loss
            # Separate stress: cut the first branch and open the other divider via. The test must fail.
            _, twice = graph("/usb", box(19.05, 29.18, 19.15, 29.82))
            assert not twice((39.175, 37.55), pin) & {"R7.1", "R15.1"}
    print("single-barrel tests:", total, "; lost endpoints by net:", dict(findings))
    return total


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    check(Path(sys.argv[1]))
