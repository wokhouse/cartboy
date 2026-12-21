"""Optional photo registration sanity check. No scaling or geometry inputs from this file."""

import hashlib
import sys
from io import BytesIO
from pathlib import Path
from statistics import median

import pymupdf as pdf
from PIL import Image

if not __debug__:
    raise SystemExit("normal Python required")
path = Path(sys.argv[1])
assert (
    hashlib.sha256(path.read_bytes()).hexdigest()
    == "eadd8e012b1b193edccc25c79bf111ef9dcfaee5eb19731df2be8c236a8ed876"
)
with pdf.open(path) as d:
    image = Image.open(
        BytesIO(d.extract_image(d[3].get_images()[0][0])["image"])
    ).convert("RGB")
assert image.size == (365, 618)


def sample(level, a, b):
    runs = []
    for y in range(a, b + 1):
        xx = [x for x in range(image.width) if min(image.getpixel((x, y))) < level]
        if xx:
            runs.append([min(xx), max(xx), (min(xx) + max(xx)) / 2])
    return [median(c) for c in zip(*runs)]


print(
    "threshold, display, root outline, shoulder, tail, stiffener (median left / right / midpoint px)"
)
for level in (75, 100, 130, 160, 190, 220):
    values = [
        sample(level, a, b)
        for a, b in [(40, 304), (345, 356), (370, 419), (443, 540), (562, 598)]
    ]
    print(level, *values)
    assert abs(values[0][2] - values[-1][2]) <= 1 and values[1][2] > values[0][2] + 25
print(
    "Asymmetric root, apparently centered tip. Not dimensioned. Do not infer shoulder fit from this check."
)
