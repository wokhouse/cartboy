"""Read-only phase 8 dimensional screens. All lengths in mm unless noted."""

import argparse
import csv
import hashlib
import io
import itertools
import json
import math
import re
from pathlib import Path


def require(ok, label):
    if not ok:
        raise ValueError(label)


def result(name, values, expected):
    require(
        len(values) == len(expected)
        and all(
            math.isclose(a, b, rel_tol=0, abs_tol=0.0005)
            for a, b in zip(values, expected)
        ),
        name,
    )
    print(name + ":", " ".join(f"{x:.3f}" for x in values))


def verified(path, sha):
    require(path.is_file(), f"missing {path.name}")
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == sha, f"changed {path.name}")
    return data


def supplied(folder):
    index = Path(__file__).with_name("captures.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| `([^`]+)` \| `([a-f0-9]{64})` \|$", index, re.MULTILINE)
    names = {"audit/parts.csv", "audit/harness.csv", "audit/external.csv", "us-auh.pdf"}
    require(len(rows) == 4 and set(dict(rows)) == names, "capture index")
    data = {k: verified(folder / k, v) for k, v in rows}
    harness = csv.DictReader(io.StringIO(data["audit/harness.csv"].decode()))
    pins = [
        (r["pin"], r["net"], r["mate"], r["contact"], r["AWG"], r["insulation_OD_mm"])
        for r in harness
    ]
    power = ("AUHR-03V-H", "SAUH-001G-M0.2", "22", "0.98–1.16")
    signal = ("AUHR-03V-H", "SACH-003G-P0.2", "28", "0.50–0.63")
    require(
        pins == [("1", "pack", *power), ("2", "ts", *signal), ("3", "0", *power)],
        "pin map",
    )
    parts = list(csv.DictReader(io.StringIO(data["audit/parts.csv"].decode())))
    require(
        [r["pins_by_number"] for r in parts if r["ref"] == "J2"] == ["pack ts 0"],
        "J2 nets",
    )
    print("4 supplied digests + harness map match; no pack or crimp qualification")


def prior(root):
    base = root / "bom/stage-2a"
    verified(
        base / "interfaces-01/evidence/pack.pdf",
        "b10f912efec77ec6cea2d5266880173206173edbcc7ee3fe02552ec801563a30",
    )
    ref = json.loads(
        verified(
            root / "references/cartridge/reference.json",
            "72fe594c3893c2485529035135f10d6f37a28c939847dc982b62ce1e39aaf72f",
        )
    )
    require(
        "1.0ml: Φ10.5 × 61.9mm" in ref["rows"]["0.5ml / 1ml cartridge dimensions"],
        "cart",
    )
    verified(
        base / "minimum-03/control.py",
        "a5a37de1388eb3e9991ca9581b14fe236c224af65813400b9981fbe25bfecef5",
    )
    data = verified(
        base / "minimum-03/pressure.csv",
        "bced2306bd93863c444058e72136d72e4d5c2015e4caefb9cd70fe5b6ed75268",
    )
    expected = set(itertools.product((-80, -110, -130, -170, -220), (4, 6, 8, 10)))
    hits = 0
    for row in csv.DictReader(io.StringIO(data.decode())):
        p, k = int(row["pressure_Pa"]), 10 * float(row["transfer"])
        require((p, k) in expected, "duplicate or unknown pressure case")
        expected.remove((p, k))
        hit = p * k <= -1000  # tenths of a pascal; a steady input for six ticks
        hits += hit
        require(
            float(row["sensor_Pa"]) == p * k / 10
            and row["detected"] == str(int(hit))
            and row["onset_ms"] == ("30" if hit else "")
            and row["released"] == "1",
            "prior model",
        )
    require(not expected and hits == 9, "incomplete grid")
    print(f"4 repository digests + earlier model agree; {hits}/20 simulated onsets")


def arch(span, length):
    # Two 10 mm tangents and four equally long arcs. Angle is per arc, radians.
    chord, run = span - 20, length - 20
    require(0 < chord < run < chord * math.pi / 2, "taut or overfull service bow")
    lo, hi = 0.0, math.pi / 2
    for _ in range(60):
        a = (lo + hi) / 2
        if math.sin(a) / a > chord / run:
            lo = a
        else:
            hi = a
    r = run / (4 * a)
    height = 2 * r * (1 - math.cos(a))
    require(abs(4 * r * math.sin(a) - chord) < 1e-9, "arch chord")
    require(abs(height - chord / 2 * math.tan(a / 2)) < 1e-9, "arch height")
    return r, height


def pouch():
    size = (30 + 0.5, 86 + 1, 7.4 + 0.3)
    gaps = [
        (bay - 0.25 - part - extra) / 2 - 0.25
        for bay, part, extra in zip((33, 90, 12), size, (0, 0, 2))
    ]
    result("pouch side gaps W L T", gaps, (0.875, 1.125, 0.775))
    result(
        "extra thickness limit at 0.5 residual",
        [12 - 0.25 - size[2] - 2 * (0.5 + 0.25)],
        [2.55],
    )
    result(
        "wire width / nominal centred J2 width depth height spare per side or above",
        [3 + 1.16, (9 - 6.55) / 2, (8 - 5.2) / 2, 3.5 - 1.85],
        (4.16, 1.225, 1.4, 1.65),
    )
    # sin(a)/a decreases on (0, pi/2). These bounds cover even off-grid spans.
    a = 0.97
    require(math.sin(a) / a < 43.5 / 51, "angle bound")
    r_bound = 49 / (4 * a)
    h_bound = 51 * (1 - math.cos(a)) / (2 * a)
    result(
        "radius floor / rise ceiling / overhead spare",
        (r_bound, h_bound, 13 - h_bound - 0.58 - 0.25),
        (12.629, 11.428, 0.742),
    )
    points = [arch(d / 10, l / 10) for d in range(635, 646) for l in range(690, 711)]
    require(all(r >= r_bound and h <= h_bound for r, h in points), "bow containment")
    result(
        f"{len(points)} arch cases: min radius / max rise",
        [min(r for r, h in points), max(h for r, h in points)],
        [13.263, 11.341],
    )
    result("nominal radius / rise", arch(64, 70), (14.458, 10.150))
    for length in (63, 95):
        try:
            arch(64, length)
        except ValueError:
            continue
        raise ValueError("unroutable bow accepted")


