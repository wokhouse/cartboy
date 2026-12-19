"""Keyboard simulator. Time advances only when you submit a line."""

import argparse
import sys
from dataclasses import replace

import cartlink as wire
from product import TICK_MS, Controller, Retained, Sample

ACTIONS = {
    "1": "low",
    "2": "middle",
    "3": "high",
    "unlock": "unlock",
    "lock": "lock",
    "preheat": "preheat",
    "x": "cancel",
}
PACKS = (2482, 2296, 2172)
PORTS = ("clear", "cc1", "cc2", "vbus")


class Screen:
    def __init__(self, virtual):
        self.c = Controller(Retained(False), "virtual" if virtual else "validation")
        if virtual:
            self.c.connect()
        self.ticks = self.pack = self.port = 0
        self.gate = False
        self.press("")

    def _sample(self, s, action):
        if self.c.profile == "validation":
            return self.c.step(s, local=action)
        if self.c.reply is None:
            if action:
                self.notice = "no-link"
            return self.c.step(s)  # Host monitor, not a stale peer display.
        sid, last, _ = wire.read_reply(self.c.reply)
        if last == wire.LAST:
            self.c.disconnect()
            self.notice = "no-link"
            return self.c.step(s)
        packet = wire.command(sid, last + 1, action or "status")
        self.c.step(s, frame=packet)
        peer, slot, state = wire.read_reply(self.c.reply)
        if (peer, slot) != (sid, last + 1):
            raise ValueError("reply does not match request")
        return state

    def press(self, key):
        self.notice = ""
        if key == "d":
            self.gate = not self.gate
        elif key == "b":
            self.pack = (self.pack + 1) % len(PACKS)
        elif key == "c":
            self.port = (self.port + 1) % len(PORTS)
        elif key == "g" and self.c.profile == "virtual":
            if self.c.reply is None:
                self.c.connect()
            else:
                self.c.disconnect()
        elif key == "r":
            online = self.c.reply is not None
            self.c.reboot()
            if online:
                self.c.connect()
        elif key not in ACTIONS and key not in (
            "",
            "+",
            "++",
            "fault",
            "hard",
            "service",
        ):
            self.notice = "unknown key"
            return
        s = Sample(
            PACKS[self.pack],
            gate=self.gate,
            severe=key == "fault",
            hard_timeout=key == "hard",
            service=key == "service",
        )
        if self.port:
            s = replace(s, **{PORTS[self.port]: 900})
        for _ in range({"+": 25, "++": 100}.get(key, 1)):
            self.state = self._sample(s, ACTIONS.get(key))
            self.ticks += 1

    def render(self):
        s = self.state
        link = "linked" if self.c.reply is not None else "standalone"
        access = "locked" if s.locked else "unlocked"
        return f"""2a / {self.c.profile} / {link} / host {self.ticks * TICK_MS} ms
{access}   mode {s.mode}   accepted {s.level}   draws {s.draws}
request {s.request}   observed power {s.observed_power}   left {s.left} ticks
battery {s.battery}   cable {s.cable} ({PORTS[self.port]})   gate {int(self.gate)}
cause {s.cause}   result {self.notice or s.result}

1 low   2 middle   3 high   unlock   lock   preheat (virtual)   x cancel
d gate   c port   b pack   g peer (virtual)   r reboot   fault   service   hard
enter +1 tick   + 25 ticks   ++ 100 ticks   q quit"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--virtual", action="store_true", help="simulate the game peer")
    ui = Screen(parser.parse_args().virtual)
    while True:
        print(("\033[2J\033[H" if sys.stdout.isatty() else "") + ui.render())
        try:
            key = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if key == "q":
            break
        ui.press(key)


if __name__ == "__main__":
    main()
