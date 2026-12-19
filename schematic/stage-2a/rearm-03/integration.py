"""Release refusal for the unpowered schematic. The host cannot authorize a charge."""

import json
import subprocess
import sys
from importlib import import_module
from pathlib import Path

from analog import Rig
from charge import trials
from check import HERE, ROOT, rows
from tables import serialize
from timing import corners


def host(f):
    study = ROOT / "study/stage-2a"
    subprocess.run(
        ["sha256sum", "-c", "--strict", "--quiet", "SHA256SUMS"], cwd=study, check=True
    )
    features = study / "features"
    sys.path.insert(0, str(features))
    try:
        product = import_module("product")
    finally:
        sys.path.pop(0)
    for m in (product, product.wire):
        if Path(m.__file__).resolve().parent != features:
            raise ImportError(m.__file__)
    b = f.b
    f.reset()
    unit = product.Controller(product.Retained(False), profile="validation")
    events = []
    last = False
    bits = "00"

    def tick(name, action=None, gate=False, cable=False, severe=False):
        nonlocal last, bits
        t = b.Stimulus(usb=5 if cable else 0, rp1=22000 if cable else 1e12)
        # Apply the external input with prior commands before controller action.
        pre = f.event(gate, last, bits=bits, stimulus=t)

        def adc(node):
            return b.c.adc(f.v(node), f.v("v33"))

        sample = product.Sample(
            adc("bat_s"),
            f.v("gate") > 1.8,
            adc("cc1"),
            adc("cc2"),
            adc("usb_s"),
            severe=severe,
        )
        status = unit.step(sample, local=action)
        assert status.mode != "preheat"
        bits = status.selection or "00"
        last = status.mode == "draw"
        now = f.event(gate, last, bits=bits, stimulus=t)
        events.append(
            {
                "event": name,
                "mode": status.mode,
                "cause": status.cause,
                "result": status.result,
                "level": status.level,
                "observed": status.observed_power,
                "source_ok": int(b.c.grant(sample.cc1, sample.cc2, sample.vbus)),
                "feed": int(f.v("feed") > 1),
                "prior_pair": pre["pair"],
                "pair": now["pair"],
                "tip_V": now["tip"],
            }
        )

    tick("boot")
    tick("unlock", "unlock")
    tick("rest")
    tick("preheat", "preheat")
    for level in ("low", "middle", "high"):
        tick("set-" + level, level)
        tick("select-" + level, gate=True)
        tick(level, gate=True)
        if level != "high":
            tick("release-" + level)
            tick("idle-" + level)
    tick("silent", gate=True)  # no change in signals on silent insertion
    tick("attach", gate=True, cable=True)
    tick("source", gate=True, cable=True)
    tick("return", gate=True)
    tick("trip", severe=True)
    unit.reboot()
    tick("post-reset", cable=True)
    return events


def spent_cases(f):
    # The output fails during a valid draw. Keep EN high until forced expiry.
    for port in ("cc1", "cc2", "bus", ""):
        gate = int(bool(port))  # no port: pressure release alone
        faults = ("spent-low",) if port else ("", "spent-low")
        for fault in faults:
            name = (port or "release") + "-" + (fault or "intact")
            yield {"trial": name, "step": "start", **f.start()}
            if fault:
                point = f.event(1, 1, fault=fault)
                yield {"trial": name, "step": "stuck", **point}
            point = f.event(gate, 1, port=port, fault=fault)
            yield {"trial": name, "step": "veto" if port else "release", **point}
            for tag in ("held", "expiry"):
                point = f.event(gate, 1, fault=fault, expire=tag == "expiry")
                yield {"trial": name, "step": tag, **point}


def loads(f):
    result = []
    for port in ("cc1", "cc2", "bus"):
        for fault in ("", "clamp", "backup", "bridge"):
            name = port + "-" + (fault or "intact")
            initial = "" if fault == "bridge" else fault
            result.append({"trial": name, "step": "start", **f.start(initial)})
            result.append(
                {"trial": name, "step": "veto", **f.event(1, 1, port=port, fault=fault)}
            )
            if fault == "bridge":
                continue
            for tag, en in [("held", 1), ("drop", 0), ("retry", 1)]:
                result.append(
                    {"trial": name, "step": tag, **f.event(1, en, fault=fault)}
                )
            result.append({"trial": name, "step": "fresh", **f.fresh(fault)})
    for fault in ("vin", "receiver", "switch-open", "blink", "wire"):
        result.append({"trial": fault, "step": "start", **f.start()})
        result.append({"trial": fault, "step": "lost", **f.event(1, 1, fault=fault)})
        result.append({"trial": fault, "step": "back", **f.event(1, 1)})
        result.append({"trial": fault, "step": "fresh", **f.fresh()})
    result.extend(spent_cases(f))
    return result


