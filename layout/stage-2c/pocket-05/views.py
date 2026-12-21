"""Rebuild review views from the reopened positions and orthographic KiCad renders."""

import base64
import csv
import json
import math
import os
import subprocess
from html import escape
from pathlib import Path

D = json.loads(Path("readback.json").read_text())
sites = D["sites"]
m = json.loads(Path("measures.json").read_text())
W, H = m["width"], m["height"]
navy = "#1a212c"
fg = "#273342"
teal = "#087268"
dark = "#18232f"
soft = "#596571"
amber = "#9f552c"
mute = "#95a6ac"
paper = "#f4f4ef"
hot = "#be3158"
sans = "DejaVu Sans"
mono = "DejaVu Sans Mono"
parts = {
    i["ref"]: i for i in csv.DictReader(Path("parts.csv").read_text().splitlines())
}
o = []
add = o.append


def begin(w, h, bg=paper, mm=False):
    o.clear()
    unit = "mm" if mm else ""
    add(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}{unit}" height="{h}{unit}" viewBox="0 0 {w} {h}">'
    )
    rect(0, 0, w, h, bg)
    add(
        '<defs><linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#303d47"/><stop offset="1" stop-color="#111922"/></linearGradient><linearGradient id="shell" x2="0" y2="1"><stop stop-color="#fdfdfb"/><stop offset="1" stop-color="#e2e4df"/></linearGradient></defs>'
    )


def finish(name, width=None, pdf=False):
    add("</svg>")
    Path(name + ".svg").write_text("\n".join(o) + "\n")
    if width:
        subprocess.run(
            ["rsvg-convert", "-w", str(width), "-o", name + ".png", name + ".svg"],
            check=True,
        )
    if pdf:
        subprocess.run(
            ["rsvg-convert", "-f", "pdf", "-o", name + ".pdf", name + ".svg"],
            env=dict(os.environ, SOURCE_DATE_EPOCH="0"),
            check=True,
        )


def group(x=0, y=0, s=1):
    add(f'<g transform="translate({x} {y}) scale({s})">')


def end():
    add("</g>")


def rect(x, y, w, h, fill="none", r=0, c="none", sw=0.1, more=""):
    add(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" rx="{r}" stroke="{c}" stroke-width="{sw}" {more}/>'
    )


def circle(x, y, r, fill, c="none", sw=0.1):
    add(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{c}" stroke-width="{sw}"/>'
    )


def line(x, y, u, v, c=soft, t=1):
    add(f'<path d="M{x},{y} L{u},{v}" stroke="{c}" fill="none" stroke-width="{t}"/>')


def label(x, y, t, sz=16, c=fg, w=400, anchor="start", font=sans):
    add(
        f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{w}" font-family="{font}" text-anchor="{anchor}" fill="{c}">{escape(str(t))}</text>'
    )


def middle(x, y, t, sz, c=fg, w=600):
    label(x, y + sz * 0.33, t, sz, c, w, "middle")


def img(n, x, y, w, h):
    v = base64.b64encode(Path(n + ".png").read_bytes()).decode("ascii")
    add(
        f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{v}"/>'
    )


def native(n):
    ax, ay = 930 / W, 1528 / H
    img(n, -111 / ax, -92 / ay, 1152 / ax, 1712 / ay)


def xy(n, rear=False):
    x, y = sites[n]["xy"]
    return (W - x if rear else x), y


def cross(x, y, fill, edge, stroke=0.08):
    a, b = m["cross_span"] / 2, 2.6
    path = [
        (-a, -b),
        (-b, -b),
        (-b, -a),
        (b, -a),
        (b, -b),
        (a, -b),
        (a, b),
        (b, b),
        (b, a),
        (-b, a),
        (-b, b),
        (-a, b),
    ]
    data = " ".join(f"{x + i},{y + j}" for i, j in path)
    add(
        f'<polygon points="{data}" fill="{fill}" stroke="{edge}" stroke-linejoin="round" stroke-width="{stroke}"/>'
    )


