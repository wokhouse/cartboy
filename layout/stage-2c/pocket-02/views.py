"""Draw the reopened part positions. Labels and trial spaces do not print on the board."""

import base64
import csv
import json
import math
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image


def rows(f):
    with open(f) as fd:
        return list(csv.DictReader(fd))


record = json.loads(Path("readback.json").read_text())
sites = record["sites"]
shapes = json.loads(Path("view-data.json").read_text())
parts = {r["ref"]: r for r in rows("parts.csv")}
blocks = rows("dimensions.csv")
color = [
    "#62e1bf",
    "#77c6ff",
    "#ffc071",
    "#dda1ff",
    "#fba8a2",
    "#5de2ea",
    "#ffce65",
    "#ffae66",
    "#b6d973",
    "#92b9ff",
    "#fbb5d1",
    "#ff907b",
    "#bfbbff",
]
ink = "#ecf4f8"
muted = "#a5bbca"
bg = "#0b141e"
slate = "#162733"
hair = "#354957"
copper = "#ffdc94"
note = "#b4d3e4"
white = "#ffffff"
tag = "#80e1c4"
svg = []
put = svg.append


def rect(x, y, w, h, fill, stroke="none", width=0, r=0, attrs=""):
    put(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" rx="{r}" {attrs}/>'
    )


def circ(x, y, r, fill, stroke="none", width=0, attrs=""):
    put(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" {attrs}/>'
    )


def txt(x, y, msg, f=24, color=ink, anchor="start", weight=400, mono=False, extra=""):
    face = "DejaVu Sans Mono" if mono else "DejaVu Sans"
    put(
        f'<text x="{x}" y="{y}" font-size="{f}" font-family="{face}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{escape(str(msg))}</text>'
    )


def line(x, y, u, v, color=hair, w=1, attrs=""):
    put(
        f'<path d="M{x},{y} L{u},{v}" fill="none" stroke="{color}" stroke-width="{w}" {attrs}/>'
    )


def start(w, h):
    svg.clear()
    put(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
    )
    rect(0, 0, w, h, bg)


def group(x, y, s):
    put(f'<g transform="translate({x} {y}) scale({s})">')


def end():
    put("</g>")


def finish(name, scale=1.4, write_svg=True, write_png=True):
    src = ("\n".join(svg + ["</svg>"]) + "\n").encode()
    if write_svg:
        Path(name + ".svg").write_bytes(src)
    if write_png:
        subprocess.run(
            ["rsvg-convert", "--zoom", str(scale), "-o", name + ".png"],
            input=src,
            check=True,
        )


def surround(a, pad=0):
    x, y, u, v = a
    return x - pad, y - pad, u - x + 2 * pad, v - y + 2 * pad


def badge(n, x, y, col):
    rect(x - 21, y - 19, 42, 38, col, r=7)
    txt(x, y + 8, f"{n:02}", 22, bg, "middle", 700, True)


def label(n, x, y, r):
    c = color[n - 1]
    p = sites[r]
    assert int(p["group"][:2]) == n
    u, v = p["xy"]
    assert math.dist((x, y), (u, v)) > 2
    line(x, y, u, v, c, 0.11)
    put(f'<g data-number="{n:02}">')
    rect(x - 2.1, y - 1.8, 4.2, 3.6, c, r=0.55)
    txt(x, y + 0.81, f"{n:02}", 2.17, bg, "middle", 700, True)
    end()


