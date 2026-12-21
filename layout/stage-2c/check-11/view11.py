"""Annotate both checked orthographic KiCad views. No attempt to infer the real shoulder."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

root = Path(sys.argv[1])
sites = json.loads(Path("native.json").read_text())["sites"]
W, H = 1800, 1320
paper = "#f5f3ed"
ink = "#16343a"
mute = "#45636a"
jade = "#006f62"
gold = "#ffc056"
aqua = "#82ffde"
orange = "#954b1d"
img = Image.new("RGB", (W, H), paper)


def label(x, y, s, size, color=ink, weight="regular", anchor="lm"):
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans"
        + {"regular": "", "bold": "-Bold", "mono": "Mono"}[weight]
        + ".ttf",
        size,
    )
    d = ImageDraw.Draw(img)
    bounds = d.textbbox((x, y), s, font=font, anchor=anchor)
    assert 0 < bounds[0] < bounds[2] < W and 0 < bounds[1] < bounds[3] < H, (s, bounds)
    d.text((x, y), s, font=font, fill=color, anchor=anchor)


def rule(pts, c, w=2):
    ImageDraw.Draw(img).line(pts, fill=c, width=w, joint="curve")


label(
    66,
    44,
    "POCKET    /    2c.11                                       DISPLAY INTERCONNECT",
    20,
    jade,
    "mono",
)
label(66, 104, "Straight ribbon return", 56, ink, "bold")
label(1732, 98, "Board geometry   /   unverified panel", 25, orange, "bold", "rm")
rule([(66, 156), (1732, 156)], "#b1c6be")
front, back = 358, 1072
Y = 231
S = 16.6
for cx, title, name in [
    (front, "01   Front  /  panel outline", "front"),
    (back, "02   Rear  /  socket entry", "back"),
]:
    label(cx, 193, title, 26, ink, "bold", "mm")
    board = Image.open(root / (name + ".png")).convert("RGBA")
    assert board.size == (1176, 1824)
    alpha = board.getchannel("A")
    # Probe the board edges and slot directly on the saved renders before overlaying guides.
    for x, y in (
        (82, 729),
        (1093, 729),
        (588, 1159),
        (588, 1216),
        (244, 1187),
        (930, 1187),
    ):
        assert alpha.getpixel((x, y)) > 210, (x, y)
    for x, y in ((80, 729), (1096, 729), (588, 1187), (263, 1187), (910, 1187)):
        assert alpha.getpixel((x, y)) < 210, (x, y)
    board.putalpha(alpha.point(lambda v: round(255 * min(1, max(0, (v - 191) / 63)))))
    scale = S / (1012 / 34.5)
    board = board.resize(
        tuple(round(a * scale) for a in board.size), Image.Resampling.LANCZOS
    )
    px = round(cx - board.width / 2)
    py = round(Y - 80 * scale)
    mask = board.getchannel("A")
    shade = Image.new("L", img.size, 0)
    shade.paste(mask, (px + 3, py + 10))
    img.paste("#b9c4b9", (0, 0, W, H), shade.filter(ImageFilter.GaussianBlur(11)))
    img.paste(board, (px, py), mask)

    def pos(x, y, cx=cx, name=name):
        return (
            round(cx + (x - 17.25) * S * (1 if name == "front" else -1)),
            round(Y + y * S),
        )

    def rect(x, u, y, v, cx=cx):
        return ((cx - x * S, Y + y * S), (cx + u * S, Y + v * S))

    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle(
        rect(11.30, 11.30, 36.85, 38.65),
        radius=15,
        fill="#112725",
        outline=gold,
        width=3,
    )
    if name == "front":
        d.rounded_rectangle(
            rect(15.76, 15.76, 1.93, 35.65),
            radius=7,
            fill=(10, 35, 42, 224),
            outline="#9de7d4",
            width=3,
        )
        d.rectangle(
            rect(13.87, 13.87, 3.38, 31.12),
            fill=(31, 69, 77, 180),
            outline="#6a9f9a",
            width=2,
        )
        label(cx, Y + 14 * S, "ER-TFT1.54-3", 27, "#cdf6e8", "bold", "mm")
        label(
            cx, Y + 16.6 * S, "nominal panel position", 21, "#d4e7e2", "regular", "mm"
        )
        label(cx, Y + 24 * S, "x = 17.25 mm", 24, aqua, "mono", "mm")
        d = ImageDraw.Draw(img, "RGBA")
        for start, stop in ((1.93, 11.5), (19, 22), (26, 35.65)):
            for off in range(round(start * S), round(stop * S) - 6, 18):
                d.line([(cx, Y + off), (cx, Y + off + 9)], fill=aqua, width=3)
        d.rectangle(
            rect(7.75, 7.75, 35.65, 37.75),
            fill=(255, 178, 64, 187),
            outline=gold,
            width=2,
        )
        d.line([pos(17.25, 35.35), pos(17.25, 37.75)], fill=aqua, width=4)
        a, b = pos(5.95, 37.75), pos(28.55, 37.75)
        for x, _ in (a, b):
            d.line([(x, a[1] + 20), (x, a[1] + 44)], fill=gold, width=2)
        d.line([(a[0], a[1] + 37), (b[0], a[1] + 37)], fill=gold, width=2)
        d.rounded_rectangle(
            [(cx - 116, a[1] + 20), (cx + 116, a[1] + 54)], radius=4, fill="#122f30"
        )
        label(cx, a[1] + 36, "22.60 × 1.80 mm", 21, gold, "bold", "mm")
    else:
        d.rectangle(
            rect(7.75, 7.75, 22.435, 37.75),
            fill=(255, 179, 64, 70),
            outline=gold,
            width=3,
        )
        for x in [17.25 - 7.25 + i * 0.5 for i in range(30)]:
            d.line([pos(x, 22.50), pos(x, 23.35)], fill=gold, width=2)
        d.line([pos(17.25, 37.75), pos(17.25, 23.50)], fill=aqua, width=4)
        d.polygon([pos(16.65, 24.65), pos(17.85, 24.65), pos(17.25, 23.45)], fill=aqua)
        label(cx, Y + 19.95 * S, "J2", 25, "white", "bold", "mm")
        for x, txt in [(10, "30"), (24.5, "1")]:
            label(pos(x, 19.95)[0], Y + 19.95 * S, txt, 18, "white", "mono", "mm")
        for key in ["Q1", "R21", "R22", "U3", "C25", "R8", "R111", "R112"]:
            x, y, u, v = sites[key]["court"]
            r0 = pos(u, y)
            r1 = pos(x, v)
            d = ImageDraw.Draw(img, "RGBA")
            d.rounded_rectangle([r0, r1], radius=5, outline=aqua, width=2)
        for y, txt, sub, x in [
            (11.1, "Backlight", "Q1  R21  R22", 15.36),
            (21.6, "Socket", "30 contacts", 7.55),
            (37.75, "Slot", "on the same axis", 5.95),
        ]:
            u, v = pos(x, y)
            u += 5
            d.ellipse((u - 5, v - 5, u + 5, v + 5), fill=aqua)
            rule([(u, v), (1372, v)], "#b4f6e2")
            rule([(1372, v), (1410, v)], jade)
            label(1424, v - 12, txt, 25, ink, "bold")
            label(1424, v + 22, sub, 21, mute, "regular")
        label(1424, 1014, "Also moved", 22, jade, "bold")
        label(1424, 1053, "U3  C25  R8", 20, ink, "mono")
        label(1424, 1090, "R111  R112", 20, ink, "mono")
    d = ImageDraw.Draw(img, "RGBA")
    x, y = pos(17.25, 37.75)
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=aqua, outline=ink, width=2)
rule([(66, 1216), (1732, 1216)], "#b1c6be")
label(
    66,
    1261,
    "Gold shows a 15.50 mm test strip, not the wider shoulder. Check the untrimmed ribbon flat before fabrication.",
    25,
    ink,
)
img.save("axis.png", optimize=True)
img.resize((1080, 792), Image.Resampling.LANCZOS).save("axis-preview.png")
