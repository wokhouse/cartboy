"""Desk sensitivities only. Use the checked-in 2a inert-load results, not device settings."""

import json
from itertools import product

from scope import HERE, V, design


def schedule(width, lines, fps, read):
    # 144 MHz trial. Independent PIO audio clock, 12 cycles per panel strobe.
    # Card payload at 18 MHz and a 0.25 ms handoff allowance. No media stall bound.
    assert width in (1, 8)
    frames = 48_000 // fps
    byte_count = 320 * lines * 2 + 11
    panel = byte_count * (8 // width) / 12e6
    sd = read * 8 / 18e6
    elapsed = panel + sd + 0.00025
    return {
        "bits": width,
        "lines": lines,
        "fps": fps,
        "card_bytes": read,
        "panel_ms": panel * 1000,
        "audio_frames": frames,
        "audio_bytes": frames * 8,
        "slack_ms": (1 / fps - elapsed) * 1000,
        "fits": elapsed <= 1 / fps,
    }


def predict():
    parts, _, _ = design()
    for ref, code in {
        "R17": "C865713",
        "R18": "C865232",
        "R22": "C25077",
        "R13": "C4147",
        "R14": "C25744",
        "U2": "C15483",
        "U105": "C19725033",
        "R111": "C22795",
        "R112": "C23253",
        "C110": "C1779",
        "C27": "C1525",
        "RN113": "C173315",
        "RN111": "C711414",
    }.items():
        assert parts[ref]["code"] == code
    ng = json.loads((V / "results.json").read_text())["ngspice"]
    # U2 in forced PWM. Conservative extra sensitivity: 0.5% line and 0.5% load.
    corners = [
        fb * (1 + 976 * hi / (180 * lo))
        for fb, hi, lo in product([0.495, 0.505], [0.999, 1.001], [0.999, 1.001])
    ]
    lo, hi = min(corners), max(corners)
    strict_min = (3.135 / 0.495 - 1) * 1.001 / 0.999
    strict_max = (3.2 / 0.505 - 1) * 0.999 / 1.001
    rail = {
        "pwm_min_V": lo,
        "pwm_max_V": hi,
        "nominal_V": 0.5 * (1 + 976 / 180),
        "line_load_low_V": lo * 0.99,
        "line_load_high_V": hi * 1.01,
        "strict_gain_span": strict_max - strict_min,
        "over_3V2_mV": 1000 * (hi - 3.2),
        "usb_margin_mV": (lo * 0.99 - 3.135) * 1000,
        "panel_margin_mV": (3.3 - hi * 1.01) * 1000,
        "led_margin_at_45_mA_mV": (2.9 + 0.045 * 10 * 0.99 - 3.3) * 1000,
        "led_R_W": 0.045**2 * 10 * 1.01,
    }
    # Explicit planning allowances, not guaranteed maxima or current measurements.
    game_mA = {
        "processor": 100,
        "card": 200,
        "display": 25,
        "backlight": 45,
        "audio": 200,
        "misc": 20,
    }
    quiet_mA = {
        "processor": 65,
        "card": 5,
        "display": 25,
        "backlight": 15,
        "audio": 15,
        "misc": 10,
    }
    peak_W = sum(game_mA.values()) / 1000 * 3.3
    load_W = max(p["current_A"] * p["out_V"] for p in ng["dc"])
    bat = 3.2
    eff = 0.85
    play_A = peak_W / (eff * bat)
    # Include the resident regulator at a separate rail (30 mA trial) and allowance for bias.
    control_A = 0.03 * 3.3 / (eff * bat) + 0.002
    full_A = play_A + control_A + load_W / (eff * bat)
    pack = {
        "game_mA": game_mA,
        "quiet_mA": quiet_mA,
        "play_A": play_A,
        "combined_peak_A": full_A,
        "inert_max_W": load_W,
        "headroom_to_5A_A": 5 - full_A,
        "ohms_at_3V7": (3.7 - bat) / full_A,
        "ohms_at_3V4": (3.4 - bat) / full_A,
        "peak_efficiency_floor": (peak_W + load_W + 0.03 * 3.3) / ((5 - 0.002) * bat),
        "sweep": [
            {
                "V": vb,
                "efficiency": e,
                "current_A": (peak_W + load_W + 0.03 * 3.3) / (e * vb) + 0.002,
            }
            for vb, e in product((3.2, 3.7, 4.1), (0.75, 0.85, 0.95))
        ],
    }
    # CE high does not disconnect SYS. Allow 1 mA chip bias outside the limit too.
    branch = 5 / (91 * 0.99 + 10 * 0.99) + 5 / (100 * 0.99 + 5.1 * 0.99)
    resident = 0.03 * 1000 * 3.3 / (0.85 * 4.5) + 2  # additional 2 mA for DC loads
    # Do not multiply two current accuracies. Keep the wider of the two screens.
    narrow = ng["set_current_mA"]
    charger_floor = min(narrow[0], 300000 * 0.9 / (820 * 1.01))
    charger_ceiling = max(narrow[1], 300000 * 1.1 / (820 * 0.99))
    charge_min = min(charger_floor, 450 - resident - 1)

    def net_charge(mA):
        return charge_min - 3.3 * sum(mA.values()) / (eff * 3.7) - 1

    gains = [1 + 91 * h / (10 * l) for h, l in product([0.99, 1.01], repeat=2)]
    usb = {
        "attach_V": [0.396 * min(gains), 0.404 * max(gains)],
        "release_V": [0.387 * min(gains), 0.4 * max(gains)],
        "direct_uF": 4.7 + 0.1,
        "external_dividers_mA": branch,
        "resident_mA": resident,
        "charge_setting_mA": [charger_floor, charger_ceiling],
        "termination_example_mA": 1000 * 0.1 * 300 / 820 - 50,
        "charge_headroom_mA": 450 - resident - 1 - charger_ceiling,
        "high_source_margin_mA": 1500 - 498 - 1 - branch,
        "default_active_margin_mA": 100 - resident - 1 - branch,
        "suspend_controller_budget_mA": 2.5 - 1 - branch,
        "suspend_active_margin_mA": 2.5 - resident - 1 - branch,
        "play_fast_charge_net_floor_mA": net_charge(game_mA),
        "quiet_fast_charge_net_floor_mA": net_charge(quiet_mA),
        "typical_termination_mA": 1000 * 0.1 * 300 / 820,
    }
    cases = [
        schedule(*x)
        for x in [
            (1, 288, 60, 1024),
            (8, 288, 60, 1024),
            (8, 320, 60, 0),
            (8, 320, 30, 4096),
            (8, 288, 60, 8192),
        ]
    ]
    return {"rail": rail, "pack": pack, "usb": usb, "schedule": cases, "release": False}


def text():
    return json.dumps(predict(), indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    dest = HERE / "screens.json"
    if dest.exists():
        assert dest.read_text() == text()
    else:
        dest.write_text(text())
    print("desk scenarios reproduced. Not a hardware qualification.")