def drawpart(r, p, locator=False):
    n = int(p["group"][:2])
    c = color[n - 1]
    at = shapes[r]
    a = p["court"]
    cx, cy = p["xy"]
    title = f"{r}   /   {parts[r]['mpn'] or parts[r]['value']}   /   {p['group']}"
    put(f'<g data-ref="{r}" id="site-{r}"><title>{escape(title)}</title>')
    if locator:
        x, y, w, h = surround(a)
        rect(x, y, w, h, c, c, 0.035, 0.07, 'fill-opacity=".16"')
        x0 = x + w / 2
        y0 = y + h / 2
        rot = -90 if h > w * 1.2 else 0
        size = min(max(h, w) * 0.89 / (0.64 * len(r)), min(w, h) * 0.7, 1.15)
        txt(
            x0,
            y0 + size * 0.34,
            r,
            size,
            c,
            "middle",
            700,
            True,
            f'transform="rotate({rot} {x0} {y0})"',
        )
    else:
        for pad in p["pads"]:
            for poly in pad["poly"]:
                path = " ".join(
                    "M" + " L".join(f"{xx:.4f} {yy:.4f}" for xx, yy in ring) + " Z"
                    for ring in poly
                )
                put(f'<path d="{path}" fill="{copper}" fill-rule="evenodd"/>')
        if at["body"]:
            x, y, w, h = surround(at["body"])
            rect(x, y, w, h, c, bg, 0.055, min(0.27, 0.15 * w, 0.15 * h))
            if r.startswith("U") and min(w, h) > 2.3:
                rect(
                    x + 0.23,
                    y + 0.23,
                    w - 0.46,
                    h - 0.46,
                    bg,
                    r=0.11,
                    attrs='fill-opacity=".85"',
                )
                txt(
                    cx,
                    cy + 0.44,
                    r,
                    min(1.37, w / (0.65 * len(r) + 1.2)),
                    c,
                    "middle",
                    700,
                    True,
                )
            if r.startswith("SW") and r != "SW1":
                circ(cx, cy, 1.88, slate, bg, 0.1)
                key = {
                    "SW2": "↑",
                    "SW3": "↓",
                    "SW4": "←",
                    "SW5": "→",
                    "SW6": "A",
                    "SW7": "B",
                    "SW8": "–",
                    "SW9": "+",
                }.get(r, "")
                txt(cx, cy + 0.75, key, 2.1, c, "middle", 700)
            if r in ("J2", "J5", "J4", "SW1", "J102"):
                txt(
                    cx,
                    cy + 0.6,
                    {
                        "J2": "30 pin",
                        "J4": "usb",
                        "J5": "microSD",
                        "SW1": "on",
                        "J102": "bat",
                    }[r],
                    1.58,
                    bg,
                    "middle",
                    700,
                )
            if r == "D101":
                circ(cx, cy, 0.68, white)
        for x, y, d in p["holes"]:
            circ(x, y, d * 0.5, bg)
    end()


def title(w, what, label):
    txt(
        70,
        61,
        "gameyboy-cart     /     pocket     /     2c.02",
        23,
        tag,
        weight=700,
        mono=True,
    )
    txt(70, 125, what, 49, ink, weight=700)
    txt(w - 63, 60, label, 22, muted, "end", mono=True)
    txt(w - 63, 119, "placement only     /     no routes", 23, ink, "end", mono=True)


def outline(x, y, scale):
    group(x, y, scale)
    rect(0, 0, 94, 132, slate, "#5e7c90", 0.15, 0.1)
    for yy in range(2, 132, 5):
        for xx in range(2, 94, 5):
            circ(xx, yy, 0.061, "#3d515d")
    for z in range(0, 131, 10):
        line(-1.4, z, -0.1, z, muted, 0.1)
        if z % 20 == 0:
            txt(-2.1, z + 0.58, z, 1.65, muted, "end", mono=True)
    for z in range(0, 91, 10):
        line(z, 132.1, z, 133.4, muted, 0.1)
        if z % 20 == 0:
            txt(z, 135.55, z, 1.65, muted, "middle", mono=True)


def aux(locator):
    style = 'stroke-dasharray=".65 .5" fill-opacity=".055"'
    for x, y, w, h in [
        (39.24, 4.14, 31.52, 33.72),
        (47.25, 37.86, 15.5, 5.69),
        (62, 78, 30, 20),
    ]:
        rect(x, y, w, h, note, "#83a9be", 0.12, 0.38, style)
    txt(55, 19, "display", 2.8, note, "middle", 700)
    txt(55, 22.65, "31.52 × 33.72", 1.98, note, "middle", mono=True)
    txt(55, 41.37, "flex", 1.87, note, "middle")
    txt(77, 87, "speaker", 2.42, note, "middle", 700)
    txt(77, 90.4, "30 × 20", 1.95, note, "middle", mono=True)
    for r in range(2, 10):
        x, y = sites[f"SW{r}"]["xy"]
        circ(x, y, 5 if r in (6, 7) else 4, "none", color[3], 0.14, style)
    if not locator:
        for r, p in sites.items():
            rect(
                *surround(p["court"], 0.13),
                color[int(p["group"][:2]) - 1],
                r=0.25,
                attrs='fill-opacity=".15"',
            )


