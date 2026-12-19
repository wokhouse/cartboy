"""Negative controls on geometry and checks of the existing host-only controller."""

import sys
from pathlib import Path

from shapely import box

import check_films as cf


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

    def terminals(net):
        return {k for k, v in pins.items() if v[1] == "/" + net}

    assert terminals("en") == {"U1.1", "U3.17", "RN1.1", "RN1.2"}
    assert terminals("usb") == {"J1.2", "J1.11", "U5.10", "C10.1", "R7.1"}
    assert terminals("usb_s") == {"R7.2", "R8.1", "U3.13"}
    assert terminals("cc1") == {"J1.4", "U3.10", "R9.1"}
    assert terminals("cc2") == {"J1.10", "U3.11", "R10.1"}
    assert terminals("chg") == {"U3.21", "Q1.1", "RN4.2"}
    assert terminals("ce_n") == {"U5.4", "Q1.3", "RN4.1"}
    assert {"R8.2", "R9.2", "R10.2", "Q1.2", "RN4.5"} <= terminals("0")
    for key in ("U3.4", "U3.23", "RN4.4"):
        assert pins[key][1].startswith("unconnected-(")
    assert terminals("ts") == {"J2.NTC", "U5.6"}
    assert terminals("gate") == {"U4.2", "U3.20", "RN2.4"}
    assert terminals("out") == {"C2.1", "C3.1", "C4.1", "R1.1", "L1.2", "P1.1"}
    v = c.adc(4.1 / 2)

    def history(**sense):
        m = c.Controller()
        baseline = [m.step(v, gate=g) for g in (False, True, True)]
        return [*baseline, m.step(v, gate=True, **sense)]

    hit = history(vbus=c.adc(2.5))
    assert [x.mode for x in hit] == ["idle", "select", "draw", "usb-stop"]
    assert not hit[-1].en and not hit[-1].charge
    for k in ("cc1", "cc2"):
        assert not history(**{k: c.adc(0.40)})[-1].en
    # A loose passive cable has no source. The sample also describes an empty port.
    assert history(cc1=0, cc2=0, vbus=0)[-1].en
    print(
        "indicated VBUS or either CC alone stops a draw; a floating plug may be invisible"
    )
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
    on = m.step(v, vbus=c.adc(2.5), cc1=c.adc(1.0))
    off = m.step(v, vbus=c.adc(2.5))
    assert on.charge and not off.charge and not on.en and not off.en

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
