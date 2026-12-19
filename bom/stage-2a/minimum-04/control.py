"""Host-side functional model. No GPIO, firmware upload or live outputs."""

import sys
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "minimum-01"
sys.path.insert(0, str(BASE))
try:
    stage = import_module("study")
    spice = import_module("simulate")
finally:
    sys.path.pop(0)
if any(Path(m.__file__).resolve().parent != BASE for m in (stage, spice)):
    raise ImportError("expected local minimum-01 modules")

TICK_MS = 10
QUIET = (
    25  # continuous idle samples, after the last positive or invalid USB observation
)
MAX_RUN = 300  # study only; hard stop clock is independent of this count


@dataclass
class Puff:
    """Pressure at socket -> threshold at sensor. Transfer is a scenario input."""

    held: int = 0

    def sample(self, socket_pa: float, transfer: float = 0.8) -> bool:
        if not 0 <= transfer <= 1:
            raise ValueError("pressure transfer")
        self.held = self.held + TICK_MS if socket_pa * transfer <= -100 else 0
        return 30 <= self.held < 12000


# V33 in forced operation. 24 counts is a study allowance, not a WCH guarantee.
ADC_ALLOWANCE = 24
FLOOR = {k: max(3.20, stage.floor_voltage(k)) for k in stage.BITS}


def adc(pin_v, rail=3.3):
    return max(0, min(4095, round(pin_v / rail * 4095)))


def lower(code):
    # Allow 2 uA through the divider (5.005k maximum parallel resistance).
    return max(0, (code - ADC_ALLOWANCE - 0.5) * 3.267 / 4095 - 2e-6 * 5005) / 0.5005


def minimum(level, running=False):
    v = FLOOR[level]
    if running:
        return v
    bound = stage.conditions(level)
    power = bound.max_v * (bound.max_a + 0.00025)
    return v + 0.20 * (power / (0.85 * v) + 0.015)


def allowed(level, code, running=False):
    return (
        level in FLOOR and 0 <= code <= 4095 and lower(code) >= minimum(level, running)
    )


LEVELS = tuple(stage.BITS)


@dataclass(frozen=True)
class Outputs:
    mode: str
    level: str
    bits: str = "00"
    en: bool = False
    charge: bool = False
    led: str = "off"


def grant(cc1, cc2, vbus):
    # Restricted 5 V test source. Reject the edge bands, not a PD decoder.
    a, b = sorted([cc1, cc2])
    return (
        adc(4.6 / 2) <= vbus <= adc(5.35 / 2)
        and a < adc(0.15)
        and adc(0.76) <= b <= adc(1.97)
    )


class Controller:
    """10 ms control samples after the logic rail has settled."""

    def __init__(self):
        self.level = "low"
        self.mode = "wait"
        self.held = 0
        self.flash = 0
        self.quiet = 0
        self.ticks = 0

    def step(self, pack, *, button=False, gate=False, cc1=0, cc2=0, vbus=0):
        # A 2:1 divider feeds the VBUS input. CC can rise before VBUS.
        sane = all(type(code) is int and 0 <= code <= 4095 for code in (cc1, cc2, vbus))
        stop = not sane or vbus >= adc(0.5) or max(cc1, cc2) >= adc(0.15)
        if not button:
            self.held = 0
        elif self.held < 0 or gate or stop or self.mode != "idle":
            self.held = -1
        else:
            self.held += 1
        self.flash = max(0, self.flash - 1)
        if stop:
            self.quiet = QUIET
            self.ticks = 0
            # Drop a live draw first. Check the source again on the next sample.
            valid = sane and self.mode != "draw" and grant(cc1, cc2, vbus)
            self.mode = "wait"
            self.flash = 0
            return Outputs("usb" if valid else "usb-stop", self.level, charge=valid)
        if self.quiet:
            self.quiet = QUIET if gate or button else self.quiet - 1
            self.mode = "wait" if self.quiet else "idle"
            return Outputs(self.mode, self.level)
        if not gate:
            self.ticks = 0
            if self.mode == "idle" and self.held == 3:
                self.level = LEVELS[(LEVELS.index(self.level) + 1) % len(LEVELS)]
                self.flash = 30
            self.mode = "idle"
        elif self.mode in ("idle", "select", "draw"):
            self.flash = 0
            if not allowed(self.level, pack, running=self.mode == "draw"):
                self.mode = "unavailable"
            elif self.mode == "idle":
                self.mode = "select"
            else:
                if self.ticks >= MAX_RUN:
                    self.mode = "expired"
                else:
                    self.ticks += 1
                    self.mode = "draw"
        bits = stage.BITS[self.level] if self.mode in ("select", "draw") else "00"
        led = (
            {"low": "green", "middle": "blue", "high": "red"}[self.level]
            if self.flash
            else "off"
        )
        return Outputs(self.mode, self.level, bits, en=self.mode == "draw", led=led)
