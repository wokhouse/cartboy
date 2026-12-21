"""Searchable assembly proof, not a pick-and-place file. Run in exported 14 directory."""

import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import pymupdf as pdf

base = Path(sys.argv[1])
doc = pdf.open()
read = lambda p: list(csv.DictReader(Path(p).read_text().splitlines()))
parts = {t["ref"]: t for t in read(base / "inspection.csv")}
data = json.loads(Path("scan.json").read_text())["parts"]
env = {t["ref"]: t for t in read("envelopes.csv")}
assert set(env) == set(parts)
contacts = read(base / "contacts.csv")
pads = {r: [a for a in contacts if a["ref"] == r] for r in data}
fonts = {
    a: "/usr/share/fonts/truetype/dejavu/DejaVuSans" + b + ".ttf"
    for a, b in [("reg", ""), ("strong", "-Bold"), ("code", "Mono")]
}
f = {a: pdf.Font(fontfile=b) for a, b in fonts.items()}


def col(t):
    return tuple(n / 255 for n in bytes.fromhex(t))


ink = col("143032")
quiet = col("415f5e")
green = col("006d62")
mint = col("e1f1eb")
orange = col("a23c15")
sand = col("fff1dc")
pale = col("f6f7f3")
line = col("b1c7c0")
white = (1, 1, 1)
W, H = 760, 1050


def label(x, y, s, size=10, c=ink, font="reg", align="left", maxw=None):
    s = str(s)
    w = f[font].text_length(s, fontsize=size)
    if maxw and w > maxw:
        size *= maxw / w
        w = maxw
    x -= w * {"left": 0, "mid": 0.5, "right": 1}[align]
    assert 0 < x and x + w < W and 0 < y < H and size >= 4.1, (s, x, y, size)
    page.insert_text((x, y), s, fontsize=size, color=c, fontname=font, overlay=True)


def lineat(x, y, u, v, color=line, width=0.6):
    page.draw_line((x, y), (u, v), width=width, color=color)


def box(x, y, u, v, color, stroke=None, width=0.5):
    page.draw_rect((x, y, u, v), color=stroke, fill=color, width=width)


def dot(x, y, r, c=orange, border=None):
    page.draw_circle((x, y), r, fill=c, color=border, width=0.5)


def sheet(title, kind, subtitle):
    global page
    page = doc.new_page(width=W, height=H)
    for a, b in fonts.items():
        page.insert_font(fontname=a, fontfile=b)
    box(0, 0, W, H, pale)
    label(36, 32, "POCKET    /    2c.14     +     " + kind, 10, green, "code")
    label(724, 32, f"{len(doc):02}   /   05", 10, green, "code", "right")
    lineat(36, 43, 724, 43)
    label(35, 81, title, 27, ink, "strong")
    label(36, 105, subtitle, 10.5, quiet, maxw=688)
    lineat(36, 1007, 724, 1007)
    label(36, 1027, "ASSEMBLY REVIEW   /   HOLD ORDER AND POWER", 9, orange, "strong")
    label(
        724,
        1027,
        "mm    /    viewed face    /    not to scale",
        9,
        quiet,
        "code",
        "right",
    )


def refkey(r):
    match = re.fullmatch(r"([A-Z]+)([0-9]+)", r)
    assert match
    return match[1], int(match[2])


