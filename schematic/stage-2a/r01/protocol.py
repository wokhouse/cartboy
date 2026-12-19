"""Executable *requirements* for U1. No firmware or FRAM atomicity assumed.
The two 8-byte records are the same logical token. Valid only by exact match.
On a clean close the last matching byte is a commit: partial invalidation
can leave an old CLEAN only before grant. Never grant before full readback.
"""

import itertools
from dataclasses import dataclass

CLEAN = b"Closed01" + bytes(255 - x for x in b"Closed01")
DIRTY = bytes(len(CLEAN))


def boot(image):
    return "locked" if image == CLEAN else "service"


def enable(image, validated, readback, health, reset):
    return validated and health and reset and image == readback == DIRTY


def cuts(old, new):
    for i in range(len(new)):
        for b in range(256):
            yield new[:i] + bytes([b]) + old[i + 1 :]


@dataclass
class Epoch:
    image: bytes = CLEAN
    live: bool = False
    fault: bool = False
    locked: bool = True
    saw_release: bool = False

    def power_up(self):
        self.fault = boot(self.image) != "locked"
        self.live = self.saw_release = False
        self.locked = True

    def begin(self, healthy):
        authorized = (
            not self.fault and self.image == CLEAN and not self.live and healthy
        )
        if authorized:
            self.image = DIRTY
            self.live = enable(self.image, authorized, self.image, healthy, True)
        return self.live

    def finish(self, rest, reason):
        if not self.live:
            return False
        if reason == "severe":
            self.fault = True
        if reason != "ordinary":
            self.locked = True
        if not rest or self.fault:
            return False
        self.live = False
        self.image = CLEAN
        return True

    def service(self, local, rest, key):
        if not local or not rest or self.live or not self.fault:
            self.saw_release = False
            return False
        if key and self.saw_release:
            self.image = CLEAN
            self.power_up()
            return True
        self.saw_release = not key
        return False


def tests():
    assert __debug__
    count = 0
    # Arbitrary torn byte, ordered writes, unaffected bytes remain intact.
    for start, end in [(CLEAN, DIRTY), (DIRTY, CLEAN)]:
        for image in cuts(start, end):
            assert (boot(image) == "locked") == (image == CLEAN)
            assert not enable(image, False, image, True, True)
            if end == DIRTY and image != DIRTY:
                assert not enable(image, True, image, True, True)
            count += 1
    for state in [None, b"", b"\xff" * 16, DIRTY, CLEAN[:-1]]:
        assert boot(state) == "service"
    for mode in ("draw", "preheat", "charge"):
        for why in ("ordinary", "hard", "severe"):
            e = Epoch()
            e.power_up()
            assert e.begin(True) and e.image == DIRTY
            e.locked = False
            assert not e.finish(False, why)
            assert e.locked == (why != "ordinary")
            assert e.finish(True, why) == (why != "severe")
            e.power_up()
            assert e.locked
            assert e.begin(True) == (why != "severe")
            if why == "severe":
                for local, rest in [(False, True), (True, False), (True, True)]:
                    assert not e.service(local, rest, True)
                assert not e.service(True, True, False)
                assert e.service(True, True, True) and e.locked and not e.live
                assert e.begin(True)
            count += 1
    for valid, rb, healthy, up in itertools.product([False, True], repeat=4):
        assert enable(DIRTY, valid, DIRTY if rb else CLEAN, healthy, up) == all(
            [valid, rb, healthy, up]
        )
        count += 1
    e = Epoch()
    assert e.begin(True)
    e.power_up()
    assert e.fault and not e.begin(True)
    return count


if __name__ == "__main__":
    print("journal cut, state and authorization cases:", tests())