def overview(locator=False):
    start(1890, 1810)
    title(
        1890,
        "footprint index" if locator else "component groups",
        "02  /  index" if locator else "01  /  front",
    )
    outline(89, 187, 11.35)
    aux(locator)
    if not locator:
        for n, x, y, ref in [
            (11, 4, 6, "D101"),
            (12, 23.2, 2.55, "U101"),
            (3, 4, 14, "SW1"),
            (3, 31, 16, "U2"),
            (7, 15, 15, "J102"),
            (7, 3.4, 52.7, "U105"),
            (8, 18.55, 33, "U106"),
            (9, 19.5, 41, "U103"),
            (9, 24.7, 60.6, "U117"),
            (10, 39.3, 60.65, "U7"),
            (2, 71, 47.7, "J2"),
            (2, 85.5, 39, "J5"),
            (1, 55, 74.5, "U1"),
            (5, 77, 62.8, "U3"),
            (6, 23.7, 68, "U4"),
            (13, 13.9, 83.5, "SW10"),
            (4, 46.5, 111.5, "SW5"),
            (4, 75, 120, "SW7"),
            (4, 46.5, 119.2, "SW8"),
        ]:
            label(n, x, y, ref)
    for r, p in sites.items():
        drawpart(r, p, locator)
    if not locator:
        txt(47.5, 90, "probe pads", 1.82, muted, "middle")
        txt(23.5, 90, "boot", 1.82, muted, "middle")
        txt(33.5, 90, "reset", 1.82, muted, "middle")
        txt(39, 130, "select", 1.74, muted, "middle")
        txt(55, 130, "start", 1.74, muted, "middle")
    end()
    l = 1212
    rr = 1824
    line(l, 186, rr, 186)
    txt(l, 230, "group", 24, muted)
    txt(rr, 230, "width × height, mm", 22, muted, "end")
    titles = [
        "game core",
        "ribbon + card",
        "game supply",
        "controls",
        "audio",
        "usb-c",
        "charger + pack",
        "control supply",
        "ctrl + sense",
        "serial link",
        "air + light",
        "load regulator",
        "service",
    ]
    for i, d in enumerate(blocks):
        y = 290 + 75 * i
        badge(i + 1, l + 22, y, color[i])
        txt(l + 65, y + 10, titles[i], 26, ink, weight=700)
        txt(
            rr,
            y + 9,
            f"{float(d['width_mm']):.2f} × {float(d['height_mm']):.2f}",
            24,
            ink,
            "end",
            mono=True,
        )
        line(l, y + 37, rr, y + 37)
    txt(l, 1295, "94 × 132 mm", 39, ink, weight=700)
    txt(l, 1336, "work area, not a case size", 25, muted)
    txt(l, 1410, "118 parts    /    17 bare contacts", 25, tag, weight=700)
    for k, s in enumerate(
        [
            "Each size spans the outer bodies and pads.",
            "It includes gaps within a group.",
            "Repeated numbers mark parts that can",
            "move separately. Dashes show trial space.",
        ]
        if not locator
        else [
            "Zoom in to read each reference.",
            "Boxes show footprint clearance areas.",
            "Hover for the part number and group.",
            "Dashes show trial space.",
        ]
    ):
        txt(l, 1475 + 39 * k, s, 23, muted)
    line(l, 1672, l + 227, 1672, ink, 4)
    line(l, 1664, l, 1680, ink, 4)
    line(l + 227, 1664, l + 227, 1680, ink, 4)
    txt(l + 250, 1681, "20 mm", 23, ink, mono=True)
    txt(
        89,
        1770,
        "front   /   origin at top left   /   grid in mm",
        22,
        muted,
        mono=True,
    )
    txt(rr, 1770, "review only", 22, muted, "end", mono=True)
    finish("locator" if locator else "placement", 1.35, write_png=not locator)


def picture(name, w, h, side):
    with Image.open(name) as f:
        g = f.getchannel("A").point(lambda v: 255 if v > 128 else 0)
        t = g.getbbox()
        l, _, r, _ = g.crop(
            (0, int(0.55 * f.height), f.width, int(0.60 * f.height))
        ).getbbox()
        left, top = l, t[1]
        dx = (r - l) / w
        dy = (t[3] - t[1]) / h
        assert abs(dx - dy) < 0.012 and all([left, top])
        img = base64.b64encode(Path(name).read_bytes()).decode()
        put(
            f'<image x="{-left / dx}" y="{-top / dy}" width="{f.width / dx}" height="{f.height / dy}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{img}"/>'
        )


