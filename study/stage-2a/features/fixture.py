"""Disconnected validation-profile bridge to the pin-ordered DC study. No device I/O."""

import importlib
import json
import sys
from pathlib import Path

import product

MODEL = Path(__file__).resolve().parents[3] / "bom/stage-2a/minimum-04"
sys.path.insert(0, str(MODEL))
try:
    b = importlib.import_module("board")
    c = importlib.import_module("control")
    hw = importlib.import_module("cutoff")
finally:
    sys.path.pop(0)
if any(Path(m.__file__).resolve().parent != MODEL for m in (b, c, hw)):
    raise ImportError(MODEL)


def compare_thresholds():
    assert (
        c.QUIET == product.QUIET
        and c.MAX_RUN == product.MAX_RUN
        and c.TICK_MS == product.TICK_MS
    )
    count = 0
    for level in c.LEVELS:
        for running, threshold in [(True, product.RUN), (False, product.START)]:
            for code in range(4096):
                assert (code >= threshold[level]) == c.allowed(level, code, running), (
                    level,
                    running,
                    code,
                )
                count += 1
    return count


def simulate():
    # Deliberately no frame or virtual profile on this path. Use the analog
    # front ends and read the independent window before changing commands.
    engine = b.sp.Spice()
    stop = hw.Hardware()
    unit = product.Controller(product.Retained(False))
    q = c.Outputs("locked", "low")
    trial = {}

    def tick(name, action=None, gate=False, trip=False, plug=False):
        nonlocal q
        t = b.Stimulus(voc=4.0, usb=5 if plug else 0, rp1=22000 if plug else 1e12)
        pins = b.read(engine, t, q, gate, stop.bits())
        clear = pins["clear"] > 1.65
        stop.sample(c.TICK_MS, pins["gate"] > pins["half"], pins["en"] > 1.8, clear)

        def adc(k):
            return c.adc(pins[k], pins["v33"])

        sample = product.Sample(
            adc("bat_s"),
            pins["gate"] > 1.8,
            adc("cc1"),
            adc("cc2"),
            adc("usb_s"),
            severe=trip,
        )
        status = unit.step(sample, local=action)
        assert status.mode != "preheat"
        # The ordinary lock denies demand, not healthy USB recovery. In the
        # service state block charge too. CE remains physically defeatable.
        charge = (
            not q.en
            and status.mode == "locked"
            and status.cause == "cable"
            and c.grant(sample.cc1, sample.cc2, sample.vbus)
        )
        q = c.Outputs(
            status.mode,
            status.level,
            status.selection or "00",
            status.mode == "draw",
            charge,
        )
        stop.sample(0, gate, q.en, clear)
        result = b.read(engine, t, q, gate, stop.bits())
        trial[name] = {
            "mode": status.mode,
            "result": status.result,
            "observed": status.observed_power,
            "en": q.en,
            "charge": q.charge,
            "tip_V": round(result["tip"], 6),
            "raw_pack_V": round(result["pack"], 6),
            "cell_A": round(result["cell_A"], 6),
        }

    tick("startup")
    tick("change", "unlock")
    tick("rest")
    tick("level", "middle")
    tick("denied", "preheat")
    tick("select", gate=True)
    tick("active", gate=True)
    tick("attach", gate=True, plug=True)
    tick("charge", gate=True, plug=True)
    tick("held", gate=True)
    tick("trip", trip=True)
    unit.reboot()
    tick("post-reset", plug=True)
    return trial


if __name__ == "__main__":
    print("eligibility comparisons:", compare_thresholds())
    print(json.dumps(simulate(), indent=2))