seen = []
for face, side in [("F", "Front"), ("B", "Rear")]:
    other = "screen up, USB left" if face == "F" else "screen up, USB right"
    sheet(
        side + " placement map",
        "IDENTIFICATION",
        other[0].upper()
        + other[1:]
        + ". Orange = pad 1 on indexed parts and switches. Teal = exposed contacts. These are drawing labels, not the printed ink.",
    )
    scale = 14.7
    left, top = 39, 136
    X = lambda x, left=left, face=face, scale=scale: (
        left + (x if face == "F" else 34.5 - x) * scale
    )
    Y = lambda y, top=top, scale=scale: top + y * scale
    for y in range(0, 56, 5):
        label(28, Y(y) + 2, str(y), 7, quiet, "code", "right")
        lineat(33, Y(y), 38, Y(y))
    for x in range(0, 35, 5):
        label(left + x * scale, 128, x, 7, quiet, "code", "mid")
    page.draw_rect(
        (left, top, left + 34.5 * scale, Y(56.5)),
        radius=2.75 / 34.5,
        color=green,
        fill=white,
        width=1.3,
    )
    lineat(X(6.85), Y(37.75), X(27.65), Y(37.75), mint, 1.8 * scale)
    for t in [6.85, 27.65]:
        dot(X(t), Y(37.75), 0.9 * scale, mint)
    label(X(17.25), Y(37.75) + 3, "DISPLAY FLEX", 8, green, "code", "mid")
    for r, k in data.items():
        x, y = k["xy"]
        if r.startswith("H"):
            dot(X(x), Y(y), 1.70 * scale, pale, line)
            label(X(x), Y(y) + 3, r, 10, quiet, "code", "mid")
            continue
        if k["face"] != face:
            continue
        seen.append(r)
        if r not in parts:
            a = pads[r][0]
            w, h = float(a["w"]) * scale, float(a["h"]) * scale
            if r.startswith("P"):
                box(X(x) - w / 2, Y(y) - h / 2, X(x) + w / 2, Y(y) + h / 2, green)
            else:
                dot(X(x), Y(y), max(w / 2, 10.5), green)
            label(X(x), Y(y) + 2.3, r, 7, white, "strong", "mid", max(w - 3, 19.5))
            continue
        t = env[r]
        x1, x2 = sorted((X(float(t["x_min"])), X(float(t["x_max"]))))
        y1, y2 = Y(float(t["y_min"])), Y(float(t["y_max"]))
        hue = (
            sand
            if r.startswith("SW")
            else (mint if r.startswith(("U", "J", "Q", "L", "D", "Y")) else pale)
        )
        box(x1, y1, x2, y2, hue, line)
        if r.startswith("SW"):
            for a in pads[r]:
                px = left + float(a["x_view"]) * scale
                py = Y(float(a["y"]))
                w = float(a["w"]) * scale
                h = float(a["h"]) * scale
                if float(a["drill_x"]):
                    dot(px, py, w / 2, white, quiet)
                else:
                    box(px - w / 2, py - h / 2, px + w / 2, py + h / 2, col("efd3a9"))
        if r.startswith(("U", "Q", "D", "J", "L", "Y", "SW")):
            x0, y0 = map(float, parts[r]["pad1_view"].split(","))
            dot(left + x0 * scale, Y(y0), 3.05, orange)
        if r == "U104":
            dot(X(17.25), Y(52.22), 0.25 * scale, green)
        if r == "SW1":
            label(X(32.4), Y(36.85) + 3, r, 9, ink, "strong", "mid")
        else:
            height = y2 - y1
            width = x2 - x1
            sz = min(12, height * 0.82)
            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2
            if width < height and width < 19:
                sz = min(
                    9,
                    0.81 * width,
                    (height - 1) / f["strong"].text_length(r, fontsize=1),
                )
                assert sz >= 4.1, (r, sz)
                page.insert_text(
                    (
                        cx + sz * 0.34,
                        cy + f["strong"].text_length(r, fontsize=sz) * 0.5,
                    ),
                    r,
                    fontname="strong",
                    fontsize=sz,
                    color=ink,
                    rotate=90,
                )
            else:
                label(cx, cy + 0.34 * sz, r, sz, ink, "strong", "mid", width - 0.8)
    probes = [r for r in data if r.startswith(("TP", "P")) and data[r]["face"] == face]
    label(566, 151, "Contact map", 13, green, "strong")
    yy = 180
    for r in sorted(probes, key=refkey):
        label(566, yy, r, 9, green, "code")
        label(610, yy, pads[r][0]["net"], 9.5, ink, "code")
        yy += 20
    label(566, 409, "Orientation", 13, green, "strong")
    notes = (
        [
            ("SW1", "Right edge. Up = game on.", "Not a pack disconnect."),
            ("SW8 / SW9", "Select / Start plungers", "face out to the left."),
            ("SW2–SW7", "Up, down, left, right, A, B.", "Top-actuated, two contacts."),
            ("D101", "Top LED. Pin 1 upper right.", "Cathodes on the top edge."),
            ("L1", "Winding dot goes down,", "toward CORE_1V1."),
            ("J5", "Card enters from right.", "Keep the grip path clear."),
            ("U1", "RP2354A. Index lower left.", "55–59 are not spare GPIO."),
        ]
        if face == "F"
        else [
            ("J102", "Top to bottom: GND, TS,", "PACK. Verify actual harness."),
            ("J2", "Cable enters from below.", "Fingers face the board."),
            ("J4", "USB opens to the right.", "Four shell joints need solder."),
            ("J3", "Speaker pair, not ground.", "Pin 1 below pin 2."),
            ("D1", "Follow the dot, not text.", "Do not swap VBUS and GND."),
            ("U104", "Lid at y 52.22, board bore", "at y 53.40. Do not align."),
            ("L102", "Ends left and right.", "Check against actual tape."),
        ]
    )
    for j, (a, b, c) in enumerate(notes):
        yy = 442 + j * 74
        label(566, yy, a, 10, ink, "strong")
        label(566, yy + 17, b, 10, quiet, maxw=156)
        label(566, yy + 32, c, 10, quiet, maxw=156)
    label(
        38,
        990,
        "Part shapes show nominal model bounds. See the native files for exact lands and drills.",
        9,
        quiet,
    )
