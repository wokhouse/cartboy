"""Owner comparison and clearance diagrams, using only the saved readback and study tables."""

import csv
import json
import math
from pathlib import Path

import views as v


def read5(src):
    return json.loads(Path(src + ".json").read_text())


fold = read5("fold")
stack = read5("stack")
old = read5("../pocket-04/readback")["sites"]
shell = 37.50
body_h = shell * 74 / 45
new_h = fold["case_height"]
old_top = 3.4
new_top = 1.50
side = fold["side_mm"]
panel_side = fold["mask_mm"]
from views import (
    add,
    begin,
    circle,
    cross,
    end,
    group,
    label,
    line,
    middle,
    mono,
    navy,
    rect,
    soft,
    teal,
    xy,
)


def save(name):
    v.finish(name, 1800)


def draw_face(top, goal, center):
    group(center - 17.25 * 20, 192 + old_top * 20, 20)
    h = new_h if goal else body_h
    for k in ("SW8", "SW9"):
        y = xy(k)[1]
        rect(-2.33, y - 1.97, 2.8, 3.94, teal, 0.57, navy, 0.075)
    rect(v.W - 0.35, xy("SW1")[1] - 1.65, 2.32, 3.3, soft, 0.32)
    for z in range(12, 0, -1):
        rect(
            -1.5 - z * 0.07,
            0.37 - top - z * 0.051,
            shell + 2 * z * 0.07,
            h + z * 0.119,
            "#314649",
            2.35 + z * 0.06,
            "none",
            0,
            'opacity=".028"',
        )
    rect(-1.5, -top, shell, h, "url(#shell)", 2.3, "#929f9f", 0.10)
    rect(-1.34, -top + 0.14, shell - 0.32, h - 0.39, "none", 2.16, "#fffffb", 0.10)
    g = side - top if goal else 9.13
    frame = g - 1.89 if goal else 4.60
    rect(1.49, frame, 31.52, 31.52 if goal else 33.72, "#14191d", 0.54, "#333b3a", 0.08)
    rect(3.38, g, 27.74, 27.74, "url(#pixel)", 0.10, "#475659", 0.037)
    add(
        f'<path d="M3.55 {g + 0.11} H30.90 L3.55 {g + 18.2}Z" fill="#efffff" opacity=".032"/>'
    )
    # Same diagonal and pixel area. Indicator dot is an optical exit, not an LED footprint.
    lx, ly = old["D101"]["xy"]
    ly = -top + panel_side / 2 if goal else ly
    circle(lx, ly, 0.64, "#146c64", "#fbfcfa", 0.07)
    circle(lx - 0.11, ly - 0.11, 0.35, "#218776")
    x = xy("SW2")[0]
    y = xy("SW4")[1]
    cross(x, y + 0.29, "#9aa09e", "#9aa09e", 0.38)
    cross(x, y, "url(#key)", "#101821", 0.12)
    circle(x, y, 1.65, "#111b28", "#434c58", 0.08)
    for k in ("SW2", "SW3", "SW4", "SW5"):
        u, h = xy(k)
        a = math.degrees(math.atan2(h - y, u - x))
        add(
            f'<path transform="translate({u},{h}) rotate({a})" d="M.6 -.65 L1.4 0 L.6 .65Z" fill="#677281"/>'
        )
    for k, t in (("SW6", "A"), ("SW7", "B")):
        u, h = xy(k)
        circle(u, h + 0.16, 3.56, "#a4a7a6")
        circle(u, h + 0.16, 3.30, "#862342")
        circle(u, h, 3.27, "url(#button)", "#992747", 0.07)
        middle(u, h, t, 2.12, "#fff7fb")
    rect(v.W + 1.20, 20, 0.34, 9, "#717d82", 0.12)
    rect(-1.53, xy("J4")[1] - 4.4, 0.33, 8.8, "#717d82", 0.12)
    end()


def faces():
    begin(1800, 1640, "#e8ece8")
    add(
        '<defs><linearGradient id="pixel" x1="0" y1="0" x2=".62" y2="1"><stop stop-color="#30434f"/><stop offset="1" stop-color="#182734"/></linearGradient><linearGradient id="key" x2="0" y2="1"><stop stop-color="#2d3643"/><stop offset="1" stop-color="#161f2b"/></linearGradient><linearGradient id="button" x2="0" y2="1"><stop stop-color="#ce4269"/><stop offset="1" stop-color="#ae1c48"/></linearGradient></defs>'
    )
    for i, (x, top, t, d) in enumerate(
        [(465, old_top, "2c.04b", 12.53), (1335, new_top, "2c.05", side)]
    ):
        middle(x, 65, t, 48, navy if not i else teal, 700)
        middle(x, 127, f"{d:.2f} mm top   /   {side:.2f} mm sides", 32, soft, 400)
        draw_face(top, bool(i), x)
        middle(x, 1512, f"{shell:.2f} × {new_h if i else body_h:.2f} mm", 35, navy, 600)
    middle(
        900,
        1591,
        "same scale   /   same display size and controls   /   check the ribbon before case design",
        25,
        soft,
        400,
    )
    save("look")


