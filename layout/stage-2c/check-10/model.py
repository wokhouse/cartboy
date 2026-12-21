"""Illustrative envelope only. HC drawing Rev A, not vendor STEP or fit evidence."""

from pathlib import Path

import cadquery as cq

if Path("HC30_envelope.step").exists():
    raise FileExistsError()
a = cq.Assembly(name="HC30_envelope")


def block(name, x, y, z, w, d, h, rgb):
    a.add(
        cq.Workplane("XY").box(w, d, h).translate((x, -y, z)),
        name=name,
        color=cq.Color(*rgb),
    )


plastic = (0.15, 0.155, 0.16)
lock = (0.27, 0.265, 0.25)
tin = (0.73, 0.73, 0.72)
block("roof", 0, 0.325, 1.52, 19.4, 4.75, 0.96, plastic)
block("heel", 0, -0.825, 0.55, 19.4, 1.65, 0.94, plastic)
block("floor", 0, 1.35, 0.33, 19.4, 2.7, 0.44, plastic)
block("latch", 0, 3.10, 1.47, 18.6, 0.80, 0.91, lock)
for i in range(30):
    block("contact" + str(i + 1), -7.25 + 0.5 * i, -2.075, 0.10, 0.20, 0.85, 0.20, tin)
for i, s in enumerate((-1, 1)):
    block("guide" + str(i), s * 8.83, 1.35, 0.80, 1.74, 2.7, 0.47, plastic)
    block("anchor" + str(i), s * 8.95, 0.50, 0.055, 1.4, 1, 0.11, tin)
a.export("HC30_envelope.step")
