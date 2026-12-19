"""Event model of U8/U9, separate from the decision maker. Settled supplies only.

Advance time even when no controller instructions run. Inputs must already have
crossed receiver thresholds. Comparator/logic propagation and clock apertures
are not resolved here. The DC harness obtains U10 decisions from the circuit.
"""

from dataclasses import dataclass
from math import exp, log

DEADLINE_MS = 470000 * 10e-6 * 1000  # trial K=1, not a bound for the actual MLCC or U9
# From fully discharged C20, R18 and R19. Approximate 0.6 VCC crossing, no leakage.
RECOVERY_MS = -1000 * (10000 + 2550) * 1e-6 * log(0.4 * (10000 + 2550) / 10000)


@dataclass
class Hardware:
    pulse_ms: float = DEADLINE_MS
    armed: bool = False
    spent: bool = False
    gate: bool = False
    en: bool = False
    remaining: float = 0.0
    delay: float = 0.0  # ordinary entry is after power settling

    cap: float = 1.0  # C20 voltage divided by VCC. Start after a quiet, settled rail.

    def bits(self):
        return self.armed, self.spent, self.remaining > 0

    def sample(self, ms, gate, en, clear=True, powered=True):
        if ms < 0:
            raise ValueError("event order")
        self.remaining = max(0.0, self.remaining - ms)
        # Assume the sampled clear condition for the preceding interval. Ideal
        # hard sink through R19, then recharge through R18+R19. A short veto
        # can have *zero* delay on release, not a guaranteed fresh quiet time.
        if not powered:
            self.cap = 0.0  # full loss only, not brownout
        elif not clear:
            self.cap *= exp(-ms / 2.55)
        else:
            self.cap = 1 - (1 - self.cap) * exp(-ms / 12.55)
        self.delay = max(0.0, 12.55 * log(max(1.0, (1 - self.cap) / (0.4 * 1.255))))
        if not powered or not clear:
            self.armed = False
        elif gate and not self.gate and not self.delay:
            self.armed = True  # U8.3; release of CLR alone cannot reload either half
        if not self.armed or not gate:
            self.spent = False  # U8.13 low via R17 or the fourth open drain
            self.remaining = 0.0
        elif en and not self.en and not self.spent and self.gate:
            self.spent = True  # U8.9 high, stays high even on expiry
            self.remaining = self.pulse_ms  # U9.3 rising with A low and B high
        self.gate, self.en = gate, en
        return self.remaining > 0
