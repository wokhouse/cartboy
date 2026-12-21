"""US Letter flat-sample optical reference. Print, do not machine. Does not depict the unknown shoulder."""

import json
from pathlib import Path

import pymupdf as pdf

mm = 72 / 25.4
D = pdf.open()
p = D.new_page(width=612, height=792)
ink = (0.08, 0.16, 0.22)
soft = (0.29, 0.36, 0.41)
mint = (0.01, 0.43, 0.36)
amber = (0.72, 0.28, 0.08)
line = (0.73, 0.78, 0.79)


def pt(x, y):
    return pdf.Point(x * mm, y * mm)


def label(x, y, s, size=10, color=ink, bold=False):
    n = p.insert_text(
        pt(x, y), s, fontname="hebo" if bold else "helv", fontsize=size, color=color
    )
    assert n > 0


def rule(x, y, u, v, col=ink, w=0.4):
    p.draw_line(pt(x, y), pt(u, v), color=col, width=w)


def rect(x, y, u, v, col=None, fill=None, w=0.5):
    p.draw_rect(pdf.Rect(pt(x, y), pt(u, v)), color=col, fill=fill, width=w)


def ticks(x, y, length, horiz):
    for i in range(length + 1):
        size = 2.6 if i % 5 == 0 else 1.2
        if horiz:
            rule(x + i, y, x + i, y + size, ink, 0.55)
        else:
            rule(x, y + i, x - size, y + i, ink, 0.55)
    rule(x, y, x + length * horiz, y + length * (not horiz))


def hbar(x, y):
    ticks(x, y, 50, True)
    for i in range(0, 51, 10):
        label(x + i - 1, y + 6, str(i), 7)


fit = json.loads(Path("fit.json").read_text())
a, b = fit["extended"]["straight_crossing_from_root"]
L, R = fit["extended"]["reach_from_center"]
label(
    17,
    19,
    "POCKET    /    2c.10                                          J2     /     ER-TFT1.54-3                                   1 : 1     /     mm",
    9,
    mint,
    True,
)
rule(17, 24, 199, 24, line)
label(17, 37, "Check the ribbon flat", 23, ink, True)
label(
    17,
    45,
    "Print at 100% on US Letter. Disable fit-to-page. Check both reference bars before using the sheet.",
    10,
    soft,
)
hbar(20, 57)
label(80, 59, "50 mm horizontal reference", 9, soft)
ticks(34, 79, 50, False)
label(17, 104, "50 mm", 9, soft)
label(17, 108, "vertical", 8, soft)
# The four marks show the panel outline in its nominal position, NOT a flex template.
x = 66
y = 112.72
for X, dx in ((x - 15.76, 1), (x + 15.76, -1)):
    for Y, dy in ((y - 33.72, 1), (y, -1)):
        rule(X - 4 * dx, Y, X + 2 * dx, Y, mint, 0.7)
        rule(X, Y - 4 * dy, X, Y + 2 * dy, mint, 0.7)
label(x - 10, 93, "face up", 11, soft, True)
label(x - 12, 100, "31.52 x 33.72", 10, soft)
rect(x - L, y + a, x + R, y + b, fill=(0.97, 0.91, 0.86))
rule(x - L, y - 3, x - L, y + 31, amber, 0.7)
rule(x + R, y - 3, x + R, y + 31, amber, 0.7)
rule(x, y - 7, x, y + 36, mint, 0.6)
for yr in [0, 5, 10, 15, 20, 25, 27.95]:
    rule(x - 20, y + yr, x - 17, y + yr, soft, 0.5)
    label(x - 27, y + yr + 1, str(yr), 7, soft)
    if yr in (0, 27.95):
        rule(x - 17, y + yr, x + 17, y + yr, mint, 0.5)
for i in range(30):
    xx = x - 7.25 + i * 0.50
    rect(xx - 0.15, y + 24.45, xx + 0.15, y + 27.95, fill=(0.45, 0.58, 0.60))
label(x - 9, y + 32, "30", 8, mint, True)
label(x + 7, y + 32, "1", 8, mint, True)
label(97, 82, "1   Register the contact row", 12, ink, True)
label(97, 89, "Use the midpoint of contacts 1 and 30, not the glass.", 9)
label(97, 95, "View from the display face: pin 1 to the right.", 9)
label(97, 101, "Record any offset of the glass and bonded root.", 9)
label(97, 115, "2   Trace both edges independently", 12, ink, True)
label(97, 122, "Orange lines: trial limits for a 0.35 mm thick strip.", 9)
label(97, 128, f"From center: {L:.2f} mm toward 30, {R:.2f} mm toward 1.", 9)
label(97, 134, f"Tint: {a:.2f} to {b:.2f} mm from root during the modeled motion.", 9)
label(97, 140, "The distal tail must pass, too. Record thick spots.", 9)
label(97, 146, "No tolerance allowance. These are not cut lines.", 9, amber, True)
rule(17, 157, 199, 157, line)
label(
    17, 168, "3   Photograph both faces with a scale in the same plane", 12, ink, True
)
label(
    17,
    176,
    "Leave the tail untrimmed and unstressed. Capture the backlight joints, stiffener, free bend zones and tip.",
    9,
)
label(
    17,
    183,
    "Use calibrated measurements for the actual decision. A paper overlay cannot resolve the contact tolerance.",
    9,
)
for i, s in enumerate(
    [
        "Tail station from root",
        "Reach toward 30",
        "Reach toward 1",
        "Total thickness",
        "Notes",
    ]
):
    label(17 + 37 * i, 196, s, 8, soft, True)
for i in range(5):
    rule(17, 199 + i * 8, 199, 199 + i * 8, line, 0.5)
label(
    17,
    244,
    "STOP if the shoulder exceeds either limit. Do not bend a joint or use force to test a fit.",
    10,
    amber,
    True,
)
label(
    17,
    251,
    "A pass here does not establish contact, safe bend radius, latch clearance or manufacturing tolerances.",
    9,
    soft,
)
label(17, 263, "SCREEN ONLY     /     NOT FOR FABRICATION OR ASSEMBLY", 8, mint, True)
for word in p.get_text("words"):
    assert word[0] > 12 * mm and word[2] < 204 * mm, word
D.save("gauge.pdf", deflate=True, no_new_id=True)
D.close()
d = pdf.open("gauge.pdf")
p = d[0]
assert len(d) == 1 and "0.35 mm" in p.get_text()
lines = [v for row in p.get_drawings() for v in row["items"] if v[0] == "l"]
for x, y, u, v in [(20, 57, 70, 57), (34, 79, 34, 129)]:
    assert any(
        abs(r[1] - pt(x, y)) < 0.001 and abs(r[2] - pt(u, v)) < 0.001 for r in lines
    )
p.get_pixmap(matrix=pdf.Matrix(1.4, 1.4)).save("gauge-preview.png")
