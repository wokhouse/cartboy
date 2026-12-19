"""Negative controls on geometry and checks of the existing host-only controller."""

import sys
from pathlib import Path

import check_films as cf
from shapely import box


def test_faults(folder, model):
    pins, holes, lines = cf.index(folder)
    cf.expected(folder, model, pins)
    cu, _raw, _inks, _dr = cf.drill_board(folder, holes, lines)
    assert cf.group(cu, holes, pins)[:2] == ([], [])
    # x across the long pack feed; a false bond between USB configuration pads
    cut = cu["F"].difference(box(13, 0, 13.12, 2.50))
    bridge = cu["F"].union(box(11.70, 32.60, 14.80, 32.73))
    short, op, _ = cf.group({**cu, "F": cut}, holes, pins)
    assert not short and op == ["/pack"], (short, op)
    short, op, _ = cf.group({**cu, "F": bridge}, holes, pins)
    assert not op and any("/cc1" in z and "/cc2" in z for z in short), (short, op)
    print("control: rejected an open pack feed and a short across both CC pins")
    sys.path.insert(0, str(model))
    import control as c

    assert Path(c.__file__).resolve().parent == model.resolve()
    terminals = lambda net: {k for k, v in pins.items() if v[1] == "/" + net}
    assert terminals("en") == {"U1.1", "U3.17", "RN1.1", "RN1.2"}
    assert terminals("free") == {"SW2.2", "RN4.4", "U3.4"} and terminals("scan") == {
        "SW2.1",
        "U3.23",
    }
    assert terminals("ce_n") == {"U5.4", "Q1.3", "RN4.1"} and {
        "U5.10",
        "J1.2",
        "J1.11",
    } <= terminals("usb")
    assert terminals("ts") == {"J2.NTC", "U5.6"}
    assert terminals("gate") == {"U4.2", "U3.20", "RN2.4"}
    assert terminals("out") == {"C2.1", "C3.1", "C4.1", "R1.1", "L1.2", "P1.1"}
    v = c.adc(4.1 / 2)

    def history(read_free):
        m = c.Controller()
        out = [
            m.step(v, gate=g, free=f)
            for g, f in ((False, True), (True, True), (True, True), (True, read_free))
        ]
        return out

    hit = history(False)
    blind = history(True)
    assert (
        [x.mode for x in hit] == ["idle", "select", "draw", "occupied"]
        and hit[-2].en
        and not hit[-1].en
    )
    assert blind[-1].en and blind[-1].bits == "11"
    print("dead plug: healthy EN = 0; vacancy contact stuck closed and no VBUS: EN = 1")
    # Held pins after a CPU stall vs. the next healthy tick. EN has no other active driver.
    assert terminals("pack") == {"J2.POS", "U1.6", "U5.2", "C1.1", "C12.1", "R5.1"}
    assert terminals("sw") == {"U1.5", "L1.1"}
    stalled = hit[-2]
    assert stalled.en and not hit[-1].en
    print(
        "stall after draw: last EN command is still high; no series load switch in the terminal graph"
    )
    assert c.TICK_MS == 10
    held = c.Controller()
    held.step(v)
    last = held.step(v, gate=True)
    for i in range(2000):
        last = held.step(v, gate=True)
    assert last.en and last.mode == "draw"
    print(
        "persistent high GATE: EN still 1 after 2000 additional 10 ms controller steps"
    )
    # Persistent gate = stuck input stimulus, not 20 s of simulated pressure or physical operation.
    m = c.Controller()
    on = m.step(v, free=False, vbus=c.adc(2.5), cc1=c.adc(1.0))
    off = m.step(v, free=False, vbus=c.adc(2.5))
    assert on.charge and not off.charge

    # Direct-feed case: an ideal short across the active-low input overwhelms the pullup.
    def ce_n(output, grounded):
        return int(not (grounded or output.charge))

    assert [ce_n(q, False) for q in (on, off)] == [0, 1]
    assert [ce_n(q, True) for q in (on, off)] == [0, 0]
    print(
        "source grant loss: controller requests off; shorted CE_N still low, input still wired"
    )
    # Physical button release here does not issue an explicit unlock.
    m = c.Controller()
    assert not m.step(v, gate=True).en
    assert [m.step(v, gate=g).mode for g in [False, True, True]] == [
        "idle",
        "select",
        "draw",
    ]
    print("boot held off; idle then a new draw was accepted without an explicit unlock")
    w = [
        c.stage.load(c.stage.bus(k), 1.40, 0.020).watts
        for k in ("low", "middle", "high")
    ]
    print(
        "nominal 1.40 ohm load + 20 mohm loop, commanded 11 / A lost 01 / both low 00:",
        *[round(x, 4) for x in w],
        "W",
    )
    assert w[0] < w[1] < w[2]


if __name__ == "__main__":
    test_faults(Path(sys.argv[1]), Path(sys.argv[2]))
