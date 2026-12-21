"""Front-coordinate, US Letter integration sheets. No production artwork."""

import csv
import json
from pathlib import Path

import pymupdf as f

mm = 72 / 25.4
doc = f.open()
d = json.loads(Path("integration.json").read_text())
N = json.loads(Path("native.json").read_text())
S = N["sites"]
I = {r["feature"]: r for r in csv.DictReader(Path("interfaces.csv").open())}
W = 34.5
H = 56.733333
ink = (0.065, 0.19, 0.22)
green = (0.015, 0.42, 0.35)
copper = (0.75, 0.29, 0.09)
grey = (0.28, 0.365, 0.395)
grid = (0.71, 0.79, 0.78)
light = (0.94, 0.96, 0.95)
mint = (0.83, 0.94, 0.91)
peach = (0.99, 0.925, 0.85)
white = (1, 1, 1)
blue = (0.18, 0.32, 0.68)


def put(x, y, t, size=9, col=ink, bold=False, align="l", mono=False):
    ff = "cour" if mono else "hebo" if bold else "helv"
    w = f.get_text_length(t, fontname=ff, fontsize=size)
    if align == "r":
        x -= w
    if align == "c":
        x -= w / 2
    assert x > 12 and x + w < 600 and 17 < y < 778, (x, y, t, w)
    p.insert_text((x, y), t, fontsize=size, fontname=ff, color=col)


def line(x, y, u, v, col=grid, width=0.75, style=None):
    p.draw_line((x, y), (u, v), color=col, width=width, dashes=style)


def rect(x, y, u, v, fill=None, col=grid, width=0.7):
    p.draw_rect((x, y, u, v), fill=fill, color=col, width=width)


def disk(x, y, r, fill=white, col=ink, width=0.7):
    p.draw_circle((x, y), r, fill=fill, color=col, width=width)


def begin(num, title, desc):
    global p
    p = doc.new_page(width=612, height=792)
    put(
        36, 36, "POCKET   /   2c.12     +     ENCLOSURE INTERFACES", 9, green, mono=True
    )
    put(576, 36, f"0{num}    /    03", 9, grey, align="r", mono=True)
    put(35, 75, title, 25, ink, True)
    put(36, 96, desc, 10, grey)
    line(36, 111, 576, 111)
    line(36, 744, 576, 744)
    put(36, 762, "DISCONNECTED REVIEW   /   NO ORDER OR POWER", 8, copper, True)
    put(
        576,
        762,
        "Dimensions in mm     /     PCB top left, front view",
        8,
        grey,
        align="r",
    )


def datum(x, y, ratio):
    global X, Y, T
    T = mm * ratio
    X = lambda u: x + u * T
    Y = lambda v: y + v * T
    # True R1.20 profile. Rounded path uses native cubic quarter arcs.
    s = p.new_shape()
    r = 1.2
    q = [(r, 0), (W - r, 0), (W, r), (W, H - r), (W - r, H), (r, H), (0, H - r), (0, r)]
    for i in range(4):
        a, b, c = q[2 * i], q[2 * i + 1], q[(2 * i + 2) % 8]
        s.draw_line((X(a[0]), Y(a[1])), (X(b[0]), Y(b[1])))
        x0, y0 = [(W - r, r), (W - r, H - r), (r, H - r), (r, r)][i]
        u = 0.5522847498
        s.draw_bezier(
            (X(b[0]), Y(b[1])),
            (X(b[0] + u * (c[0] - x0)), Y(b[1] + u * (c[1] - y0))),
            (X(c[0] + u * (b[0] - x0)), Y(c[1] + u * (b[1] - y0))),
            (X(c[0]), Y(c[1])),
        )
    s.finish(color=ink, width=0.7, fill=light, closePath=True)
    s.commit()


def bx(a, b, c, e, fill=white, col=green):
    rect(X(a), Y(b), X(c), Y(e), fill, col)


def circ(a, b, r, fill=white, col=green):
    disk(X(a), Y(b), T * r, fill, col)


def pt(i):
    return float(I[i]["x_front"]), float(I[i]["y_down"])