def compare():
    begin(1640, 1050)
    v.banner(
        "one outline, two placements",
        "front and rear at the same scale   /   rear viewed from behind",
    )
    for j, (directory, name) in enumerate([("../pocket-04/", "2c.04b"), ("", "2c.05")]):
        for i, (key, side) in enumerate([("face", "front"), ("back", "rear")]):
            x = 243 + (824 * j) + (i * 342)
            middle(x, 200, name + "   /   " + side, 23, teal if j else navy, 700)
            group(x - v.W * 9.12 / 2, 245, 9.12)
            v.native(directory + key)
            end()
    line(820, 170, 820, 840, "#c2c9c9", 1.5)
    for i, t in enumerate(
        ["the ribbon wraps over the top", "the ribbon passes through the trial slot"]
    ):
        middle(414 + 824 * i, 851, t, 24, navy, 600)
    line(65, 910, 1575, 910, "#c2c9c9", 1.4)
    label(
        69,
        963,
        "all switches, card and usb keep their positions. the processor bypass ring stays in place.",
        22,
        soft,
    )
    label(
        69,
        1004,
        "the two large gold pads are for the cart. the round pads are for programming and diagnostics.",
        22,
        soft,
    )
    v.finish("compare", 2460)


def section():
    begin(1640, 1175)
    v.banner(
        "the ribbon exits below the screen",
        "side section   /   fixed connector, nominal trial bends   /   dimensions in mm",
    )
    # x on this page runs down the board. Vertical axis is exaggerated equally with x in this section.
    s = 53
    dx = 81
    dy = 254

    def X(y):
        return dx + (y - 14) * s

    def Y(z):
        return dy + (z + 7) * s

    dark = "#273649"
    blue = "#205c83"
    copper = "#c47913"
    mist = "#d4e1e9"

    def block(a, b, u, d, c):
        rect(X(a), Y(b), (u - a) * s, (d - b) * s, c, 2)

    block(14, -6.4, 35.65, -4.85, blue)
    block(14, -6.4, 31.12, -6.18, "#77cdb8")
    middle(X(22.7), Y(-5.42), "display", 24, "white", 600)
    block(14, -1.60, 36.85, 0, dark)
    block(38.65, -1.60, 40.55, 0, dark)
    middle(X(25.25), Y(-0.63), "board   /   1.60", 24, "white")
    block(15.68, 0, 22.085, 2.13, "#9baeaf")
    middle(X(18.13), Y(1.7), "J2", 25, navy)
    for ref in ["C28", "D1", "RN111"]:
        t = v.sites[ref]
        _a, b, _c, d = t["court"]
        h = {"C28": 0.5, "D1": 1.55, "RN111": 0.62}[ref]
        block(b, 0, d, h, mist)
        middle(X((b + d) / 2), Y(0.37), ref, 15, navy)
    pts = " ".join(f"{X(a):.3f},{Y(b):.3f}" for a, b in fold["example_yz"])
    add(
        f'<polyline points="{pts}" fill="none" stroke="{copper}" stroke-width="16.9" stroke-linejoin="round"/>'
    )
    add(f'<polyline points="{pts}" fill="none" stroke="#fff5d9" stroke-width="1.6"/>')
    line(X(36.85), Y(-2.38), X(38.65), Y(-2.38), soft, 1.7)
    for t in [36.85, 38.65]:
        line(X(t), Y(-2.55), X(t), Y(-1.70), soft, 1.6)
    label(X(36.62), Y(-2.55), "1.80 mm", 24, navy, 600, "end")
    for x, y, t in [
        (22.0, -3, "3.25  /  trial seat"),
        (27, -6.88, "last active pixel"),
        (33.7, 3.45, "2.70  /  rear height"),
    ]:
        middle(X(x), Y(y), t, 21, navy, 500)
    line(X(28.74), Y(-6.9), X(31.12), Y(-6.4), teal, 1.6)
    label(
        98,
        864,
        "projection of rear obstacles at different x positions. the model does not establish an allowable bend radius.",
        20,
        soft,
    )
    line(68, 893, 1572, 893, "#becbc8", 1.3)
    for x, name, val, note in [
        (72, "aperture", "21.45 × 1.80", "rounded ends  /  radius 0.90"),
        (600, "centered flat width", "17.40", "tip 15.50  /  shoulder unknown"),
        (1130, "printed contact", "−0.02", "below the recommended minimum"),
    ]:
        label(x, 953, name, 24, soft)
        label(x, 1022, val, 38, teal if x < 1100 else "#a64126", 700, "start", mono)
        label(x, 1065, note, 20, navy)
    label(
        72,
        1130,
        "before routing: check the whole tail, tip seating, actuator travel and the permitted bend zones.",
        21,
        navy,
        600,
    )
    v.finish("section", 2460)