def front():
    for i in ("SW8", "SW9"):
        _, y = xy(i)
        rect(-2.33, y - 1.97, 2.8, 3.94, teal, 0.57, navy, 0.075)
    rect(W - 0.35, xy("SW1")[1] - 1.65, 2.32, 3.3, soft, 0.32)
    rect(-1.5, -1.5, 37.5, 59.766667, "url(#shell)", 2.3, "#a5afaf", 0.17)
    rect(0, 0, W, H, "none", 0.09, "#a5b2b6", 0.09, 'stroke-dasharray=".48 .38"')
    rect(1.49, 1.49, 31.52, 31.52, navy, 0.44)
    rect(3.38, 3.38, 27.74, 27.74, "url(#glass)", 0.14, "#58626a", 0.065)
    add('<path d="M3.5 3.49 H30.95 L3.5 21Z" fill="#edfaff" opacity=".033"/>')
    middle(W / 2, 16.95, "320 × 320", 1.52, "#d5e6ed", 400)
    middle(W / 2, 19.5, "27.74 mm", 1.00, "#a9c5d3", 400)
    circle(2.4, -0.005, 0.64, teal)
    cx = xy("SW2")[0]
    cy = xy("SW4")[1]
    cross(cx, cy + 0.23, "#9da3a4", "#9da3a4", 0.38)
    cross(cx, cy, navy, "#131b25", 0.15)
    circle(cx, cy, 1.67, "#111923", "#424956", 0.09)
    for r in ("SW2", "SW3", "SW4", "SW5"):
        x, y = xy(r)
        ang = math.degrees(math.atan2(y - cy, x - cx))
        add(
            f'<path transform="translate({x},{y}) rotate({ang})" d="M.6 -.65 L1.4 0 L.6 .65Z" fill="#667181"/>'
        )
    for r, n in [("SW6", "A"), ("SW7", "B")]:
        x, y = xy(r)
        circle(x, y + 0.22, 3.58, "#a2a8aa")
        circle(x, y, 3.3, hot, "#952b4d", 0.13)
        middle(x, y, n, 2.16, "#fff7fb")
    rect(W + 1.20, 20, 0.34, 9, "#717d82", 0.12)
    rect(-1.53, xy("J4")[1] - 4.4, 0.33, 8.8, "#717d82", 0.12)


def back():
    native("back")
    # Rear coordinates: measure x from the other edge, with north still up.
    rect(
        W - 26.6,
        1.2,
        26,
        33,
        "#102827",
        0.2,
        "#aeebca",
        0.15,
        'fill-opacity=".82" stroke-dasharray=".48 .3"',
    )
    middle(20.9, 16.0, "pack space", 1.55, "#dbf7ed")
    middle(20.9, 18.48, "26 × 33 mm", 1.3, "#b1dccc", 400)
    rect(
        1.0,
        38,
        11,
        15,
        "#152437",
        0.2,
        "#b6d2ff",
        0.15,
        'fill-opacity=".79" stroke-dasharray=".48 .30"',
    )
    middle(6.5, 44.65, "speaker", 1.33, "#eff7ff")
    middle(6.5, 46.55, "11 × 15", 1.2, "#bed6fc", 400)
    for r in ("SW10", "SW11"):
        x, y = xy(r, True)
        circle(x, y, 1.3, "#ffbe63", navy, 0.11)
        circle(x, y, 0.60, navy)
    for r in ("P101", "P102"):
        x, y = xy(r, True)
        rect(x - 1.23, y - 1.28, 2.46, 2.56, "#765127", 0.2, "#ffe7b9", 0.12)
    x, y = xy("U104", True)
    circle(x, y - 0.59, 0.36, hot, "white", 0.08)
    x, y = xy("J3", True)
    line(x, y + 0.8, x, 38, "#c6dffd", 0.16)


def banner(t, sub):
    label(66, 68, t, 40, navy, 700)
    label(68, 106, sub, 21, soft)
    label(1570, 64, "POCKET  /  2C.05", 20, teal, 600, "end", mono)
    label(1570, 101, "PLACEMENT ONLY", 18, soft, 400, "end", mono)
    line(66, 132, 1574, 132, "#c8ceca", 1.5)


