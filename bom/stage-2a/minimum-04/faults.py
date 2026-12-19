"""DC endpoints with U3 held; no timing or physical interruption claim."""

import json
import subprocess
import sys
from pathlib import Path

import board as b
import cutoff as k


def execute():
    # Keep libngspice in a child just as board.execute() does.
    r = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve())],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if r.returncode:
        raise RuntimeError(r.stderr[-1200:])
    return json.loads(r.stdout)


def simulate():
    sp = b.sp.Spice()
    rows = []

    def step(name, h, gate=True, en=True, ms=1, extra="", **kwargs):
        t = b.Stimulus(**kwargs)
        q = b.c.Outputs("freeze", "low", "11", en)
        # Do not give the timer perfect knowledge of port presence. Drive the
        # actual sense dividers and read the comparator output at the latch.
        pre = b.read(sp, t, q, gate, h.bits())
        h.sample(
            ms,
            pre["gate"] > pre["half"],
            pre["en"] > 1.8,
            pre["clear"] > 1.65,
            pre["v33"] > 3,
        )
        if not name:
            return
        deck = b.deck(t, q, gate, h.bits())
        if extra:
            deck = deck.replace("\n.op\n", f"\n{extra}\n.op\n")
        sp.run(deck)

        def v(key):
            return round(sp.vector(key)[0], 7)

        rows.append(
            {
                "event": name,
                "ms": ms,
                "gate_V": v("gate"),
                "en_V": v("en"),
                "cc1_V": v("cc1"),
                "cc2_V": v("cc2"),
                "vbus_V": v("usb"),
                "clear_V": v("clear"),
                "armed_V": v("armed"),
                "spent_V": v("spent"),
                "window_V": v("window"),
                "before_switch_V": v("out"),
                "tip_V": v("tip"),
                "ce_V": v("ce_n"),
                "cell_A": -v("vcell#branch"),
                "mutation": extra,
            }
        )

    def active(name="", **kw):
        h = k.Hardware(**kw)
        step("", h, False, False)
        step("", h, True, False)
        step(name, h)
        assert h.bits() == (True, True, True)
        return h

    h = active("active")
    step("silent-plug-equivalent", h, advert=0)
    step("release", h, False)
    step("renew-held-en", h)
    for label, inputs in [
        ("cc1", {"rp1": 56000}),
        ("cc2", {"rp2": 56000}),
        ("vbus", {"usb": 5}),
    ]:
        h = active()
        step(label, h, **inputs)
        step("held-after-" + label, h, ms=300)
        step("en-low-" + label, h, en=False)
        step("retry-" + label, h)
        step("", h, False, False)
        step("", h, True, False)
        step("fresh-" + label, h)
    h = active()
    step("before-expiry", h, ms=k.DEADLINE_MS - 1)
    step("expired", h)
    step("expired-en-low", h, en=False)
    step("expired-retry", h)
    h = active()
    step("dropped-en", h, en=False)
    step("restart-in-window", h)
    step("deadline-absent", active(pulse_ms=float("inf")), ms=10000)
    # Bypassing U7 is a sensitivity control on the frozen command, not a
    # single fault argument. CE is a separate single fault on the charger.
    step("bypassed", active(), usb=5, extra="Rbypass out lead .020")
    for label, extra in [("ce-normal", ""), ("ce-short", "Rfault ce_n 0 0.1")]:
        step(label, k.Hardware(), False, False, usb=5, voc=3.6, extra=extra)
    return rows


if __name__ == "__main__":
    print(json.dumps(simulate(), allow_nan=False))
