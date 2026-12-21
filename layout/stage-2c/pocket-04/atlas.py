"""Draw native comparisons, projected spans, clear strips and the raised carrier."""

import json
import math
from pathlib import Path

from views import (
    H,
    W,
    add,
    begin,
    circle,
    end,
    finish,
    group,
    img,
    label,
    line,
    middle,
    mono,
    navy,
    rect,
    soft,
    teal,
)


def load(path):
    return json.loads(Path(path).read_text())


folders = {"origin": "../origin/", "a": "../a/", "b": ""}
sites = {k: load(folder + "readback.json")["sites"] for k, folder in folders.items()}
windows = load("../windows.json")
stack = load("../stack.json")
sensitivity = load("../sensitivity.json")
cols = [
    "#9ddfcd",
    "#a0c9ea",
    "#ecbb7e",
    "#e5a3b5",
    "#ceb3ef",
    "#bfda87",
    "#e8d78e",
    "#8cc8d3",
    "#baa8e9",
    "#eca984",
    "#e6c3aa",
    "#f2d060",
    "#d3d9df",
]
red = "#a93e1e"
blue = "#13648d"
cream = "#fff7da"
slate = "#1a2835"
rule = "#c3cfc9"
heads = ["2c.03    /    original", "a    /    local alignment", "b    /    regrouped"]


def top(title, subtitle, code):
    label(67, 67, title, 42, navy, 700)
    label(69, 107, subtitle, 21, soft)
    label(1560, 62, "POCKET  /  2C.04", 19, teal, 700, "end", mono)
    label(1560, 102, code, 17, soft, 400, "end", mono)
    line(68, 137, 1564, 137, rule, 1.5)


def native(k, face):
    ax, ay = 930 / W, 1528 / H
    img(folders[k] + face, -111 / ax, -92 / ay, 1152 / ax, 1712 / ay)


def arrow(x, y, x1, y1, c, t=0.1, size=0.45):
    a = math.atan2(y1 - y, x1 - x)
    line(x, y, x1, y1, c, t)
    for da in (-0.52, 0.52):
        line(x1, y1, x1 - size * math.cos(a + da), y1 - size * math.sin(a + da), c, t)


def overlay(k, z):
    rect(0, 0, W, H, slate)

    def pos(s):
        x, y = s["xy"]
        return (W - x if z == "B" else x), y

    for ref, s in sites[k].items():
        if s["face"] != z:
            continue
        a, b, c, d = s["court"]
        w = c - a
        h = d - b
        if z == "B":
            a = W - c
        color = cols[int(s["group"][:2]) - 1]
        add(f'<g data-site="{ref}"><title>{ref} / {s["group"]}</title>')
        rect(a, b, w, h, color, 0.10)
        font = min(0.85, 1.22 * max(w, h) / len(ref), 0.72 * min(w, h))
        group(a + w / 2, b + h / 2)
        add('<g transform="rotate(-90)">' if h > 1.2 * w else "<g>")
        label(0, font * 0.33, ref, font, navy, 700, "middle", mono)
        end()
        end()
        end()
    if k == "origin":
        return
    for pair in (
        ["C11 C9", "C31 C32", "TP1 TP3"]
        if z == "F"
        else ["C24 R22", "C18 C19", "P101 P102", "R13 R14", "R21 Q1"]
    ):
        u, v = pair.split()
        p, q = [pos(sites[k][r]) for r in [u, v]]
        if pair == "C31 C32":
            p, q = (p[0], 17.275), (q[0], 17.275)
        if p[0] == q[0] or p[1] == q[1]:
            add(
                f'<path d="M{p[0]} {p[1]} L{q[0]} {q[1]}" stroke="#f7fcfa" stroke-width=".1" stroke-dasharray=".24 .14"/>'
            )
    for ref, s in sites[k].items():
        if s["face"] != z:
            continue
        p = pos(sites["origin"][ref])
        q = pos(s)
        d = math.dist(p, q)
        if not d:
            continue
        if d < 0.42:
            circle(*q, 0.145, "#cb4631", "white", 0.04)
        else:
            circle(*p, 0.20, "white", red, 0.085)
            arrow(*p, *q, "#fffef2", 0.18, 0.55)
            arrow(*p, *q, "#ba3325", 0.09, 0.55)


