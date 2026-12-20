"""Inert node checks only. No device interface, charger macro-model or fault-current claim."""

import sys
from functools import cache
from pathlib import Path

import model

ENGINE = Path(__file__).resolve().parents[1] / "minimum-01"
sys.path.insert(0, str(ENGINE))
try:
    import simulate
finally:
    sys.path.pop(0)
assert Path(simulate.__file__).resolve().parent == ENGINE


@cache
def engine():
    return simulate.Spice()


def compute(n):
    model.check(n)

    def r(ref, ohms, j=None):
        a, b = n[ref] if j is None else (n[ref][j - 1], n[ref][-j])
        return f"{ref}_{j or 0} {a} {b} {ohms}"

    def op(lines, names):
        x = engine().run("core 12 settled test\n" + "\n".join(lines) + "\n.op\n.end")
        return [x.vector(key)[0] for key in names.split()]

    def drive(a, b):
        # This amplifier assumes a valid, already running regulator with enough input headroom.
        deck = [
            f"Va a 0 {3.3 * a}",
            f"Vb b 0 {3.3 * b}",
            "Vtarget ref 0 .6",
            "Ereg out 0 ref fb 1e6",
            r("R1", 10200),
            r("R4", 2670),
            r("RN9", 1e5, 1),
            r("RN9", 1e5, 2),
            r("R18", 1000),
            r("R22", 0.03),
            r("R32", 0.03),
            "Rwire lead tip 0.02",
            "Rinert tip rsock 1.3",
            r("RN10", 10000, 1),
            r("RN10", 10000, 2),
        ]
        out, tip, ret, fb = op(deck, "out tip rsock fb")
        assert (
            abs(fb - 0.6) < 1e-5
            and abs(out - (0.6 + 10200 * (0.6 / 2670 + (1.2 - 3.3 * (a + b)) / 100000)))
            < 1e-4
        )
        return {
            "code": f"{a}{b}",
            "out_V": round(out, 6),
            "load_V": round(tip - ret, 6),
            "shunt_V": round(ret, 6),
        }

    def charging(ntc, short=False):
        # Equivalent CE sink, 38 uA static bias. No current regulation or startup timing in this circuit.
        refs = [
            "Vrail v33 0 3.3",
            "Vsys sys 0 4.5",
            "Varm chg_arm 0 3.3",
            "Its 0 ts 38u",
            f"Rntc ts 0 {ntc}",
            *(r("RN6", 10000, j) for j in range(1, 5)),
            r("R15", 3320),
            r("R17", 2550),
        ]
        ts, h, c = op(refs, "ts hot cold")
        # Apply one fresh clock only after the analog window settles.
        command = h < ts < c
        load = [
            f"Vq ce_q 0 {3.3 if command else 0}",
            r("RN3", 1000, 4),
            r("RN4", 10000, 1),
            r("RN4", 10000, 2),
            "Sce ce_n 0 ce_gate 0 sink",
            ".model sink sw(ron=.1 roff=1e11 vt=1.4 vh=0)",
            f"Rshort ce_n 0 {0.1 if short else 1e12}",
        ]
        (ce,) = op(refs + load, "ce_n")
        return {
            "ohms": ntc,
            "ts_V": round(ts, 5),
            "hot_V": round(h, 5),
            "cold_V": round(c, 5),
            "command": command,
            "ce_n_V": round(ce, 6),
            "charge_possible": ce < 0.4 and 0.115 < ts < 1.0075,
        }

    def discharge(dt):
        # Both series resistors at -1%. Ideal short after R22. No input or converter contribution.
        v = model.screen()["drive_V"][-1][1]
        deck = [
            "isolated bank only",
            f"Cbank out 0 26.4u ic={v}",
            r("R22", 0.0297),
            "Lloop lead rsock 30n ic=0",
            r("R32", 0.0297),
            f".tran {dt}n 40u 0 {dt}n uic",
            ".end",
        ]
        x = engine().run("\n".join(deck))
        t = x.vector("time")
        i = x.vector("lloop#branch")
        assert t[-1] > 39.999e-6 and len(i) == len(t)
        j = sum(
            (p * p + q * q) * 0.5 * (b - a)
            for a, b, p, q in zip(t[:-1], t[1:], i[:-1], i[1:], strict=True)
        )
        return {
            "peak_A": round(max(i), 4),
            "integral_A2s": round(j, 9),
            "fraction": round(0.0594 * j / (0.5 * 26.4e-6 * v * v), 7),
        }

    def port(v, connected, open_ref):
        # Isolate one demand: VBUS only, CC inactive, held pressure and a fresh request.
        # No loading by the open input except a 100k ADC bleed when connected.
        nodes = [
            "Vusb usb 0 " + str(v),
            "Vrail v33 0 3.3",
            r("RN5", 10000, 3),
            r("RN5", 10000, 4),
            r("RN9", 100000, 3),
        ]
        if connected:
            nodes.extend(["Rj usb_s bus_adc 2", r("RN13", 100000, 4)])
        if not open_ref:
            nodes.append(r("R14", 2550))
        sensed, trip = op(nodes, "usb_s trip")
        result = model.State().edge(
            permit=True, gate=True, fire=True, want=True, usb=sensed > trip
        )
        return {
            "source_V": v,
            "adc_connected": connected,
            "R14_open": open_ref,
            "usb_s_V": round(sensed, 6),
            "trip_V": round(trip, 6),
            "draw_command": result,
        }

    slow = discharge(2)
    fast = discharge(1)
    assert abs(slow["peak_A"] - fast["peak_A"]) < 0.01
    return {
        "levels": [drive(1, 1), drive(1, 0), drive(0, 0)],
        "charging": [charging(k) for k in (4850, 10000, 18410)],
        "shorted_CE_cold": charging(18410, True),
        "bank": fast,
        "port": [
            port(0, True, False),
            port(5, False, False),
            port(5, True, False),
            port(5, True, True),
        ],
    }
