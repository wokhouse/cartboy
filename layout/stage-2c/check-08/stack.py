"""Odd-mode electrostatic cross section. No PCB solver or vendor test implied.

All coordinates in micrometres. Mirror at the gap midpoint, buried plane at y=0.
The finite box is grounded. Integrate energy with edge conductances of the two
adjacent half cells. Solve the block tridiagonal system by row elimination.
"""

import json
from itertools import pairwise
from pathlib import Path

import numpy as np


def mesh(stops, step, limit):
    inside = np.concatenate(
        [
            np.linspace(a, b, int(np.ceil((b - a) / step)), endpoint=False)
            for a, b in pairwise(stops)
        ]
    )
    return np.r_[
        inside, stops[-1] + np.r_[0, np.geomspace(step, limit - stops[-1], 26)]
    ]


def field(h, er, gap, dx=6, w=180, t=35, limit=2400):
    a, b = gap / 2, gap / 2 + w
    x = mesh([0, a, b, b + 70], dx, limit)
    y = mesh([0, h, h + 30.48, h + t, h + t + 15.24, h + t + 80], dx, limit)
    u, v = (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1])[:, None] / 2
    strip = (x >= a) & (x <= b)
    copper = strip[None, :] & ((y >= h) & (y <= h + t))[:, None]
    mask = (v < h + 30.48) | (((u > a) & (u < b)) & (v < h + t + 15.24))
    de = np.where(v < h, er, np.where(mask, 3.8, 1.0))

    def energy(eps):
        # Variational minimization: free nodes enclose the 1 V metal; outer edges at 0.
        hx = eps * np.diff(y)[:, None] / (2 * np.diff(x)[None, :])
        hy = eps * np.diff(x)[None, :] / (2 * np.diff(y)[:, None])
        gx = hx[:-1] + hx[1:]
        gy = hy[:, :-1] + hy[:, 1:]
        metal = copper[1:-1, 1:-1]
        free = ~metal
        diag = gx[:, :-1] + gx[:, 1:] + gy[:-1] + gy[1:]
        lo = -gy[1:-1] * free[:-1] * free[1:]
        m = metal.astype(float)
        rhs = m.copy()
        rhs[1:] += gy[1:-1] * m[:-1]
        rhs[:-1] += gy[1:-1] * m[1:]
        rhs[:, 1:] += gx[:, 1:-1] * m[:, :-1]
        rhs[:, :-1] += gx[:, 1:-1] * m[:, 1:]
        rhs[metal] = 1
        result = []
        for i, row in enumerate(free):
            c = -gx[i, 1:-1] * row[1:] * row[:-1]
            z = np.diag(np.where(row, diag[i], 1)) + np.diag(c, 1) + np.diag(c, -1)
            f = rhs[i].copy()
            if i:
                z -= lo[i - 1, :, None] * result[-1][:, :-1]
                f -= lo[i - 1] * result[-1][:, -1]
            upper = np.diag(lo[i]) if i < len(lo) else np.zeros_like(z)
            result.append(np.linalg.solve(z, np.column_stack([upper, f])))
        volts = np.zeros((len(y), len(x)))
        for i in reversed(range(len(result))):
            volts[i + 1, 1:-1] = (
                result[i][:, -1] - result[i][:, :-1] @ volts[i + 2, 1:-1]
            )
        assert (
            abs(volts[copper] - 1).max() < 1e-9
            and volts.min() > -1e-9
            and volts.max() <= 1.000000001
        )
        return (gx * np.diff(volts, axis=1)[1:-1] ** 2).sum() + (
            gy * np.diff(volts, axis=0)[:, 1:-1] ** 2
        ).sum()

    air = energy(np.ones_like(de))
    actual = energy(de)
    assert 1 < actual / air < max(er, 3.8)
    return 2 * 376.730313668 / (air * actual) ** 0.5


def screen():
    results = {}
    for name, h, er in [
        ("1080", 76.4, 3.91),
        ("3313", 99.4, 4.1),
        ("2116", 116.4, 4.16),
        ("7628", 210.4, 4.4),
    ]:
        # 170 um edge gap on the 0.35 pitch run; 220 on the 0.40 pitch run.
        results[name] = {
            str(g): round(field(h, er, g), 2) for g in [160, 170, 220, 320]
        }
    nominal = results["2116"]["170"]
    fine = field(116.4, 4.16, 170, 3)
    far = field(116.4, 4.16, 170, 6, limit=4800)
    assert abs(fine - nominal) < 1.2 and abs(far - nominal) < 0.5
    results["2116_sensitivity"] = {
        "fine_grid": round(fine, 2),
        "double_box": round(far, 2),
        "40.64_um": round(field(116.4, 4.16, 170, t=40.64), 2),
        "fixed_pitch_width_sweep": {
            str(w): round(field(116.4, 4.16, 350 - w, w=w), 2) for w in [144, 180, 216]
        },
    }
    return results


if __name__ == "__main__":
    results = screen()
    print(results)
    Path("stack.json").write_text(json.dumps(results, indent=2) + "\n")