assert Counter(seen) == Counter([r for r in data if not r.startswith("H")])
sheet(
    "Check the switch feet, not just the lever",
    "SWITCH DETAIL",
    "SW1   /   PCM12SMTR   /   C221841      •      Front, right edge. Copper is solid. Dashed red is the centered 1.13 mm gap trial, not a proposed edit.",
)
x = lambda v: 50 + 58 * (v - 29)
y = lambda v: 176 + 58 * (v - 32.30)
box(48, 139, x(34.5), 717, white)
lineat(x(34.5), 139, x(34.5), 717, green, 1.4)
label(x(34.5), 132, "BOARD EDGE", 8, green, "code", "right")
for a in pads["SW1"]:
    xc = float(a["x_front"])
    yc = float(a["y"])
    w = float(a["w"])
    h = float(a["h"])
    n = a["pin"]
    if float(a["drill_x"]):
        dot(x(xc), y(yc), w / 2 * 58, pale, green)
        label(x(xc), y(yc) + 3, "0.90", 8, green, "code", "mid")
        continue
    box(
        x(xc - w / 2),
        y(yc - h / 2),
        x(xc + w / 2),
        y(yc + h / 2),
        green if n else col("eec998"),
    )
    if n:
        label(x(xc), y(yc) + 4, n + "   " + a["net"], 10, white, "strong", "mid", 80)
    else:
        c = 32.38 + math.copysign((1.13 + 0.80) / 2, xc - 32.38)
        page.draw_rect(
            (x(c - 0.4), y(yc - 0.5), x(c + 0.4), y(yc + 0.5)),
            color=orange,
            dashes="[4 2] 0",
            width=1.3,
        )
lineat(x(31.67), y(33.2), x(33.08), y(33.2), ink)
label(x(32.375), y(33.2) - 6, "1.41", 11, ink, "strong", "mid")
for yy, t in [(36.10, "ON"), (37.60, "OFF")]:
    box(x(34.52), y(yy - 0.65), x(35.18), y(yy + 0.65), mint, green)
    label(x(34.85), y(yy) + 4, t, 10, ink, "strong", "mid")
