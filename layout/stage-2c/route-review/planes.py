import json
import sys
from pathlib import Path

import pcbnew as k


def points(l):
    return [
        [round(p.x / 1e6 - 100, 6), round(p.y / 1e6 - 35, 6)]
        for p in (l.CPoint(i) for i in range(l.PointCount()))
    ]


def read(b):
    layers = [k.F_Cu, k.B_Cu, k.In2_Cu, k.In1_Cu]
    for z in b.Zones():
        y = z.GetLayer()
        p = z.GetFilledPolysList(y)
        for j in range(p.OutlineCount()):
            yield (
                z.GetNetname(),
                layers.index(y),
                points(p.COutline(j)),
                [points(p.CHole(j, h)) for h in range(p.HoleCount(j))],
            )


if __name__ == "__main__":
    for directory in sys.argv[1:]:
        d = Path(directory)
        b = k.LoadBoard(str((d / "Pocket.kicad_pcb").resolve()))
        with (d / "planes.json").open("w") as stream:
            json.dump(list(read(b)), stream)
