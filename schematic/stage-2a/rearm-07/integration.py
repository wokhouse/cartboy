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


def loads(f):
    result = []

    def log(name, tag, point):
        result.append({"trial": name, "step": tag, **point})

    # One failed output at a time. Inject after acceptance rather than
    # counting a fault that prevents start as successful interruption.
    for port in ("cc1", "cc2", "bus", ""):
        for fault in (
            "",
            "clamp",
            "backup",
            "bridge",
            "spent-low",
            "en-high",
            "clear-high",
            "window-high",
        ):
            name = (port or "release") + "-" + (fault or "intact")
            log(name, "start", f.start())
            log(name, "before", f.event(1, 1, fault=fault))
            log(name, "veto", f.event(bool(port), 1, port=port, fault=fault))
            for tag, want in [("held", 1), ("drop", 0), ("retry", 1)]:
                log(name, tag, f.event(1, want, fault=fault))
            log(name, "restore", f.event(1, 1))
            log(name, "fresh", f.fresh())
    for fault in ("vin", "receiver", "switch-open", "blink", "wire", "en-low"):
        log(fault, "start", f.start())
        log(
            fault,
            "lost",
            f.event(1, 1, fault=fault, brief=fault in ("blink", "en-low")),
        )
        log(fault, "back", f.event(1, 1))
        log(fault, "fresh", f.fresh())
    for ms in (3, 7):
        name = "frozen-" + str(ms)
        log(name, "start", f.start())
        log(name, "before", f.event(1, 1, fault="u8-active"))
        log(name, "release", f.event(0, 1, fault="u8-active", gap_ms=ms))
        log(name, "back", f.event(1, 1, fault="u8-active", carry=True))
        log(name, "restore", f.event(1, 1))
        log(name, "drop", f.event(1, 0))
        log(name, "retry", f.event(1, 1))
        log(name, "fresh", f.fresh())
    for used in (False, True):
        name = "idle-used" if used else "idle-unused"
        f.reset()
        log(name, "start", f.fresh() if used else f.event(0, 1))
        log(name, "inverted", f.event(used, 1, fault="idle-high"))
        if used:
            log(name, "release", f.event(0, 1, fault="idle-high"))
        log(name, "pressure", f.event(1, 1, fault="idle-high"))
        log(name, "back", f.event(1, 1))
        log(name, "drop", f.event(1, 0))
        log(name, "retry", f.event(1, 1))
        log(name, "fresh", f.fresh())
    for fault in ("clear-low", "token-low"):
        for early in (True, False):
            name = fault + ("-early" if early else "-late")
            if early:
                f.reset()
                log(name, "idle", f.event(0, 0))
                log(name, "pressure", f.event(1, 0))
            else:
                log(name, "start", f.start())
            log(name, "lost", f.event(1, 1, fault=fault, brief=True))
            log(name, "back", f.event(1, 1, carry=True))
            log(name, "fresh", f.fresh())
    for brief in (True, False):
        name = "expires" if brief else "expires-after-proof"
        log(name, "start", f.start())
        log(name, "off", f.event(1, 1, expire=True, brief=brief))
        log(name, "back", f.event(1, 1, fault="idle-high", carry=brief))
        log(name, "fresh", f.fresh())
    # These histories test a physical trip with the primary deadline
    # suppressed, not an enforced timing relationship between channels.
    for fault in ("", "window-high", "bridge", "u8-active"):
        name = "pressure-" + (fault or "intact")
        log(name, "start", f.start())
        log(name, "before", f.event(1, 1, fault=fault))
        log(name, "cut", f.event(1, 1, aged=True, fault=fault))
        log(name, "held", f.event(1, 1, aged=True, fault=fault))
        log(name, "restore", f.event(1, 1, aged=True))
        log(name, "drop", f.event(1, 0, aged=True))
        log(name, "retry", f.event(1, 1, aged=True))
        log(name, "fresh", f.fresh())
    for name, fault in [("open-on-first", "wire"), ("inside-aperture", "token-low")]:
        f.reset()
        log(name, "idle", f.event(0, 0))
        log(name, "pressure", f.event(1, 0))
        log(
            name,
            "lost",
            f.event(1, 1, fault=fault, brief=True, within=fault == "token-low"),
        )
        log(name, "back", f.event(1, 1, carry=True))
    log("missed-contact", "start", f.start())
    log("missed-contact", "lost", f.event(1, 1, fault="wire", miss_low=True))
    log("missed-contact", "back", f.event(1, 1))
    log("overload", "start", f.start())
    log("overload", "fault", f.event(1, 1, stimulus=f.b.Stimulus(ohms=0.6)))
    log("overload", "back", f.event(1, 1))
    return result


