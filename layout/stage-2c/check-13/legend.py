"""Generate a native, editable legend. No altered nets, model transforms, lands or mask rules."""

import csv
import re
import sys
import uuid
from pathlib import Path

here = Path(__file__).resolve().parent


def fix_usb(text):
    for old, new in [("C25099", "C25100"), ("0402WGF2700TCE", "0402WGF270JTCE")]:
        assert text.count(old) == 2 and new not in text
        text = text.replace(old, new)
    return text


def fix_fab(text, back):
    # The flipped illustration is in the footprint's local coordinates. Do not turn the pads.
    for tag, sign in (("start", -1), ("end", 1)):
        y = sign * (-1 if back else 1)
        old = f"({tag} {sign * 3.5} {y * 3.3})"
        new = f"({tag} {sign * 3.3} {y * 3.5})"
        assert text.count(old) == 1, (old, text.count(old))
        text = text.replace(old, new)
    return text


def make(old):
    assert old.count("2c.12") == 2
    b = (
        fix_usb(old)
        .replace("2c.12", "2c.13")
        .replace("M3 midframe + lower port", "assembly identification")
    )
    key = '\t(footprint "Trial65:FXL0630"'
    pre, p = b.split(key)
    item, post = p.split("\n\t)", 1)
    b = pre + key + fix_fab(item, True) + "\n\t)" + post
    stock = []

    def strip(m):
        if re.search(r'\(layer "[FB]\.SilkS"', m[0]):
            assert "(width 0.12)" in m[0]
            stock.append(m[0])
            return ""
        return m[0]

    b = re.sub(
        r"^\t\t\(fp_(?:line|arc|poly|circle|rect)\n.*?^\t\t\)\n",
        strip,
        b,
        flags=re.DOTALL | re.MULTILINE,
    )
    assert len(stock) == 261, len(stock)
    arts = []
    for key, s, t, x, y, a, w, h, z in list(csv.reader((here / "legends.csv").open()))[
        1:
    ]:
        assert s in "FB" and re.fullmatch("[A-Z0-9 .+/-]+", t)
        uid = uuid.uuid5(uuid.NAMESPACE_URL, "pocket:2c.13/legend/" + key)
        just = "(justify mirror)" if s == "B" else ""
        arts.append(
            f'(gr_text "{t}" (at {100 + float(x):.5f} {35 + float(y):.5f} {a}) (layer "{s}.SilkS") (uuid "{uid}") (effects (font (size {h} {w})(thickness {z})) {just}))'
        )
    # A 0.04 mm segment with round ends makes a solid, editable 0.52 x 0.48 index.
    for r, s, x, y in list(csv.reader((here / "marks.csv").open()))[1:]:
        uid = uuid.uuid5(uuid.NAMESPACE_URL, "pocket:2c.13/index/" + r)
        x, y = 100 + float(x), 35 + float(y)
        arts.append(
            f'(gr_line (start {x - 0.02:.5f} {y:.5f})(end {x + 0.02:.5f} {y:.5f})(stroke (width 0.48)(type solid))(layer "{s}.SilkS")(uuid "{uid}"))'
        )
    return b.replace("\t(gr_text ", "\n".join(arts) + "\n\t(gr_text ", 1)


if __name__ == "__main__":
    src = Path(sys.argv[1]) / "Pocket.kicad_pcb"
    target = Path("Pocket.kicad_pcb")
    assert src.resolve() != target.resolve()
    target.write_text(make(src.read_text()))
    for file in ("parts.csv", "USB.kicad_sch"):
        Path(file).write_bytes(
            fix_usb((src.parent / file).read_bytes().decode()).encode()
        )
    name = "Trial65.pretty/FXL0630.kicad_mod"
    Path(name).write_text(fix_fab((src.parent / name).read_text(), False))
    for name in ["copper.json", "report.json"]:
        text = (src.parent / name).read_text()
        assert text.count("2c.12") == 1
        Path(name).write_text(text.replace("2c.12", "2c.13"))
    m = (src.parent / "models.csv").read_bytes()
    old = b"FXL0630.step,-3.5,-3.365,3.5,3.365,0.0,2.942"
    assert m.count(old) == 1
    Path("models.csv").write_bytes(
        m.replace(old, b"FXL0630.step,-3.3,-3.5,3.3,3.5,0.0,3.0")
    )