def power():
    begin(1640, 1180)
    v.banner(
        "power and pressure",
        "rear view   /   projected distances in mm, not trace lengths",
    )
    colors = ["#ffbf53", "#75e9d8", "#c9b5ff"]
    for j, (data, folder, rev) in enumerate(
        [(old, "../pocket-04/", "2c.04b"), (v.sites, "", "2c.05")]
    ):
        x = 85 + j * 450
        scale = 11.34
        middle(x + 196, 189, rev, 26, teal if j else navy)
        group(x, 235, scale)
        v.native(folder + "back")
        rect(0, 0, v.W, v.H, "#152330", 0, "none", 0, 'opacity=".52"')

        def pad(key, data=data):
            ref, p = key.split(".")
            (a,) = [t["pos"] for t in data[ref]["pads"] if t["pin"] == p]
            return v.W - a[0], a[1]

        for i, (a, b) in enumerate(
            [("J102.1", "U2.10"), ("J102.3", "U2.2"), ("U104.2", "U103.20")]
        ):
            p, q = pad(a), pad(b)
            line(*p, *q, "#162736", 0.41)
            line(*p, *q, colors[i], 0.215)
            for u in [p, q]:
                circle(*u, 0.32, colors[i], navy, 0.06)
        end()
    links = {
        r["role"]: r for r in csv.DictReader(Path("links.csv").read_text().splitlines())
    }
    for i, (role, desc) in enumerate(
        [
            ("game", "battery to game regulator"),
            ("game_ground", "battery to game ground pin"),
            ("pressure", "pressure signal to controller"),
        ]
    ):
        row = links[role]
        y = 259 + 151 * i
        circle(999, y - 7, 10, colors[i], navy, 0.8)
        label(1025, y, desc, 24, navy)
        label(
            1025,
            y + 61,
            f"{float(row['old_mm']):.2f}  →  {float(row['new_mm']):.2f}",
            34,
            teal,
            700,
            "start",
            mono,
        )
    label(979, 737, "a straight line can cross the opening.", 21, soft)
    label(979, 774, "copper has to go around it.", 21, soft)
    label(979, 833, "the sensor now sits below the slot.", 21, navy, 600)
    line(68, 950, 1572, 950, "#bdc8c3", 1.5)
    for i, (key, val) in enumerate(read5("windows").items()):
        x = 85 + 389 * i
        add(f'<g data-strip="{key}">')
        label(
            x,
            1007,
            {
                "out": "cart out",
                "return": "cart return",
                "pack": "pack to cart supply",
                "negative": "pack return",
            }[key],
            23,
            navy,
            600,
        )
        label(
            x,
            1056,
            f"{val['width']:.1f} wide / {val['surface']:.2f} long",
            20,
            teal,
            500,
            "start",
            mono,
        )
        end()
    label(
        85,
        1132,
        "strip samples on both faces   /   excludes vias, shared loads, contact losses and external wires",
        20,
        soft,
    )
    v.finish("power", 2460)


