"""Register the final KiCad faces at one scale; the marks live off board."""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

root = Path(sys.argv[1])
meta = json.loads(Path("native.json").read_text())
s = meta["sites"]
cream = "#f3f2eb"
ink = "#123336"
green = "#006c61"
slate = "#506569"
line = "#b8cbc5"
light = "#edf2eb"
W, H = 1740, 1410
im = Image.new("RGB", (W, H), cream)
draw = ImageDraw.Draw(im)


def text(x, y, t, size, face="", c=ink, anchor="lm"):
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans" + face + ".ttf", size
    )
    a, b, u, v = draw.textbbox((x, y), t, font=font, anchor=anchor)
    assert 0 < a < u < W and 0 < b < v < H, t
    draw.text((x, y), t, c, font, anchor=anchor)


def rule(y):
    draw.line((66, y, W - 66, y), line, 2)


text(66, 53, "POCKET    /    2c.12      +      MECHANICAL REVIEW", 22, "Mono", green)
text(W - 66, 53, "34.50  ×  56.73 mm     /     R1.20", 23, "Mono", slate, "rm")
text(63, 121, "Four M3 mounts", 60, "-Bold")
text(W - 66, 123, "29.00 × 51.00 mm between centers", 33, "", ink, "rm")
rule(181)
for side, cx, caption in [
    ("front", 462, "Front   /   screw heads"),
    ("back", 1278, "Rear   /   insert side"),
]:
    a = Image.open(root / (side + ".png")).convert("RGBA")
    assert a.size == (1176, 1824)
    alpha = a.getchannel("A")

    def px(x, y):
        return round(82 + (x if side == "front" else 34.5 - x) * (1012 / 34.5)), round(
            80 + 29.33333 * y
        )

    for k in ("H1", "H2", "H3", "H4"):
        x, y = s[k]["xy"]
        u, v = px(x, y)
        assert all(
            alpha.getpixel((u + dx, v + dy)) < 210
            for dx, dy in ((0, 0), (-40, 0), (40, 0), (0, -40), (0, 40))
        )
        assert all(
            alpha.getpixel((u + dx, v + dy)) > 210
            for dx, dy in ((-55, 0), (55, 0), (0, -55), (0, 55))
        )
    assert (
        alpha.getpixel(px(17.25, 37.75)) < 210
        and alpha.getpixel(px(17.25, 39.25)) > 210
    )
    # Both openings see the dark package, not transparent background.
    x0, y0 = px(17.25, 53.40 if side == "front" else 52.22)
    assert (
        max(a.getpixel((x0, y0))[:3]) < 25
        and min(max(a.getpixel((x0 + dx, y0))[:3]) for dx in (-12, 12)) > 45
    )
    a.putalpha(alpha.point(lambda v: round(255 * min(1, max(0, (v - 191) / 63)))))
    factor = 17.0 / 29.33333333
    a = a.resize(tuple(round(i * factor) for i in a.size), Image.Resampling.LANCZOS)
    xx = cx - a.width // 2
    yy = 241
    shade = Image.new("RGB", a.size, ink)
    mask = a.getchannel("A")
    im.paste(
        shade,
        (xx + 3, yy + 9),
        mask.filter(ImageFilter.GaussianBlur(10)).point(lambda v: round(0.19 * v)),
    )
    im.paste(a, (xx, yy), mask)
    text(cx, 231, caption, 27, "-Bold", ink, "mm")
    for k in ("H1", "H2", "H3", "H4"):
        x, y = s[k]["xy"]
        px0, py0 = px(x, y)
        u = round(xx + px0 * factor)
        v = round(yy + py0 * factor)
        dir = -1 if u < cx else 1
        draw.line((u + dir * 59, v, u + dir * 90, v), green, 2)
        text(u + dir * 118, v, k, 21, "Mono", green, "mm")
    u, v = px(17.25, 53.40 if side == "front" else 52.22)
    u = round(xx + u * factor)
    v = round(yy + v * factor)
    draw.line((u, 1261, u, 1276), green, 3)
    draw.ellipse((u - 4, 1260, u + 4, 1268), fill=green)
    text(
        cx,
        1301,
        "Board port    y 53.40" if side == "front" else "Sensor lid    y 52.22",
        24,
        "-Bold",
        green,
        "mm",
    )
rule(1340)
text(
    66,
    1372,
    "4 × Ø3.40 unplated     /     M3 × 6 low head     /     1.80 rear spacers",
    24,
    "",
    ink,
)
text(W - 66, 1372, "Nominal fit only", 23, "-Bold", "#8c4b26", "rm")
im.save("review.png")