def marks(large=True, labels=True):
    for k in sorted(d["mounts"]):
        x, y = pt(k)
        if large:
            circ(x, y, 2.75, None, copper)
        circ(x, y, 1.7, white, ink)
        l = 2.2 * T
        line(X(x) - l, Y(y), X(x) + l, Y(y), green, 0.45)
        line(X(x), Y(y) - l, X(x), Y(y) + l, green, 0.45)
        if labels:
            put(X(x), Y(y) + 2.3, k, 6.7, ink, True, "c")
    for col, w in [(green, 1.8 * T + 0.95), (white, 1.8 * T)]:
        p.draw_line(
            (X(6.85), Y(37.75)), (X(27.65), Y(37.75)), color=col, width=w, lineCap=1
        )
    x, y = pt("U104 PCB")
    circ(x, y, 0.25, ink, ink)


def dim(x, y, u, v, label):
    line(x, y, u, v, ink, 0.65)
    for a, b in [(x, y), (u, v)]:
        line(a - 2.6, b + 3, a + 2.6, b - 3, ink, 0.75)
    if v == y:
        put((x + u) / 2, y - 6, label, 8, ink, True, "c")
    else:
        put(x - 5, (y + v) / 2, label, 8, ink, True, "r")


def group(x, y, h, rows):
    put(x, y, h, 11, green, True)
    for i, t in enumerate(rows):
        put(x, y + 17 + 13 * i, t, 9, ink)


begin(
    1,
    "Mount pattern & controls",
    "3:1 front projection. The display and key guides are removable overlays. Fit the screws first.",
)
datum(63, 155, 3)
bx(1.49, 1.93, 33.01, 35.65, white, grey)
bx(3.38, 3.38, 31.12, 31.12, mint, green)
for l, k, a, b in N["guides"]:
    if l == "Face-study" and k == "Line" and a[1] > 39:
        line(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), green, 1.1)
for key in ("SW2", "SW3", "SW4", "SW5"):
    circ(*pt(key), 0.55, mint)
for k in ("SW6", "SW7"):
    x, y = pt(k)
    circ(x, y, 3.3, mint)
    put(X(x), Y(y) + 3, I[k]["datum"], 10, green, True, "c")
for k in ("SW8", "SW9"):
    x, y = pt(k)
    bx(-0.3, y - 2, 1.18, y + 2, peach, copper)
bx(33.5, 33.0, 35.18, 40.70, peach, copper)
circ(*pt("D101"), 0.70, peach, copper)
line(X(17.25), Y(0), X(17.25), Y(H), green, 0.55, "[3 3]")
circ(17.25, 53.4, 1.8, white, copper)
marks()
put(X(17.25), Y(16), "320 x 320", 15, green, True, "c")
put(X(17.25), Y(18.6), "Active field 27.74 x 27.74", 9, green, False, "c")
put(X(17.25), Y(34.4), "Panel body 31.52 x 33.72", 8, grey, align="c")
put(X(17.25), Y(38.05), "22.60 x 1.80", 8, green, True, "c")
dim(X(2.75), 140, X(31.75), 140, "29.00")
dim(52, Y(2.75), 52, Y(53.75), "51.00")
dim(X(0), 653, X(W), 653, "34.50")
put(63, 676, "Height 56.733   /   R1.20 corners   /   1.60 nominal PCB", 9, grey)
x = 384
group(
    x,
    147,
    "Four M3 clearances",
    [
        "Ø3.40 unplated, no countersink.",
        "Left x 2.75   /   right x 31.75",
        "Top y 2.75   /   bottom y 53.75",
        "Minimum board web: 1.05.",
    ],
)
group(
    x,
    243,
    "Screen & light",
    [
        "Pixel center 17.25, 17.25",
        "Panel top left 1.49, 1.93",
        "D101 center 7.80, 1.64",
        "Slot center 17.25, 37.75   /   R0.90",
        "Clear the full flex shoulder before tooling.",
    ],
)
group(
    x,
    353,
    "Key centers",
    [
        "D-pad pivot 8.70, 47.45",
        "Four axes at ±4.65 from pivot.",
        "14.40 span. Vertical bar 4.50 wide;",
        "horizontal bar 5.20 high. Allow 0.49",
        "per side for the trial rocking motion.",
        "A   29.45, 45.40     B   21.65, 49.65",
        "Ø6.60 caps; Ø7.00 swept.",
    ],
)
group(
    x,
    490,
    "U104 pressure port",
    [
        "Ø0.50 bore 17.25, 53.40",
        "Separate vent and sensing cavities.",
        "Reserve Ø3.60. Keep a small seal",
        "inside Ø2.20 to miss the nearby via.",
        "Do not use the via as a vent.",
    ],
)
group(
    x,
    603,
    "Assumptions to check",
    [
        "H3 head to moving cross: 0.26 after",
        "0.20 radial offset. No shank reserve",
        "at that offset. Check actual printed",
        "registration with the PCB unpowered.",
    ],
)
put(
    36,
    723,
    "The switch locations did not move. The narrower D-pad stem is an enclosure guide, not a change to the keys.",
    9,
    grey,
)
begin(
    2,
    "Rear stack & wire clearance",
    "Front coordinates through the board. Mirror x for a rear view. Rear depth z starts at the rear PCB face.",
)
datum(54, 156, 2.70)
bx(0.6, 1.2, 26.6, 34.2, mint, green)
bx(22.50, 38, 33.5, 53, peach, copper)
bx(9.5, 44.4, 21.5, 52.4, white, grey)
bx(10.25, 0, 20.75, 44.40, None, grey)
for r in ("SW10", "SW11"):
    circ(*pt(r), 0.60, white, ink)