def fit():
    begin(1640, 1060)
    banner(
        "34.50 × 56.73 mm",
        "37.50 × 59.77 mm face   /   4.88 mm above and beside the lit area",
    )
    S = 12.8
    ox = 243
    oy = 212
    rx = 1060
    group(ox, oy, S)
    front()
    end()
    group(rx, oy, S)
    back()
    end()
    middle(rx + W * S / 2, 173, "rear  /  raised clearances", 19, soft, 500)

    def call(x, y, u, t, v, dir=-1, c=teal):
        line(x, y, u, y, c, 1.5)
        circle(x, y, 3.25, c)
        dx = u + dir * 9
        al = "end" if dir < 0 else "start"
        label(dx, y - 5, t, 21, navy, 700, al)
        label(dx, y + 20, v, 16, soft, 400, al)

    for r, t in (("SW8", "select"), ("SW9", "start")):
        call(ox - 2 * S, oy + xy(r)[1] * S, 166, t, "left edge")
    call(ox - 1.5 * S, oy + xy("J4")[1] * S, 166, "usb-c", "rear face", -1, soft)
    call(ox + 1.5 * S, oy + xy("SW4")[1] * S, 166, "d-pad", "14.4 mm")
    call(
        ox + (W + 1.5) * S, oy + xy("J5")[1] * S, 766, "microSD", "right edge", 1, soft
    )
    call(ox + (W + 2.1) * S, oy + xy("SW1")[1] * S, 766, "game", "power slide", 1, soft)
    call(ox + (29.45 + 3.3) * S, oy + xy("SW6")[1] * S, 766, "A / B", "ø6.6 mm", 1, hot)
    for r, t in [("SW10", "boot"), ("SW11", "reset")]:
        x, y = xy(r, True)
        call(rx + S * (x - 1.35), oy + S * y, 988, t, "ø1.2 pinhole", -1, amber)
    line(72, 990, 1568, 990, "#c8ceca", 1.5)
    label(72, 1029, "front: trial face and button caps. dashed line: pcb.", 19, soft)
    label(
        1568,
        1029,
        "rear: two recovery pinholes in the case.",
        19,
        soft,
        400,
        "end",
    )
    finish("fit", 2460)


def boards():
    begin(1640, 1240)
    banner("two-sided placement", "118 parts  /  17 bare contacts  /  no routes")
    for x, n, t in [
        (229, "face", "front   /   66 parts"),
        (1010, "back", "rear   /   52 parts"),
    ]:
        group(x, 225, 11.55)
        native(n)
        end()
        middle(x + W * 11.55 / 2, 179, t, 23, navy, 600)
    line(68, 926, 1572, 926, "#c8ceca", 1.5)
    label(70, 975, "left edge", 24, navy, 700)
    label(70, 1006, "top at left", 17, soft)
    label(70, 1032, "front above", 17, soft)
    # KiCad rendered the board north to south at columns 102 to 1746.
    z = 0.695
    ix = 270
    iy = 978
    img("left", ix, iy, 1848 * z, 326 * z)
    for r, t, dy in [("SW8", "select", 0), ("SW9", "start", 0), ("J4", "usb-c", 1)]:
        x = ix + z * (102 + xy(r)[1] * 1644 / H)
        y = iy + z * (177 if dy else 108)
        line(x, dy * 29 + y - 12, x, 1188 if dy else 995, teal, 1.8)
        circle(x, dy * 29 + y - 12, 4, teal)
        middle(x, 1208 if dy else 975, t, 19, navy)
    finish("boards", 2050)


def paper_fit():
    begin(215.9, 279.4, "white", True)
    label(16, 18, "pocket   /   control fit", 7, navy, 700)
    label(199, 18, "2c.05    ·    1:1", 4, teal, 600, "end", mono)
    label(
        16,
        27,
        "print at actual size on us letter. check the 50 mm bar before comparing reach.",
        3.4,
    )
    line(16, 34, 199, 34, mute, 0.28)
    for x, title in [(26, "front"), (90, "rear"), (154, "board")]:
        middle(x + W / 2, 45, title, 4)
    group(26, 56)
    front()
    end()
    group(90, 56)
    back()
    end()
    group(154, 56)
    native("face")
    end()
    for x, title in [(26, "trial face"), (90, "two tool openings"), (154, "no routes")]:
        middle(x + W / 2, 124, title, 3.1, soft, 400)
    line(16, 134, 199, 134, mute, 0.28)
    label(16, 146, "check the controls", 5, navy, 700)
    for i, t in enumerate(
        [
            "the dashed line on the front marks the board. the outside line is a size guide, not a case pattern.",
            "cover the d-pad with one thumb. check the diagonal and the gap to B. try A and B together.",
            "select sits above start on the left. keep both reachable together. the slide on the right controls the game.",
            "boot and reset use separate rear pinholes. do not drill the board.",
        ]
    ):
        label(16, 155 + 6 * i, t, 3.18)
    label(16, 187, "left edge", 4.3, navy, 600)
    # The visible PCB, not the render canvas, sets the physical scale.
    f = H / 1644
    x0 = 74.0
    y0 = 190
    img("left", x0 - 102 * f, y0, 1848 * f, 326 * f)
    for r, n, a in [("SW8", "select", 0), ("SW9", "start", 0), ("J4", "usb-c", 1)]:
        x = x0 + xy(r)[1]
        line(x, y0 + (190 if a else 90) * f, x, 205 if a else 187, teal, 0.17)
        middle(x, 208 if a else 185, n, 2.4, navy, 400)
    line(16, 218, 199, 218, mute, 0.28)
    label(16, 230, "scale check", 4.4, teal, 700)
    for i in range(10):
        rect(16 + 5 * i, 236, 5, 3, navy if i % 2 == 0 else "#c8d1d4")
    for x, t in [(16, "0"), (66, "50 mm")]:
        line(x, 235, x, 240, navy, 0.16)
        middle(x, 244, t, 2.8, navy, 400)
    for y, r, t in [
        (233, "board", "34.50 × 56.73 mm"),
        (240, "panel", "31.52 × 33.72 mm"),
        (247, "trial face", "37.50 × 59.77 mm"),
    ]:
        label(120, y, r, 3.2, soft)
        label(199, y, t, 3.35, navy, 500, "end", mono)
    label(
        16,
        263,
        "placement study only. check the real controls, flex, wiring and pack before fixing the case.",
        3.2,
        amber,
    )
    finish("scale", pdf=True)


