"""Trial service envelopes on the actual board, not mechanical permission."""

import math
import sys
from pathlib import Path

import pcbnew as p


def xy(pt):
    return round(pt.x / 1e6 - 130, 6), round(pt.y / 1e6 - 85, 6)


def rect(bb):
    return (*xy(bb.GetOrigin()), *xy(bb.GetEnd()))


def window(x, y, a, b):
    return (x - a, y - b, x + a, y + b)


def margin(a, b):
    # Positive on a separating axis, negative if both projections intersect.
    return round(max(a[0] - b[2], b[0] - a[2], a[1] - b[3], b[1] - a[3]), 5)


def measure(board):
    parts = {f.GetReference(): f for f in board.GetFootprints()}
    pos = {r: xy(f.GetPosition()) for r, f in parts.items()}
    occupied = {r: rect(f.GetBoundingBox(False, False)) for r, f in parts.items()}
    tracks = board.Tracks()
    drawings = board.Drawings()
    via = {}
    legend = {}
    back = {}
    for i in range(tracks.size()):
        t = tracks[i]
        if t.GetClass() == "PCB_VIA":
            pt = xy(t.GetPosition())
            via[str(pt)] = window(*pt, 0.3, 0.3)
        elif t.GetLayer() == p.B_Cu:
            back[str(xy(t.GetStart())) + str(i)] = rect(t.GetBoundingBox())
    for i in range(drawings.size()):
        t = drawings[i]
        if t.GetClass() == "PCB_TEXT" and t.GetLayer() == p.F_SilkS:
            label = p.Cast_to_PCB_TEXT(t)
            legend[label.GetText()] = rect(label.GetBoundingBox())

    def clearance(name, a, items):
        gap, other = min((margin(a, r), k) for k, r in items.items())
        print(f"{name}: {gap:+.3f} mm to {other}")
        return gap

    def neighbours(omit):
        return {k: r for k, r in occupied.items() if k != omit}

    x, y = pos["U4"]
    lid = (x, y + 0.59)  # trial STEP lid, not evidence of a shipped opening
    (bore,) = [xy(a.GetPosition()) for a in parts["U4"].Pads() if not a.GetNumber()]
    assert bore == (33.2, 11.26)
    face = window(*lid, 2.5, 2.5)
    rear = window(*bore, 2.5, 2.5)
    print(
        "top-left datum, x right / y down; board height setting",
        board.GetDesignSettings().GetBoardThickness() / 1e6,
    )
    print(
        "J2",
        pos["J2"],
        "J1",
        pos["J1"],
        "U4 assumed lid",
        lid,
        "bore",
        bore,
        "P1/P2",
        pos["P1"],
        pos["P2"],
    )
    tests = [
        clearance("JST tool vs courtyard", window(*pos["J2"], 6, 6), neighbours("J2")),
        clearance(
            "JST installed vs courtyard", window(*pos["J2"], 4, 4.5), neighbours("J2")
        ),
        clearance("sensor lid tool vs courtyard", face, neighbours("U4")),
        clearance("lid tool vs front legends", face, legend),
        clearance("lid tool vs via lands", face, via),
        clearance("rear tool vs via lands", rear, via),
        clearance("rear tool vs back traces", rear, back),
    ]
    # Inlet approach is outside the straight board edge; outlet plane and
    # the connector's own courtyard are not obstacles to its own plug.
    tests.append(
        clearance(
            "plug approach",
            (pos["J1"][0] - 8.5, 40, pos["J1"][0] + 8.5, 70),
            neighbours("J1"),
        )
    )
    probes = [v for k, v in pos.items() if k.startswith("TP")]
    pitch = min(math.dist(a, b) for a in probes for b in probes if a != b)
    assert len(probes) == 7
    nonprobes = {k: v for k, v in occupied.items() if not k.startswith("TP")}
    gap = min(
        margin(window(*pt, 0.80, 0.80), bb)
        for pt in probes
        for bb in nonprobes.values()
    )
    print(
        f"probe row: {pitch:.3f} pitch; 2.0 barrels {pitch - 2:.3f} apart; 1.6 barrels {pitch - 1.6:.3f} apart, {gap:.3f} from non-probe courtyard"
    )
    assert pitch >= 1.999 and gap > 0
    assert min(tests) > 0, "interfering trial keepouts"
    assert len(via) == 166 and pos["J2"] == (5.25, 4.15) and pos["J1"] == (13, 36.85)
    print("nominal projected screen only; dimensions, fixtures and live work on HOLD")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[3]
        / "layout/stage-2a/route-03/Minimum.kicad_pcb"
    )
    if not path.is_file():
        raise FileNotFoundError(path)
    measure(p.LoadBoard(str(path)))