def carrier():
    begin(1640, 1360)
    v.banner(
        "from the pads to the socket",
        "rear and side at the same scale   /   trial volumes, not an enclosure drawing",
    )
    S = 12.25
    origin = 439
    rear = 107
    section = 772
    red = "#ac412c"
    blue = "#175983"
    gold = "#edbd62"
    green = "#b1decc"
    for x, title in [
        (rear + 17.25 * S, "rear   /   seen from behind"),
        (section + 10 * S, "side   /   front at left"),
    ]:
        middle(x, 183, title, 23, navy)

    def positions(side):
        group(section if side else rear, origin, S)
        if side:
            rect(-6, -1.5, 34.3, 59.766667, "#fffefa", 1.35, "#becdc4", 0.12)
            rect(-1.6, 0, 1.6, 36.85, navy)
            rect(-1.6, 38.65, 1.6, v.H - 38.65, navy)
            rect(-4.8, 1.93, 1.55, 33.72, blue, 0.1)
            rect(6.25, 1.2, 7.70, 33, green, 0.25, teal, 0.1)
            group(10.10, 17.7)
            add('<g transform="rotate(-90)">')
            middle(0, 0, "pack   /   7.70", 1.36, teal)
            end()
            end()
            x = stack["axis"]
            path = " ".join(f"{z},{y}" for y, z in fold["example_yz"])
            add(
                f'<polyline points="{path}" stroke="#aa7d23" stroke-width=".26" fill="none"/>'
            )
            rect(
                0,
                39.74,
                13.95,
                4.95,
                "#f3ccdd",
                0.12,
                "#a13763",
                0.09,
                'stroke-dasharray=".42 .22"',
            )
            middle(3.7, 42.65, "air", 1.12, "#882347", 600)
        else:
            rect(-1.5, -1.5, 37.5, 59.766667, "#fffefa", 1.9, "#becdc4", 0.13)
            rect(
                0, 0, v.W, v.H, "#d9e3df", 0.12, teal, 0.10, 'stroke-dasharray=".4 .25"'
            )
            rect(7.9, 1.2, 26, 33, green, 0.27, teal, 0.11)
            middle(10.82, 16, "pack", 1.22, teal)
            rect(1, 38, 11, 15, "#b0d3f4", 0.4, blue, 0.1)
            middle(6.5, 46, "speaker", 1.3, blue)
            for n in ("SW10", "SW11"):
                a, b = xy(n, True)
                circle(a, b, 0.60, navy)
                middle(
                    a,
                    b + 2.26,
                    n.replace("SW10", "boot").replace("SW11", "reset"),
                    1.1,
                    navy,
                    500,
                )
            rect(v.W - 29.1, 36.85, 21.45, 1.8, "#fffefa", 0.9, soft, 0.08)
            x = v.W - 15.5
        a, b, c, d = stack["cart"]
        rect(
            x - 5.25, b, c - a, d - b, gold, 1.30, "#9f5b15", 0.10, 'fill-opacity=".76"'
        )
        line(x - 5.25, -1.5, x + 5.25, -1.5, "#85561a", 0.1)
        middle(x, -10, "16 mm", 1.45, navy)
        middle(x, -7.8, "exposed", 1.05, navy, 500)
        a, b, c, d = stack["socket"]
        rect(x - 6, b, c - a, d - b, "#dea657", 0.32, "#8c551a", 0.1)
        middle(x if side else x - 1, 49, "socket", 1.2, navy)
        if not side:
            u, y = xy("U104", True)
            circle(u, y - 0.59, 1.5, "#882347", "white", 0.08)
            circle(u, y - 0.59, 0.32, "white")
        for i, wire in enumerate(stack["shorter"]["points"]):
            color = red if not i else blue
            pts = " ".join(f"{z if side else v.W - u},{y}" for u, y, z in wire)
            extra = 'stroke-dasharray=".50 .49"' if side and i else ""
            add(
                f'<polyline data-wire="{i + 1}" points="{pts}" fill="none" stroke="{color}" stroke-width=".25" {extra}/>'
            )
            if not side:
                u, y, _ = wire[0]
                rect(v.W - u - 1.25, y - 1.40, 2.5, 2.8, color, 0.15)
                middle(v.W - u, y + 0.15, "−" if i else "+", 1.45, "white")
        end()

    positions(False)
    positions(True)
    for y, z, t, q in [
        (2, 20.95, "axis", "20.95 behind pcb"),
        (28, 14.8, "pack to cart", "1.75 nominal gap"),
        (42, 13.95, "sensor space", "seal still open"),
        (49, 26.95, "socket back", "26.95 behind pcb"),
    ]:
        a = section + z * S
        b = origin + y * S
        line(a, b, 1182, b, navy, 1)
        circle(a, b, 3.5, navy)
        label(1195, b - 4, t, 23, navy, 600)
        label(1195, b + 27, q, 20, soft)
    line(68, 1198, 1572, 1198, "#bac8c4", 1.35)
    label(73, 1250, "diagonal lead model", 25, teal, 700)
    label(
        406,
        1250,
        "57.79 + 64.58 = 122.37 mm   /   both wires overlap in side view",
        23,
        navy,
    )
    label(
        73,
        1304,
        "only 0.30 mm of modeled clearance at the tray and turn. allow for bends, strain relief and plug height.",
        21,
        soft,
    )
    v.finish("carrier", 2460)


if __name__ == "__main__":
    faces()
    compare()
    section()
    power()
    carrier()