def fits():
    start(2040, 1950)
    title(2040, "space around the board", "03  /  front + rear")
    for side, x0 in enumerate((97, 1080)):
        y0 = 527
        s = 9.21
        group(x0, y0, s)
        picture("back.png" if side else "face.png", 94, 132, side)
        rect(0, 0, 94, 132, "none", "#77968d", 0.15)
        style = 'stroke-dasharray=".8 .62" fill-opacity=".25"'
        if not side:
            for layer, k, a, b in record["guides"]:
                if layer != "Face-study":
                    continue
                x, y = a
                u, v = b
                if k == "Rect":
                    if x < 0 or x > 94:
                        continue
                    rect(
                        x,
                        y,
                        u - x,
                        v - y,
                        "#304c70" if x > 30 else "#a47139",
                        "#adddf9" if x > 30 else "#ffcf93",
                        0.17,
                        0.35,
                        style,
                    )
                if k == "Circle" and y > 90:
                    circ(x, y, u - x, "none", "#f5bcff", 0.19, style)
                if k == "Line":
                    line(x, y, u, v, "#ffcf93", 0.25)
            for size in [32, 26, 16]:
                circ(27, -18, size / 2, "#132c3c", "#9cd1e7", 0.14, style)
            txt(27, -17.2, "socket", 2.1, ink, "middle", 700)
            txt(48, -24, "separate panel", 2.7, ink, weight=700)
            txt(48, -19, "ø16 / 26 / 32 mm", 2.35, note, mono=True)
            txt(48, -14, "flange / rear / tool", 2.2, note)
            txt(55, 18, "panel", 2.6, ink, "middle", 700)
            txt(55, 23, "31.52 × 33.72", 2.13, ink, "middle", mono=True)
            txt(55, 41.52, "flex", 1.91, ink, "middle")
            txt(77, 87, "speaker", 2.45, ink, "middle", 700)
            txt(77, 91, "30 × 20", 2.12, ink, "middle", mono=True)
            for x, y, msg in [
                (7, 11, "light"),
                (17, 13, "air"),
                (15, 26.4, "pack"),
                (28, 90, "boot  /  reset"),
                (48, 90, "probes"),
                (12, 78, "usb-c"),
                (84, 39, "card"),
                (47, 116, "select   /   start"),
            ]:
                txt(x, y, msg, 1.95, ink, "middle")
            txt(4, 15, "power", 1.9, ink, "middle")
            for x, y, a, b in [(4, 21, 0, 21), (86.5, 50, 94, 50), (6, 65, 0, 65)]:
                f = 1 if a else -1
                line(a + f * 0.6, b, a + f * 4, b, tag, 0.25)
                line(a + f * 4, b, a + f * 2.5, b - 1.1, tag, 0.25)
                line(a + f * 4, b, a + f * 2.5, b + 1.1, tag, 0.25)
        else:
            txt(0, -26, "rear tray", 3.6, ink, weight=700)
            txt(0, -19, "33 × 90 × 12 mm trial volume", 2.62, note, mono=True)
            txt(0, -12, "check the harness, insulation and heat", 2.45, note)
            rect(24, 9, 33, 90, "#9aacdc", "#d0e3ff", 0.19, 0.5, style)
            rect(
                25.25,
                10.5,
                30.5,
                87,
                "#bdcdec",
                "#dbeeff",
                0.12,
                1,
                'fill-opacity=".085"',
            )
            txt(40.5, 48, "pack reference", 2.4, ink, "middle", 700)
            txt(40.5, 53, "30.5 × 87", 2.2, ink, "middle", mono=True)
            txt(40.5, 58, "not a selection", 2.05, ink, "middle")
            rect(73.5, 2.91, 5, 5, "none", "#ffcf93", 0.15, 0.3, style)
            txt(76, 12, "vent", 2.15, ink, "middle")
            txt(74, 62, "usb-c", 2.1, ink, "middle")
            line(78, 62, 86, 62, note, 0.1)
            txt(74, 66, "anchors", 2.1, ink, "middle")
            txt(75, 22, "switch", 2.1, ink, "middle")
            line(80, 21.5, 89, 21.5, note, 0.1)
            txt(47, 114, "rear view", 3, ink, "middle", 700)
            txt(47, 119, "same top edge", 2.3, ink, "middle")
        end()
        txt(x0, 1805, "02    rear" if side else "01    front", 27, white, weight=700)
        line(x0 + 593, 1798, x0 + 593 + 20 * s, 1798, ink, 3)
        txt(x0 + 864, 1805, "20 mm", 21, ink, "end", mono=True)
    txt(
        97,
        1897,
        "dashes show trial space, not mounted parts.  the socket sits off the board.  no cables or height checks.",
        25,
        muted,
    )
    finish("fit", 1.25, write_svg=False)


if __name__ == "__main__":
    overview()
    overview(True)
    fits()