def fit():
    tilt = math.sin(math.radians(1))
    result(
        "cartridge radial / axial spare",
        (8 - 0.25 - 5.5 - 63 * tilt, 65 - 0.6 - 63 - 5.5 * tilt),
        (1.150, 1.304),
    )
    radius = (10.4 - 10.1) / 2
    result(
        "panel gap / overlap / gap with 0.20 offset / required thread reach",
        (radius - 0.10, (15.9 - 10.6) / 2 - 0.10, radius - 0.20, 2.1 + 1.2 + 3 + 0.5),
        (0.050, 2.550, -0.050, 6.8),
    )
    result(
        "bore-ring nominal / trial / conditional bottom feature margin",
        ((0.95 - 0.5) / 2, (0.90 - 0.55) / 2 - 0.075, (0.45 - 0.25) / 2 - 0.075 - 0.05),
        (0.225, 0.1, -0.025),
    )
    for name, inner, outer, e, target in [
        ("lid", 0.9, 1.4, 0.075, (0.075, 0.2, 0.8)),
        ("rear", 1.5, 3.5, 0.1, (0.35, 0.95, 1.875)),
    ]:
        result(
            name + " port gap / web / land radius",
            (
                (inner - 0.05 - 0.55) / 2 - e,
                (outer - inner - 0.1) / 2,
                (outer + 0.05) / 2 + e,
            ),
            target,
        )
    squeeze = [
        100 * (1 - gap / free)
        for gap, free in itertools.product((0.62, 0.66), (0.78, 0.82))
    ]
    result("gasket squeeze %", (min(squeeze), max(squeeze)), (15.385, 24.390))
    clear = [(a - 0.2 - b) / 2 - 0.5 for a, b in [(17, 14), (11, 8)]]
    result(
        "USB side / vertical / extra 2 degree drift over 30",
        (*clear, clear[0] - 30 * math.tan(math.radians(2))),
        (0.9, 0.9, -0.148),
    )


def air():
    def resistance(d, length):  # straight round bore, Pa s / m^3
        return 128 * 1.8e-5 * (length * 1e-3) / (math.pi * (d * 1e-3) ** 4)

    result(
        "tube max volume / gross nominal catch volume, mm^3",
        (math.pi * 0.55**2 * 40, math.pi * 2**2 * 4),
        (38.013, 50.265),
    )
    r = resistance(0.27, 4.2) + resistance(0.9, 40)
    c = 100e-9 / 100000
    require(math.isclose(r, 6.243097848e8, rel_tol=1e-8), "line resistance")
    print(
        f"line + restrictor {r:.4g} Pa s/m^3; excluded elements budget {1e10 - r:.4g} Pa s/m^3"
    )
    # The upper tau and lower gain need not occur at the same leak resistance.
    tau_ms, k, error = 1000 * c * 1e10, 4 / (4 + 1), 5
    rise = 170 * k * (1 - math.exp(-20 / tau_ms))
    tail = 220 * math.exp(-40 / tau_ms) + error
    result(
        "tau ms / signal at 20 ms / margin / residual at 40 ms, Pa",
        (tau_ms, rise, rise - error - 100, tail),
        (10, 117.594, 12.594, 9.029),
    )
    result(
        "steady margin with error: 130 at 0.8 / 170 at 0.6 / 80 at unity best sign",
        (130 * k - error - 100, 170 * 0.6 - error - 100, 80 + error - 100),
        (-1, -3, -15),
    )
    require(
        170 * k * (1 - math.exp(-20 / 20)) - error < 100,
        "slow branch not discriminated",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        type=Path,
        help="check four archived inputs under this repository root",
    )
    parser.add_argument(
        "--supplied",
        type=Path,
        help="check original supplied inputs under this directory",
    )
    parser.add_argument(
        "--board",
        nargs=5,
        type=float,
        metavar=("W", "L", "T", "F", "B"),
        help="max outline spans, thickness, front and back projections in mm",
    )
    args = parser.parse_args()
    if args.repo:
        prior(args.repo)
    if args.supplied:
        supplied(args.supplied)
    if args.board:
        w, l, t, f, b = args.board
        require(
            all(map(math.isfinite, args.board)) and min(w, l, t) > 0 and min(f, b) >= 0,
            "invalid board envelope",
        )
        z = t + f + 4 + max(4, b) + 2
        require(math.isfinite(z), "stack overflow")
        print(
            f"board core only, mm: {w + 2:.3f} x {l + 2:.3f} x {z:.3f}; add all projecting zones"
        )
    else:
        print("board dimensions not supplied; no board fit inferred")
    pouch()
    fit()
    air()
    print("calculation checks passed; physical fit, transfer and release: HOLD")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
