"""Optional: recover nominal body boxes from the included illustration models."""

import csv
from pathlib import Path

import cadquery as cq

with open("models.csv", "w") as out:
    table = csv.writer(out, lineterminator="\n")
    table.writerow(["model", "xmin", "ymin", "xmax", "ymax", "bottom", "top"])
    for path in sorted(Path("Shapes").glob("*.step")):
        val = cq.importers.importStep(str(path))
        b = cq.Compound.makeCompound(val.vals()).BoundingBox()
        table.writerow(
            [
                path.name,
                *[
                    round(v, 5)
                    for v in (b.xmin, -b.ymax, b.xmax, -b.ymin, b.zmin, b.zmax)
                ],
            ]
        )