for k in sorted(d["mounts"]):
    circ(*pt(k), 3.70, None, copper)
marks(False)
bx(15.84, 50.9, 18.66, 58.266667, mint, green)
circ(*pt("U104 cap"), 0.25, green)
circ(*pt("U104 PCB"), 0.25, copper, copper)
for k, color in [("P101", ink), ("P102", blue)]:
    pts = d["wire"][k]
    p.draw_polyline([(X(a), Y(b)) for a, b, z in pts], color=color, width=1.85)
    circ(*pts[0][:2], 0.65, color, color)
put(X(15.5), Y(19), "Pack", 11, green, True, "c")
put(X(15.5), Y(21), "26 x 33", 8, green, align="c")
put(X(15.5), Y(46.5), "Socket", 8, ink, True, "c")
put(X(28), Y(45), "Speaker", 9, copper, True, "c")
put(X(28), Y(47), "11 x 15", 8, copper, align="c")
put(X(15.5), Y(-2), "Cart axis 15.50", 9, grey, True, "c")
put(45, 627, "P101", 9, ink, True)
put(89, 627, "P102", 9, blue, True)
put(132, 627, "Sensor reserve", 9, green, True)
put(222, 627, "Ø7.40 bosses", 9, copper, True)
group(
    354,
    143,
    "Screw stack   /   section, not to scale",
    ["Drive from front before installing display."],
)


# Section from front to back; lengths along the screen-normal axis.
def sect(z0, z1, r, fill, cut=0):
    u = 410 + z0 * 18
    v = 410 + z1 * 18
    for side in (-1, 1):
        rect(
            u,
            min(253 + side * cut * 14, 253 + side * r * 14),
            v,
            max(253 + side * cut * 14, 253 + side * r * 14),
            fill,
            ink,
        )