def all_boards(marked):
    begin(1640, 1920 if marked else 1770)
    top(
        "placement changes" if marked else "three placements, one outline",
        "white dashes: shared axes or edges     /     arrows: movement from 2c.03     /     dots: moves under 0.42 mm"
        if marked
        else "rear above, front below   /   same scale   /   the two trials share one front",
        "ALIGNMENT" if marked else "NO ROUTES",
    )
    for i, k in enumerate(folders):
        x = 332 + 489 * i
        s = 11.68
        middle(x, 181, heads[i], 25, teal if k == "b" else navy, 700)
        for y, z, art in [(230, "B", "back"), (1008, "F", "face")]:
            group(x - W * s / 2, y, s)
            if marked:
                overlay(k, z)
            else:
                native(k, art)
            end()
    for y, t in [(559, "REAR"), (1340, "FRONT")]:
        group(64, y)
        add('<g transform="rotate(-90)">')
        label(0, 0, t, 19, soft, 700, "middle", mono)
        end()
        end()
    line(68, 950, 1564, 950, rule, 1.25)
    line(68, 1724, 1564, 1724, rule, 1.25)
    if marked:
        for i, n in enumerate(sorted(set(s["group"] for s in sites["b"].values()))):
            x = 80 + (i % 5) * 310
            y = 1772 + 50 * (i // 5)
            rect(x, y - 18, 22, 22, cols[i], 3)
            label(x + 34, y, n, 18)
    else:
        label(
            80,
            1754,
            "the two large gold lands connect to the cart leads. the small gold circles are service pads.",
            18,
            soft,
        )
    finish("shifts" if marked else "compare", 2460)


def power():
    begin(1640, 1210)
    top(
        "cart power, out and back",
        "rear view   /   front capacitor projected through the board   /   distances in mm, not trace lengths",
        "PLACEMENT ONLY",
    )
    for i, k in enumerate(folders):
        x = 333 + i * 488
        s = 11.35
        middle(x, 181, heads[i], 24, teal if k == "b" else navy, 700)
        group(x - W * s / 2, 224, s)
        native(k, "back")
        rect(0, 0, W, H, "#101923", 0, "none", 0, 'opacity=".37"')
        for name, color in [("out", "#ffbe62"), ("return", "#73ddd8")]:
            port = windows[k][name]
            a, b = port["front"]
            u, v = port["rear"]
            a = W - a
            u = W - u
            rect(a - 1.35, b - 0.575, 2.7, 1.15, "none", 0.1, "white", 0.1)
            rect(u - 1.25, v - 1.4, 2.5, 2.8, "none", 0.08, color, 0.17)
            add(f'<g data-mm="{port["span"]}">')
            line(a, b, u, v, slate, 0.35)
            line(a, b, u, v, color, 0.20)
            circle(a, b, 0.25, "white", slate, 0.06)
            circle(u, v, 0.29, color, slate, 0.075)
            end()
        end()
        lo = x - 193
        hi = x + 193
        for j, (n, t, c) in enumerate(
            [("out", "out", red), ("return", "return", blue)]
        ):
            y = 925 + j * 46
            circle(lo + 8, y - 7, 7, ["#ec913c", "#249d9a"][j])
            label(lo + 26, y, t, 22, navy, 500)
            label(hi, y, f"{windows[k][n]['span']:.2f}", 27, c, 700, "end", mono)
        line(lo, 991, hi, 991, rule, 1.5)
        label(lo, 1032, "board span sum", 21, navy, 700)
        label(
            hi,
            1032,
            f"{sensitivity[k]['cap_to_pad_xy_sum_mm']:.2f}",
            27,
            navy,
            700,
            "end",
            mono,
        )
        label(lo, 1080, "wire model, both leads", 20, soft)
        label(
            hi,
            1080,
            f"{sensitivity[k]['external_polyline_sum_mm']:.1f}",
            23,
            soft,
            500,
            "end",
            mono,
        )
    line(68, 1120, 1564, 1120, rule, 1.5)
    label(
        69,
        1163,
        "white: front C102 lands     /     orange: P101 out     /     teal: P102 return     /     wires use the same assumed rear socket",
        20,
        soft,
    )
    finish("power", 2460)


def clearance():
    begin(1640, 1130)
    top(
        "room for wide copper",
        "b   /   both faces viewed through the front for registration   /   shaded strips are clearance tests, not routes",
        "SAMPLE WINDOWS",
    )
    colors = {
        "out": "#ef923c",
        "return": "#60dbc2",
        "pack": "#f7cd64",
        "negative": "#94b5ee",
    }
    for i, (face, tag) in enumerate(
        [("F", "front  /  capacitor side"), ("B", "rear  /  contact side")]
    ):
        x0 = 65 + i * 790
        y0 = 223
        s = 39.6
        middle(x0 + 356, 183, tag, 24, navy, 700)
        group(x0, y0, s)
        rect(0, 0, 18, 17, slate, 0.18)
        add(
            f'<clipPath id="c{i}"><rect width="18" height="17"/></clipPath><g clip-path="url(#c{i})">'
        )
        group(-1, -12.3)
        for x in range(1, 20):
            line(x, 12, x, 30, "#2c3946", 0.018)
        for y in range(13, 30):
            line(0, y, 19, y, "#2c3946", 0.018)
        for ref, part in sites["b"].items():
            for p in part["pads"]:
                if face not in p["faces"]:
                    continue
                for ring, *holes in p["poly"]:
                    if not (1 <= p["pos"][0] <= 20 and 11 <= p["pos"][1] <= 31):
                        continue
                    pts = " ".join(f"{x},{y}" for x, y in ring)
                    add(f'<polygon points="{pts}" fill="#9ba6b0"/>')
            for a, b, d in part["holes"]:
                add(
                    f'<path d="M{a[0]} {a[1]} L{b[0]} {b[1]}" stroke="black" stroke-width="{d}" stroke-linecap="round"/>'
                )
        for key, port in windows["b"].items():
            x, y, u, v = port["window"]
            cx = (x + u) / 2
            cy = (y + v) / 2
            a, b = port["front" if i == 0 else "rear"]
            c = colors[key]
            add(
                f'<path d="M{a} {b} L{cx} {cy}" stroke="{c}" opacity=".67" stroke-width="{port["width"]}" stroke-linecap="round"/>'
            )
            rect(
                x,
                y,
                u - x,
                v - y,
                slate,
                0.06,
                "white",
                0.048,
                f'data-window="{key}"' if not i else "",
            )
            for dx in [-0.4, 0.4]:
                circle(
                    cx + dx * (u - x > 1), cy + dx * (v - y > 1), 0.28, "none", c, 0.045
                )
            circle(a, b, 0.10, "white")
        for x, y, t in (
            [
                (10.48, 17.44, "C101"),
                (15.3, 25.12, "C102"),
                (11.98, 19.65, "L101"),
                (8.21, 22.42, "U101"),
            ]
            if not i
            else [
                (5.75, 12.9, "J102"),
                (15.78, 23.88, "P101"),
                (15.78, 27.5, "P102"),
                (9.45, 24.18, "U5"),
            ]
        ):
            rect(x - 1.02, y - 0.42, 2.04, 0.77, slate, 0.12)
            middle(x, y, t, 0.44, "white", 600)
        end()
        end()
        end()
    for i, (name, port) in enumerate(windows["b"].items()):
        x = 77 + 386 * i
        rect(x, 944, 22, 22, colors[name], 4)
        label(
            x + 33,
            962,
            dict(
                out="cart out",
                **{"return": "cart return"},
                pack="pack feed",
                negative="pack return",
            )[name],
            22,
            navy,
            700,
        )
        label(
            x,
            1004,
            f"{port['width']:.1f} wide  /  {port['surface']:.2f} long",
            20,
            soft,
            500,
            "start",
            mono,
        )
    line(68, 1044, 1564, 1044, rule, 1.5)
    label(
        69,
        1089,
        "mm   /   length sums two face projections to a shared window. excludes barrels, necks, other routes and wires.",
        20,
        soft,
    )
    finish("clearance", 2460)


def section():
    begin(1640, 1410)
    top(
        "the recessed cart",
        "b   /   trial dimensions in mm   /   the rear carrier adds depth instead of width",
        "NOT A CASE PATTERN",
    )
    g = stack["b"]
    x1, y1, x2, y2 = g["cart"]
    x = (x1 + x2) / 2
    z = g["axis"]
    origin = 488
    scale = 12.9
    sx = 791
    rx = 105
    for a, t in [
        (rx + W * scale / 2, "rear  /  looking at the contacts"),
        (sx + 10 * scale, "side  /  front at left"),
    ]:
        middle(a, 184, t, 23, navy, 700)
    green = "#afd9c8"
    yellow = "#f9c868"
    gold = "#a75c09"
    gray = "#d8deda"
    wire = "#bc4e35"

    def module(cx):
        rect(cx - 5.25, y1, 10.5, 61.9, yellow, 1.2, gold, 0.14, 'fill-opacity=".77"')
        rect(cx - 6, 42.5, 12, 8, "#e4a750", 0.4, gold, 0.14)
        for y in (43.65, 44.35, 45.05):
            line(cx - 5.8, y, cx + 5.8, y, gold, 0.08)
        middle(cx, 47.6, "socket", 1.4 if cx == z else 0.87, navy, 600)
        for y in [-3.4, 42.5]:
            line(cx - 5.25, y, cx + 5.25, y, gold, 0.12)
        middle(cx, -12.3, "16 mm", 1.52, navy, 700)
        middle(cx, -10.0, "exposed", 1.09, navy, 400)

    group(rx, origin, scale)
    rect(-1.5, -3.4, 37.5, 37.5 * 148 / 90, "#fbfcf7", 2, rule, 0.17)
    rect(0, 0, W, H, "#dce4df", 0.24, teal, 0.12, 'stroke-dasharray=".45 .33"')
    rect(W - 26.6, 1.2, 26, 33, green, 0.4, teal, 0.13)
    rect(1, 38, 11, 15, "#bbd3ee", 0.4, blue, 0.13)
    for n in range(4):
        line(3, 40 + 1.05 * n, 10, 40 + 1.05 * n, blue, 0.28)
    middle(6.5, 47, "speaker", 1.31)
    middle(6.5, 49.2, "11 × 15", 1.23, navy, 400)
    rect(0.15, 0.3, 3.85, 4.95, "#fac1b5", 0.2, red, 0.12)
    middle(2.07, 2.8, "air", 1.13, navy, 700)
    for r, t in [("SW10", "boot"), ("SW11", "reset")]:
        a, b = sites["b"][r]["xy"]
        circle(W - a, b, 0.6, slate)
        middle(W - a, b + 2.4, t, 1.12)
    middle(28.98, 14.8, "pack", 1.42, teal)
    middle(28.98, 17, "26 × 33", 1.23, teal, 400)
    module(W - x)
    for j, pts in enumerate(g["wires"]["points"]):
        c = wire if not j else blue
        for a, b in zip(pts, pts[1:]):
            line(W - a[0], a[1], W - b[0], b[1], c, 0.22)
        u, v, _ = pts[0]
        rect(W - u - 1.25, v - 1.4, 2.5, 2.8, c, 0.15, navy, 0.08)
        middle(W - u, v, "+" if not j else "−", 1.4, "white", 600)
    arrow(W - x, 1.9, W - x, -2, navy, 0.1, 0.66)
    end()
    group(sx, origin, scale)
    rect(-6.3, -3.4, 34.6, 37.5 * 148 / 90, "#fffef9", 1.3, rule, 0.14)
    rect(-1.6, 0, 1.6, H, slate, 0.04)
    rect(-5.4, 4.6, 0.55, 33.72, blue, 0.08)
    for y, h, d in [(11.105, 7.99, 2.13), (28.905, 3.59, 1.10), (36.305, 3.19, 0.55)]:
        rect(0, y, d, h, gray, 0.1)
    rect(6.25, 1.2, 7.7, 33, green, 0.32, teal, 0.13)
    group(10.1, 17)
    add('<g transform="rotate(-90)">')
    middle(0, 0, "7.7  /  pack guide", 1.36, teal)
    end()
    end()
    module(z)
    group(z, 17)
    add('<g transform="rotate(-90)">')
    middle(0, 0, "10.5 × 61.9  /  reference", 1.39, navy)
    end()
    end()
    for j, pts in enumerate(g["wires"]["points"]):
        for a, b in zip(pts, pts[1:]):
            line(a[2], a[1], b[2], b[1], wire if j == 0 else blue, 0.24)
    for y in (23.18, 26.8):
        circle(0, y, 0.34, wire if y < 25 else blue)
    line(0, 59.6, 26.95, 59.6, soft, 0.1)
    line(0, 59, 0, 60.2, soft, 0.1)
    line(26.95, 59, 26.95, 60.2, soft, 0.1)
    middle(13.475, 61.7, "26.95  /  rear to socket back", 1.36, navy, 600)
    end()
    for y, u, t, detail in [
        (1.2, z, "cart axis", "20.95 behind pcb"),
        (28, 14.8, "pack to cart", "1.75 nominal gap"),
        (36.5, 3.65, "lead channel", "below the tray"),
        (48, 26.95, "socket space", "12 wide × 8 tall"),
    ]:
        yy = origin + scale * y
        xx = sx + u * scale
        line(xx, yy, 1225, yy, soft, 1.35)
        circle(xx, yy, 3.7, navy)
        label(1239, yy - 4, t, 22, navy, 700)
        label(1239, yy + 24, detail, 19, soft)
    label(1223, 277, "fit still depends on", 21, teal, 700)
    for k, t in enumerate(
        [
            "mouthpiece length",
            "socket and air seal",
            "pack growth and leads",
            "speaker cavity and vent",
        ]
    ):
        label(1224, 315 + 31 * k, t, 20, soft)
    label(
        78,
        1376,
        "wire centerlines overlap in the side projection. case walls, real bends, seal, plug and pack insulation are not modeled.",
        19,
        soft,
    )
    finish("section", 2460)


if __name__ == "__main__":
    all_boards(False)
    all_boards(True)
    power()
    clearance()
    section()