def evaluate():
    f = Rig()
    profile = host(f)
    points = loads(f)
    cases = {(r["trial"], r["step"]): r for r in points}
    assert len(cases) == len(points)
    by_name = {r["event"]: r for r in profile}
    assert len(by_name) == len(profile)
    charging = {(r["voc"], r["trial"], r["event"]): r for r in trials(f)}
    restore = charging[3.6, "status", "restored"]
    assert (
        restore["eligible"] > 2.7
        and restore["clock_edge"] == 0
        and restore["feed"] < 0.1
    )
    hot = corners()
    # Same electrical pressure edge presented without physical demand.
    false = f.start()["tip"]
    # Force the wrong physical selector code after a valid low request.
    wrong = f.event(1, 1, bits="01")["tip"]
    resistance = f.b.Stimulus().ohms
    evidence = {
        "USB": {
            "silent_V": by_name["silent"]["tip_V"],
            "max_clamp_open_veto_V": max(
                cases[key + "-clamp", "veto"]["tip"] for key in ("cc1", "cc2", "bus")
            ),
            "min_spent_low_veto_V": min(
                cases[key + "-spent-low", "veto"]["tip"]
                for key in ("cc1", "cc2", "bus")
            ),
        },
        "CHARGE": {
            "ce_failed_before_grant_A": charging[3.6, "ce", "preflight"]["cell_A"],
            "ce_failed_after_grant_A": charging[3.6, "ce", "admitted"]["cell_A"],
            "fresh_clock_after_trip_A": charging[3.6, "cold-trip", "reclock"]["cell_A"],
        },
        "TEMP": {
            "cold_preflight_mV": hot["cold_prime_mV"],
            "hot_both_mV": hot["hot_both_mV"],
        },
        "FAULT": {
            "false_pressure_V": false,
            "long_loss_restored_V": cases["vin", "back"]["tip"],
            "short_loss_restored_V": cases["blink", "back"]["tip"],
            "contact_return_V": cases["wire", "back"]["tip"],
            "spent_low_release_starts": cases["release-spent-low", "release"]["starts"],
        },
        "LEVEL": {
            "requested_W": round(false**2 / resistance, 7),
            "wrong_W": round(wrong**2 / resistance, 7),
        },
    }
    assert {
        r["id"] for r in rows(ROOT / "bom/stage-2a/requirements-01/matrix.csv")
    } == evidence.keys()
    # These are positive witnesses of failure, not criteria for a future pass.
    assert (
        evidence["USB"]["silent_V"] > 2
        and evidence["USB"]["max_clamp_open_veto_V"] < 0.001
        and evidence["USB"]["min_spent_low_veto_V"] > 2
    )
    assert (
        evidence["CHARGE"]["ce_failed_before_grant_A"] > 0
        and evidence["CHARGE"]["ce_failed_after_grant_A"] < -0.4
    )
    assert (
        evidence["TEMP"]["cold_preflight_mV"] < 0
        and evidence["TEMP"]["hot_both_mV"] < 0
    )
    assert (
        cases["vin", "back"]["tip"] < 0.001
        and cases["blink", "back"]["tip"] > 2
        and evidence["FAULT"]["spent_low_release_starts"] == 2
        and false > 2
    )
    assert wrong > false + 0.1
    return {
        "host.csv": profile,
        "load.csv": points,
        "outcomes.json": {k: {"decision": "HOLD", **v} for k, v in evidence.items()},
    }


def main():
    data = evaluate()
    reports = {
        k: serialize(v)
        if k.endswith(".csv")
        else json.dumps(v, indent=2, allow_nan=False) + "\n"
        for k, v in data.items()
    }
    if len(sys.argv) == 3 and sys.argv[1] == "--stdout":
        print(reports[sys.argv[2]], end="")
        return 0
    if sys.argv[1:] not in ([], ["--require-release"]):
        raise ValueError("invalid arguments")
    for k, value in reports.items():
        if value != (HERE / k).read_text():
            raise ValueError("stale evidence: " + k)
    print("HOLD: five open requirements. No layout transfer, order or power.")
    return 2 if sys.argv[1:] else 0


if __name__ == "__main__":
    raise SystemExit(main())