sect(-1.6, 0, 4.5, mint, 1.70)
sect(0, 1.8, 2.65, white, 1.70)
sect(1.8, 6.85, 3.7, peach, 2.0)
sect(6.05, 6.85, 2.0, peach)
sect(1.8, 4.8, 2.0, (0.86, 0.64, 0.35), 1.5)
sect(-3.6, -1.6, 2.75, grid)
sect(-1.6, 4.4, 1.5, grid)
put(344, 333, "Front", 9, ink, True)
put(397, 333, "PCB", 9, green, True)
put(461, 333, "Heat-set post", 9, copper, True)
group(
    344,
    362,
    "M3 x 6   /   DIN 7984",
    [
        "Head Ø5.50 x 2.00, 2 mm hex. No washer.",
        "Insulator Ø5.30, 1.80 long, Ø3.40 through.",
        "Boss Ø7.40 begins behind the spacer.",
        "Pilot Ø4.00 x 4.25 deep for TC-M3x3.0.",
        "Leave 0.80 floor. Check the insert drawing",
        "and print a coupon. No clamp on glass or cell.",
    ],
)
group(
    344,
    494,
    "Rear allowances",
    [
        "Boss ends z 6.85. Tray and speaker at 7.25.",
        "Pack to z 14.95; 10.50 cart axis z 21.95.",
        "Seat y 44.40 to 52.40. Rear reach z 27.95.",
        "No allowance for enclosure skin or cell growth.",
        "Keep the tool openings at x 30.95 free.",
    ],
)
group(
    344,
    607,
    "Two different openings",
    [
        "Rear lid y 52.22; board bore y 53.40.",
        "Both x 17.25. Side assignment unverified.",
        "Keep the speaker cavity separate. The two",
        "leads split before the air channel.",
    ],
)
put(
    36,
    714,
    "Nominal clearances only. Wire lines are 3D centerlines in projection, not cut lengths. The socket is a space claim,",
    9,
    grey,
)
put(
    36,
    727,
    "not a mounting cut. Check mating faces, seals, bends, strain relief, speaker leads and pack removal on a sample.",
    9,
    grey,
)
begin(
    3,
    "Fit gauge & edge references",
    "Print at 100% on US Letter. Check both scales. Do not use this sheet as a cutting or drilling template.",
)
datum(72, 165, 1)
marks(False, False)
circ(*pt("D101"), 0.6, peach, copper)
circ(8.7, 47.45, 0.7, None)
circ(*pt("SW6"), 3.3, None)
circ(*pt("SW7"), 3.3, None)
dim(72, 144, 72 + 50 * mm, 144, "50.00")
dim(54, 165, 54, 165 + 50 * mm, "50")
put(72, 346, "1:1   /   FRONT", 9, green, True)
group(
    245,
    151,
    "Check before committing a shell",
    [
        "Use a removable front cover. Seat all four screws in the open",
        "midframe before fitting the loose ribbon and display. Leave J2",
        "and its latch accessible from behind until the flex is seated.",
        "Fit the lead guides, speaker and tray last. Reverse for service.",
        "Trial connector heights exclude the mating harness and plug.",
    ],
)
group(
    245,
    273,
    "Coordinates",
    [
        "x = 0 at PCB left. y = 0 at top. Rear x = 34.50 minus x.",
        "For the STEP overlay, import at the origin without recentering.",
        "CAD Y is negative down the board. The native laminate core",
        "is 1.51; use the 1.60 nominal stack for mechanical calculations.",
    ],
)
rows = [
    ("Left", "Select / Start", "9.25 / 17.50", "Tip x -0.30; 4.00 per key"),
    ("Left", "USB-C   J4", "31.45", "Body y 26.98 to 35.92"),
    ("Right", "microSD   J5", "24.70", "Body y 18.725 to 30.675"),
    ("Right", "Game slide   SW1", "36.85", "Sweep guide y 32.35 to 41.35"),
    ("Top", "RGB light pipe", "1.64", "Center x 7.80, keep clear of H1"),
    ("Rear", "Boot / reset", "11.05 / 18.15", "x 30.95, Ø1.20 tool guides"),
    ("Rear", "Speaker", "45.50", "Center x 28.00; grill not specified"),
    ("Rear", "Pack plug   J102", "22.08", "x 3.31; leave mating access"),
    ("Bottom", "Inlet allowance", "58.267", "Trial x 17.25 at rear z 12; size open"),
]
for i, row in enumerate(
    [("Face", "Interface", "Y datum", "Check against actual hardware")] + rows
):
    y = 390 + i * 28
    line(37, y - 17, 575, y - 17)
    for xx, t in zip([38, 109, 253, 361], row):
        put(xx, y, t, 9, ink if i else green, i == 0)
line(37, 655, 575, 655)
put(
    37,
    680,
    "See interfaces.csv for both view coordinates. Body and movement spans are not finished opening sizes.",
    9,
    grey,
)
put(
    37,
    700,
    "The panel shoulder, sensor response, insert alignment and case fit still require physical samples.",
    9,
    copper,
    True,
)
for page in doc:
    for w in page.get_text("words"):
        assert w[0] > 10 and w[2] < 602 and w[1] > 12 and w[3] < 781, w
assert len(doc) == 3
doc.save("enclosure.pdf", deflate=True, no_new_id=True)
doc.close()
doc = f.open("enclosure.pdf")
assert len(doc) == 3
for i, page in enumerate(doc):
    page.get_pixmap(matrix=f.Matrix(1.3, 1.3)).save(f"proof-{i}.png")
ls = [g for v in doc[2].get_drawings() for g in v["items"] if g[0] == "l"]
assert len([g for g in ls if abs(abs(g[1] - g[2]) - 50 * mm) < 0.002]) == 2
