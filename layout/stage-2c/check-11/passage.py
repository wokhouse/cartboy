"""Unpowered fit *screen* for a flat strip. Not a flex specification or machining template."""

import argparse
import math


def chord(y):
    d = abs(y - 37.75)
    if d > 0.9 + 1e-10:
        return None
    extra = math.sqrt(max(0, 0.9**2 - d**2)) if d < 0.9 - 1e-10 else 0.0
    return (6.85 - extra, 27.65 + extra)


def clearance(left, right, y, gauge, allowance=0):
    """Inputs in mm; gauge is the y half-envelope. Left/right are positive extents."""
    if (
        not all(math.isfinite(v) for v in (left, right, y, gauge, allowance))
        or min(left, right, gauge) <= 0
        or allowance < 0
    ):
        raise ValueError(
            "expected two positive extents, positive half-envelope and nonnegative side allowance"
        )
    a = chord(y - gauge)
    b = chord(y + gauge)
    if not a or not b:
        return -math.inf
    return min(
        17.25 - left - max(a[0], b[0]) - allowance,
        min(a[1], b[1]) - 17.25 - right - allowance,
        0.9 - abs(y - 37.75) - gauge,
    )


def check_strip(left, right, y, gauge, allowance=0):
    return clearance(left, right, y, gauge, allowance) > 1e-9


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "left",
        type=float,
        help="largest reach towards pin 30 from contact-row midpoint in mm",
    )
    p.add_argument("right", type=float, help="largest reach towards pin 1 in mm")
    p.add_argument(
        "gauge",
        type=float,
        help="maximum thickness incl. steps in mm (not half thickness)",
    )
    p.add_argument(
        "side_budget",
        type=float,
        help="registration, measurement and edge tolerance per side in mm",
    )
    p.add_argument(
        "--y-budget",
        type=float,
        default=0.0,
        help="additional longitudinal error per side, mm",
    )
    args = p.parse_args()
    if not math.isfinite(args.y_budget) or args.y_budget < 0 or args.gauge <= 0:
        p.error("invalid thickness or error")
    d = min(
        clearance(
            args.left, args.right, y, args.gauge / 2 + args.y_budget, args.side_budget
        )
        for y in (37.526, 38.235)
    )
    if d <= 1e-9:
        raise SystemExit(
            f"outside sampled opening or touching: margin {d:.4f} mm. HOLD. Do not force or trim."
        )
    print(
        f"{d:.4f} mm minimum in sampled straight-through screen ONLY. Check actual stroke, allowable bends, pad stack and edge clearance before use."
    )