def locator():
    begin(1640, 1520)
    banner(
        "where the parts sit",
        "clearance boxes  /  same scale  /  rear viewed from behind",
    )
    col = [
        "#afdfd2",
        "#abcce5",
        "#f3c58e",
        "#f5adbe",
        "#d0b9e8",
        "#c5d58f",
        "#e0d79d",
        "#95c8d0",
        "#c6baf2",
        "#efb690",
        "#dfc5b2",
        "#a4d3b4",
        "#d0d7db",
    ]
    for z, x0, t in [("F", 102, "front"), ("B", 884, "rear")]:
        middle(x0 + W * 9.5, 175, t, 23)
        group(x0, 211, 19)
        rect(0, 0, W, H, dark)
        for j in range(0, 56, 5):
            line(0, j, W, j, "#37495a", 0.035)
            label(-0.58, j + 0.27, j, 0.72, soft, 400, "end", mono)
        for j in range(0, 31, 5):
            line(j, 0, j, H, "#37495a", 0.035)
            middle(j, H + 1.1, j, 0.76, soft, 400)
        rect(
            7.65 if z == "F" else W - 29.10,
            36.85,
            21.45,
            1.8,
            paper,
            0.9,
            "none",
            0,
            'data-cut="slot"',
        )
        middle(18.375 if z == "F" else W - 18.375, 38.07, "trial fold", 0.96, navy)
        for r, v in sites.items():
            if v["face"] != z:
                continue
            a, b, u, d = v["court"]
            width = u - a
            h = d - b
            if z == "B":
                a = W - u
            pp = parts[r]
            g = int(v["group"][:2]) - 1
            cx = a + width / 2
            cy = b + h / 2
            add(
                f'<g data-ref="{r}"><title>{escape(r + " / " + (pp["mpn"] or pp["value"]) + " / " + v["group"])}</title>'
            )
            rect(a, b, width, h, col[g], 0.08)
            for p in v["pads"]:
                x, y = p["pos"]
                circle(W - x if z == "B" else x, y, 0.08, "#5f736f")
            size = min(0.98, 0.8 * min(width, h), 1.30 * max(width, h) / len(r))
            group(cx, cy)
            add(f'<g transform="rotate({-90 if h > width * 1.25 else 0})">')
            rect(
                -0.328 * size * len(r),
                -0.54 * size,
                0.656 * size * len(r),
                1.08 * size,
                col[g],
                0.06,
            )
            label(0, 0.343 * size, r, size, navy, 700, "middle", mono)
            end()
            end()
            end()
        end()
    names = sorted({v["group"] for v in sites.values()})
    for i, t in enumerate(names):
        x = 86 + (i % 5) * 303
        y = 1360 + 44 * (i // 5)
        rect(x, y - 17, 23, 23, col[i], 3)
        label(x + 34, y, t, 18)
    finish("locator", 2460)


if __name__ == "__main__":
    fit()
    boards()
    paper_fit()
    locator()
