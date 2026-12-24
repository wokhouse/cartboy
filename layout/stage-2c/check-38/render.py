import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

sys.path.insert(0, str(Path(sys.argv[1]) / "check-33"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shape import Face, H, W, board, sh, stroke, svg, union_all
from verify_ink import gerber


def masks(f, p, sc):
    m = Image.new("L", (round(W * sc), round(H * sc)), 0)
    a = ImageDraw.Draw(m)
    for q in sorted(sh.get_parts(p), key=lambda x: -x.area):
        if q.is_empty:
            continue

        def fill(seq, val):
            a.polygon([(round(x * sc), round(y * sc)) for x, y in seq.coords], val)

        fill(q.exterior, 255)
        for r in q.interiors:
            fill(r, 0)
    return m if f.s == "F" else m.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def proof(f):
    sc = 48
    s = f.s
    mw, mh = round(W * sc), round(H * sc)

    def mask(g):
        return masks(f, g, sc * 2).resize((mw, mh), Image.Resampling.LANCZOS)

    outline = board.difference(f.geom["drill"])
    cu = svg(f.d, s, "Cu")
    pad = f.geom["mask"]
    metal = pad.intersection(cu)
    base = mask(outline)
    pen = union_all([stroke((x, y), (u, v), w) for x, y, u, v, w in gerber(f.d, s)])

    if s == "F":
        from air import ring

        pen = pen.union(ring(f)[0])

    def gradient(start, stop, angle=False):
        col = np.array(ImageColor.getrgb(start), dtype=np.float32)
        end = np.array(ImageColor.getrgb(stop), dtype=np.float32)
        t = (
            np.linspace(0, 1, mh, dtype=np.float32)[:, None] * 0.84
            + np.linspace(0, 1, mw, dtype=np.float32)[None, :] * 0.16
        )
        if angle:
            t = 0.16 + 0.72 * (0.5 + 0.5 * np.sin(19 * t + 0.32))
        return Image.fromarray((col + (end - col) * t[:, :, None]).astype(np.uint8))

    im = gradient("#bb0d21", "#760318")
    im.paste(gradient("#cc1026", "#8f0815"), mask=mask(cu))
    im.paste("#191931", mask=mask(pad))
    im.paste(gradient("#ffe18e", "#eca855", True), mask=mask(metal))
    im.paste("#ffe6aa", mask=mask(metal.boundary.buffer(0.017).intersection(metal)))
    im.paste("#161832", mask=mask(f.geom["drill"].buffer(0.021)))
    im.paste("#fffaf1", mask=mask(pen))
    im.paste("#ec5664", mask=mask(board.boundary.buffer(0.02)))
    im.putalpha(base)
    im.save(s + ".png")


def twin():
    border = 125
    gap = 113
    imgs = [Image.open(s + ".png") for s in "FB"]
    w, h = imgs[0].size
    plate = Image.new("RGB", (2 * w + 2 * border + gap, h + border * 2 + 86), "#181317")
    a = ImageDraw.Draw(plate)
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono"
    for i, im in enumerate(imgs):
        x = border + (w + gap) * i
        y = border + 50
        a.text(
            (x, y - 65),
            "CARTBOY   /   2c.38",
            font=ImageFont.truetype(font + "-Bold.ttf", 39),
            fill="#e3e0f3",
            anchor="ls",
        )
        a.text(
            (x + w, y - 65),
            ["01     FRONT", "02     REAR"][i],
            font=ImageFont.truetype(font + ".ttf", 38),
            fill="#ffb9aa",
            anchor="rs",
        )
        plate.paste("#542331", (x, y + 8, x + w, y + 8 + h), im.getchannel("A"))
        plate.paste(im, (x, y), im)
    a.text(
        (plate.width // 2, h + y + 84),
        "SILKSCREEN REVIEW     /     DO NOT BUILD OR POWER",
        font=ImageFont.truetype(font + ".ttf", 29),
        fill="#d6bdbc",
        anchor="ms",
    )
    plate.resize(
        (2400, round(2400 * plate.height / plate.width)), Image.Resampling.LANCZOS
    ).save("proof.png")


if __name__ == "__main__":
    if len(sys.argv) > 3:
        proof(Face(sys.argv[2], sys.argv[3]))
    else:
        twin()
