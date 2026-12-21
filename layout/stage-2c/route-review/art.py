"""Unpopulated copper read from KiCad. Use layout colours, not solder-mask colours."""

import json
import subprocess
import sys
from html import escape
from pathlib import Path

bg = "#101823"
stock = "#1d2a38"
edge = "#81909d"
gold = "#af8c55"
ivory = "#f3d7a4"
colour = ["#7de2cb", "#a4bbfb", "#e3bfea", "#a1d5bc"]


def fmt(x):
    return str(round(x, 5))


def coords(p):
    return " ".join(",".join(map(fmt, t)) for t in p)


def path(rings, fill):
    return (
        f'<path fill="{fill}" fill-rule="evenodd" d="'
        + "".join("M" + coords(p) + "Z" for p in rings)
        + '"/>'
    )


def text(
    x, y, value, size, fill="#eff5f9", weight=400, align="start", face="DejaVu Sans"
):
    return f'<text x="{x}" y="{y}" font-family="{face}" fill="{fill}" font-weight="{weight}" font-size="{size}" text-anchor="{align}">{escape(str(value))}</text>'


def render(folder, l):
    data = json.loads((folder / "native.json").read_text())
    planes = json.loads((folder / "planes.json").read_text())
    pads = data["sites"]
    tracks = data["tracks"]
    c = colour[l]
    face = "F" if l == 0 else "B"
    a = [
        '<g stroke-linecap="round" stroke-linejoin="round">',
        f'<rect width="34.50" height="56.733333" fill="{stock}" stroke="{edge}" stroke-width=".04"/>',
    ]
    for n, k, p, holes in planes:
        if k == l:
            a.append(
                path(
                    [p, *holes],
                    ["#28404a", "#303e59", "#285056", "#385b54"][l]
                    if n == "GND"
                    else "#503e56",
                )
            )
    for n, k, w, p, q in sorted(tracks, key=lambda t: -t[2]):
        if l != k:
            continue
        ink = (
            "#efb062"
            if n in ["PACK", "SYS", "VBUS", "OUT", "SW", "LX1", "LX2", "CORE_LX"]
            else "#ffd9b0"
            if n in ["LINK_P", "LINK_N", "USB_P", "USB_N", "USB_DP", "USB_DM"]
            else c
        )
        a.append(
            f'<polyline points="{coords([p, q])}" fill="none" stroke="{ink}" stroke-width="{w}"/>'
        )
    holes = []
    for t in pads.values():
        for p in t["pads"]:
            if p["faces"] == "FB" or (l < 2 and face in p["faces"]):
                for poly in p["poly"]:
                    a.append(path(poly, ivory))
        for x, y, d in t["holes"]:
            holes.append(
                f'<polyline stroke="{bg}" points="{coords([x, y])}" stroke-width="{d}"/>'
            )
            if x == y:
                holes.append(
                    f'<circle cx="{x[0]}" cy="{x[1]}" r="{d / 2}" fill="{bg}"/>'
                )
    for n, k, w, (x, y), q in tracks:
        if k == 4:
            a.append(
                f'<circle cx="{x}" cy="{y}" r=".3" fill="{gold}"/><circle cx="{x}" cy="{y}" r=".15" fill="{bg}"/>'
            )
    a += holes + [
        f'<rect x="7.65" y="36.85" width="21.45" height="1.80" rx=".9" fill="{bg}" stroke="{edge}" stroke-width=".04"/>',
        "</g>",
    ]
    return "".join(a)


def export(name, body, W, H):
    img = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="{bg}"/>'
        + "".join(body)
        + "</svg>"
    )
    subprocess.run(["rsvg-convert", "-o", str(name)], input=img.encode(), check=True)


def pair(folder, version, rear=False):
    a = []
    for x, l, title in (
        [(60, 3, "In1.Cu"), (1000, 2, "In2.Cu")]
        if rear
        else [(60, 0, "front"), (1000, 1, "back")]
    ):
        a += [
            text(x, 68, title, 35, weight=600),
            text(x + 862, 67, version, 25, colour[l], 400, "end", "DejaVu Sans Mono"),
        ]
        a.append(
            f'<g transform="translate({x + (862.5 if l == 1 else 0)},103) scale({-25 if l == 1 else 25},25)">'
            + render(folder, l)
            + "</g>"
        )
    export(folder / ("inner.png" if rear else "copper.png"), a, 1922, 1580)


def compare(first, last):
    a = []
    for i, d in enumerate([first, last]):
        x = 60 + i * 940
        rep = json.loads((d / "report.json").read_text())
        v = rep["copper"]
        a += [
            text(x, 68, rep["revision"], 32, weight=600),
            text(
                x + 862,
                67,
                f"{v['segments']:,} segments   /   {v['vias']} vias",
                24,
                "#98ccc8",
                400,
                "end",
                "DejaVu Sans Mono",
            ),
        ]
        a.append(
            f'<g transform="translate({x},103) scale(25)">' + render(d, 0) + "</g>"
        )
    export(Path("compare.png"), a, 1922, 1580)


if __name__ == "__main__":
    one, two = map(Path, sys.argv[1:])
    pair(one, "2c.06")
    pair(two, "2c.07")
    pair(two, "2c.07", True)
    compare(one, two)