for i, (a, ls) in enumerate(
    [
        (
            "Orientation",
            [
                "Pin 1 is below the close pair.",
                "Up: 2–3, PACK to REG_EN.",
                "Down: 1–2, pulled off.",
                "Both peg holes still fit a half-turn.",
            ],
        ),
        (
            "Four shell lands",
            [
                "Actual inside gap: 1.41 mm.",
                "C&K p. 2: 1.13 mm (.045 in).",
                "The 1.00 × 0.80 mm pads match;",
                "their transverse positions differ.",
            ],
        ),
        (
            "Why not shift them?",
            [
                "Centering the drawing on the pegs",
                "leaves about 0.048 mm to a via",
                "and 0.055 mm to CTRL_RX.",
                "Board rule: 0.16 mm.",
            ],
        ),
        (
            "Ask for a marked overlay",
            [
                "Confirm the exact reel, peg fit,",
                "pin 1, lever direction, four feet",
                "and land overlap before assembly.",
                "Do not approve from a 3D view.",
            ],
        ),
    ]
):
    yy = 171 + i * 144
    label(445, yy, a, 15, orange if i == 1 else green, "strong")
    for j, l in enumerate(ls):
        label(445, yy + 23 + 18 * j, l, 12, ink, maxw=271)
lineat(36, 740, 724, 740)
label(36, 777, "Ten Omron switches", 17, green, "strong")
label(
    36,
    806,
    "SW2–SW7 and SW10–SW11: B3U-1000P, top press. SW8–SW9: B3U-3000P, side press.",
    11,
)
label(
    36,
    830,
    "Each has two terminals, no boss and no ground tab. Lands 0.80 × 1.70; gap 2.60; outer span 4.20.",
    11,
)
label(
    36,
    854,
    "A rotated side switch can pass continuity and still face inward. Require a left-facing plunger in the assembly preview.",
    11,
    maxw=680,
)
label(36, 912, "Drawing references", 10, green, "strong")
label(
    36,
    932,
    "Littelfuse / C&K PCM Series, 03/14/25, p. 2, PC Mounting. Omron B3U, pp. 2–3, PCB Pad (top view).",
    10,
    quiet,
)
label(
    36,
    952,
    "See check-13/reviews/01-switches.md for measurements and interference checks. Lever detents shown schematically.",
    10,
    quiet,
    maxw=682,
)
for side in ("F", "B"):
    items = sorted([r for r, a in parts.items() if a["face"] == side], key=refkey)
    pitch = 838 / len(items)
    sheet(
        ("Front" if side == "F" else "Rear") + f"   /   {len(items)} fitted parts",
        "PLACEMENT INDEX",
        "KiCad angle, not feeder rotation. X and Y are placement origins from this face’s upper left, display above keys. Pin centers: check-13/inspection.csv.",
    )
    for pos, t in [
        (39, "REF"),
        (110, "ORDER CODE"),
        (200, "EXACT PART"),
        (442, "VALUE"),
        (584, "X"),
        (635, "Y"),
        (688, "DEG"),
    ]:
        label(pos, 136, t, 9, green, "strong")
    for i, r in enumerate(items):
        a = parts[r]
        yy = 153 + pitch * i
        if not i % 2:
            box(35, yy - 10, 725, yy + pitch - 10, mint)
        for pos, key, maxw in [
            (39, "ref", 67),
            (110, "code", 85),
            (200, "mpn", 238),
            (442, "value", 135),
            (584, "x_center_view", 48),
            (635, "y_center", 46),
            (688, "kicad_degrees", 35),
        ]:
            t = a[key]
            t = t.removesuffix(".0") if key == "kicad_degrees" else t
            label(pos, yy, t, 9, ink, "strong" if key == "ref" else "code", maxw=maxw)
assert len(doc) == 5
doc.set_metadata(
    {"title": "Pocket 2c.14 | Assembly review", "subject": "Not an order package"}
)
doc.subset_fonts()
doc.save("assembly.pdf", garbage=4, deflate=True, no_new_id=True)
with pdf.open("assembly.pdf") as proof:
    for i, face in enumerate("FB"):
        for j in (i, 3 + i):
            got = set(proof[j].get_text().split())
            missing = {r for r, t in parts.items() if t["face"] == face} - got
            assert not missing, (j, missing)
print("5 sheets / all fitted references searchable on both maps and tables")