def evaluate():
    f = Rig()
    profile = host(f)
    points = loads(f)
    cases = {(r["trial"], r["step"]): r for r in points}
    assert len(cases) == len(points)
    by_name = {r["event"]: r for r in profile}
    assert len(by_name) == len(profile)
    runs = trials(f)
    charging = {(r["voc"], r["trial"], r["event"]): r for r in runs}
    assert len(charging) == len(runs)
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
    # Ideal stored energy only: not current limit or let-through energy.
    parts = rows(HERE / "parts.csv")
    inventory = {p["ref"]: p for p in parts}
    assert len(parts) == len(inventory) == 109
    for ref in ("C2", "C3"):
        assert (
            inventory[ref]["code"] == "C15850"
            and inventory[ref]["pins_by_number"] == "out 0"
        )
    evidence = {
        "USB": {
            "silent_V": by_name["silent"]["tip_V"],
            "max_clamp_open_veto_V": max(
                cases[key + "-clamp", "veto"]["tip"] for key in ("cc1", "cc2", "bus")
            ),
            "max_spent_low_veto_V": max(
                cases[key + "-spent-low", "veto"]["tip"]
                for key in ("cc1", "cc2", "bus")
            ),
        },
        "CHARGE": {
            "hot_sink_open_A": charging[3.6, "shared-hot-miss-active", "hot"]["cell_A"],
            "request_cycle_A": charging[3.6, "normal-cycle-active", "restart"][
                "cell_A"
            ],
            "feed_high_reenable_A": charging[3.6, "feed-high-active", "again"][
                "cell_A"
            ],
            "missed_spend_with_ce_short_A": charging[3.6, "spend-missed", "reclock"][
                "cell_A"
            ],
            "weld_hot_A": charging[3.6, "weld-hot", "hot"]["cell_A"],
            "weld_withdraw_A": charging[3.6, "weld-hot", "withdraw"]["cell_A"],
            "ce_failed_before_grant_A": charging[3.6, "ce", "preflight"]["cell_A"],
            "ce_failed_after_grant_A": charging[3.6, "ce", "admitted"]["cell_A"],
            "fresh_clock_after_trip_A": charging[3.6, "cold-trip", "reclock"]["cell_A"],
        },
        "TEMP": {
            "one_clamp_open_A": charging[3.6, "bias-open-36", "hot"]["cell_A"],
            "both_clamps_open_A": charging[3.6, "both-open-36", "hot"]["cell_A"],
            "hot_preflight_mV": hot["hot_prime_mV"],
            "cold_clamped_mV": hot["cold_clamped_mV"],
            "hot_clamped_mV": hot["hot_clamped_mV"],
            "cold_preflight_mV": hot["cold_prime_mV"],
            "hot_both_mV": hot["hot_both_mV"],
        },
        "FAULT": {
            "primary_stuck_at_pressure_limit_V": cases["pressure-window-high", "cut"][
                "tip"
            ],
            "restored_during_blank_V": cases["open-on-first", "back"]["tip"],
            "missed_contact_V": cases["missed-contact", "back"]["tip"],
            "returned_inside_launch_V": cases["inside-aperture", "back"]["tip"],
            "overload_before_stop_A": cases["overload", "fault"]["before_A"],
            "false_pressure_V": false,
            "starts_before_false_rest": cases["idle-used", "start"]["starts"],
            "extra_starts_on_false_rest": cases["idle-used", "inverted"]["starts"]
            - cases["idle-used", "start"]["starts"],
            "bank_before_switch_uJ": round(
                0.5 * 20 * cases["frozen-3", "before"]["out"] ** 2, 5
            ),
            "timer_starts_during_false_rest": cases["idle-used", "inverted"]["starts"],
            "post_expiry_V": cases["expires", "back"]["tip"],
            "first_late_V": cases["token-low-early", "back"]["tip"],
            "clear_recovery_V": cases["clear-low-late", "back"]["tip"],
            "long_loss_restored_V": cases["vin", "back"]["tip"],
            "short_loss_restored_V": cases["blink", "back"]["tip"],
            "contact_return_V": cases["wire", "back"]["tip"],
            "spent_low_release_starts": cases["release-spent-low", "veto"]["starts"],
            "spent_low_release_V": cases["release-spent-low", "veto"]["tip"],
            "frozen_3ms_return_V": cases["frozen-3", "back"]["tip"],
            "frozen_7ms_return_V": cases["frozen-7", "back"]["tip"],
            "idle_recovery_V": cases["idle-used", "back"]["tip"],
            "false_idle_start_V": cases["idle-unused", "back"]["tip"],
        },
        "LEVEL": {
            "requested_W": round(false**2 / resistance, 7),
            "wrong_W": round(wrong**2 / resistance, 7),
        },
    }
    matrix = rows(ROOT / "bom/stage-2a/requirements-01/matrix.csv")
    assert len(matrix) == len(evidence) and {r["id"] for r in matrix} == evidence.keys()
    # These are positive witnesses of failure, not criteria for a future pass.
    assert (
        evidence["USB"]["silent_V"] > 2
        and evidence["USB"]["max_clamp_open_veto_V"] < 0.001
        and evidence["USB"]["max_spent_low_veto_V"] < 0.001
    )
    assert (
        evidence["CHARGE"]["ce_failed_before_grant_A"] > 0
        and evidence["CHARGE"]["ce_failed_after_grant_A"] < -0.4
        and evidence["CHARGE"]["fresh_clock_after_trip_A"] > 0
        and evidence["CHARGE"]["weld_hot_A"] > 0
        and evidence["CHARGE"]["weld_withdraw_A"] > 0
        and evidence["CHARGE"]["hot_sink_open_A"] < -0.4
        and evidence["CHARGE"]["request_cycle_A"] < -0.4
        and evidence["CHARGE"]["feed_high_reenable_A"] < -0.4
        and evidence["TEMP"]["both_clamps_open_A"]
        < -0.4
        < 0
        < evidence["TEMP"]["one_clamp_open_A"]
    )
    assert (
        min(
            evidence["TEMP"][k]
            for k in (
                "cold_preflight_mV",
                "hot_preflight_mV",
                "cold_clamped_mV",
                "hot_clamped_mV",
            )
        )
        > 0
        and evidence["TEMP"]["hot_both_mV"] < 0
    )
    assert (
        cases["vin", "back"]["tip"] < 0.001
        and cases["blink", "back"]["tip"] < 0.001
        and cases["wire", "back"]["tip"] < 0.001
        and cases["open-on-first", "back"]["tip"] > 2
        and cases["inside-aperture", "back"]["tip"] > 2
        and cases["missed-contact", "back"]["tip"] > 2
        and cases["pressure-window-high", "cut"]["tip"] < 0.001
        and evidence["FAULT"]["spent_low_release_starts"] == 1
        and evidence["FAULT"]["spent_low_release_V"] < 0.001
        and evidence["FAULT"]["idle_recovery_V"] < 0.001
        and evidence["FAULT"]["false_idle_start_V"] < 0.001
        and evidence["FAULT"]["frozen_3ms_return_V"] < 0.001
        and evidence["FAULT"]["timer_starts_during_false_rest"] == 1
        and evidence["FAULT"]["post_expiry_V"] < 0.001
        and evidence["FAULT"]["first_late_V"] < 0.001
        and evidence["FAULT"]["clear_recovery_V"] < 0.001
        and evidence["FAULT"]["frozen_7ms_return_V"] < 0.001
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
