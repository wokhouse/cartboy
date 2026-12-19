"""Ideal transitions at settled rails, driven by exported package pins.

A step is one resolved input event, not a sample of controller firmware. Logic
rounds are NOT units of time. Start after a successful clear at idle. No power-
up defaults, setup/hold margins or contact timing are implied.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

PARTS = {
    "U1": "TPS62827ADMQR",
    "U3": "CH32X035G8R6",
    "U4": "YLLCGQ-01-2718-DA1",
    "U7": "TPS22965DSGR",
    "U8": "SN74HCS74DYYR",
    "U9": "SN74LVC1G123DCUR",
    "U10": "LM339LVDYYR",
}


def decode(xml):
    tree = ET.parse(xml)
    parts = {}
    for c in tree.findall("./components/comp"):
        ref = c.attrib["ref"]
        if ref in parts:
            raise ValueError(f"duplicate component: {ref}")
        parts[ref] = c.findtext('fields/field[@name="MPN"]')
    for ref, mpn in PARTS.items():
        if parts[ref] != mpn:
            raise ValueError((ref, parts[ref], mpn))
    if "U11" in parts and parts["U11"] != "SN74HCS02DYYR":
        raise ValueError("unmodelled gate package")
    if "Q2" in parts and (parts["Q2"], parts["RN5"]) != ("AO3400A", "TC164-FR-0710KL"):
        raise ValueError("unexpected latch clamp or array")
    pins = {}
    for n in tree.findall("./nets/net"):
        for p in n.findall("node"):
            pin = p.attrib["ref"] + "." + p.attrib["pin"]
            if pin in pins:
                raise ValueError("duplicate terminal: " + pin)
            pins[pin] = n.attrib["name"]
    if {k.split(".")[0] for k in pins} != parts.keys():
        raise ValueError("terminal owners")
    return pins


def export(directory):
    with tempfile.TemporaryDirectory() as temp:
        for f in (
            "Minimum.kicad_sch",
            "Minimum.kicad_pro",
            "sym-lib-table",
            "Trial65.kicad_sym",
        ):
            shutil.copyfile(directory / f, Path(temp) / f)
        subprocess.run(
            [
                "kicad-cli",
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadxml",
                "-o",
                "pins.xml",
                "Minimum.kicad_sch",
            ],
            cwd=temp,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        return decode(Path(temp) / "pins.xml")


# SN74HCS02, top view: output, input A, input B. No sense of "stop"
# is supplied to the solver. It follows the cross-connections in the XML.
NOR = tuple(
    tuple("U11." + str(i) for i in triplet)
    for triplet in ((1, 2, 3), (4, 5, 6), (10, 8, 9), (13, 11, 12))
)


class Board:
    def __init__(self, pins):
        self.p = pins
        self.q = (False, False)
        self.clock = (False, False)
        self.timer_clear = False
        self.window = False
        self.triggers = 0
        self.logic = {pins[y]: False for y, _, _ in NOR} if "U11.1" in pins else {}
        self.step(0, 0, port="usb")

    def step(
        self,
        gate,
        en,
        port="",
        expire=False,
        *,
        force_low=None,
        open_loss=False,
        open_clamp=False,
        local_en=None,
    ):
        """Return U1.1 then U7.3. Expire represents an elapsed timeout.

        force_low holds a pin net low for this entire settled event. Repeat
        it on every step for a stuck output. Neither fault sets the commands.
        """
        p = self.p
        if port not in ("", "cc1", "cc2", "usb"):
            raise ValueError(port)
        if force_low is not None and (
            force_low not in ("U10.13", "U11.10", "U11.13", "U8.8", "U8.13")
            or force_low not in p
        ):
            raise ValueError(f"unsupported output: {force_low}")
        if expire:
            self.window = False
        # Comparator inequalities for the isolated 5 V, CC-only or quiet cases.
        # The DC replay checks the divider voltages. No RC hold-off credited.
        v = {"/0": False, "/v33": True, p["U4.2"]: bool(gate), p["U3.17"]: bool(en)}
        low = {
            p[pin]
            for name, pin in (("cc1", "U10.2"), ("cc2", "U10.1"), ("usb", "U10.14"))
            if port == name
        }
        if "Q2.1" in p:
            # The fourth comparator senses the midpoint, NOT a release.
            # Each time a latch moves, evaluate the two drains again below.
            if force_low in ("U10.13", "U8.13"):
                low.add(p[force_low])
        elif not v[p["U10.11"]] or force_low in ("U10.13", "U8.13"):
            low.add(p["U10.13"])

        def at(pin):
            return v[p[pin]]

        for _ in range(32):
            for bit, hi, lo in zip(
                self.q, ("U8.5", "U8.9"), ("U8.6", "U8.8"), strict=True
            ):
                v[p[hi]], v[p[lo]] = bit, not bit
            if force_low == "U8.8":
                v[p[force_low]] = False
            sinks = low.copy()
            if "Q2.1" in p:
                # Isolated TC164 sections 1:8, 2:7, 3:6, 4:5. Ratio in
                # rail units. R22 and R23 are nominally equal.
                v[p["RN5.7"]] = (at("RN5.1") + 2 * at("RN5.6")) / 3
                a = at("R22.1") if local_en is None else local_en
                v[p["R22.2"]] = (a + at("R23.1")) / 2
                if not open_loss and at("U10.11") < at("U10.10"):
                    sinks.add(p["U10.13"])
                if not open_clamp and at("Q2.1") and not at("Q2.2"):
                    sinks.add(p["Q2.3"])
                v[p["RN5.5"]] = at("RN5.4") and p["RN5.5"] not in sinks
            else:
                v[p["R17.2"]] = at("R17.1") and p["R17.2"] not in sinks
            v[p["R18.2"]] = at("R18.1") and p["R18.2"] not in sinks
            v.update(self.logic)
            next_logic = (
                {p[y]: not (at(a) or at(b)) for y, a, b in NOR} if self.logic else {}
            )
            if force_low in ("U11.10", "U11.13"):
                # Drive every receiver, including feedback where present.
                next_logic[p[force_low]] = False
            clocks = (at("U8.3"), at("U8.11"))
            result = []
            for i, (pre, clr, d) in enumerate(
                (("U8.4", "U8.1", "U8.2"), ("U8.10", "U8.13", "U8.12"))
            ):
                if not at(pre):
                    raise ValueError("unexpected asynchronous preset")
                edge = clocks[i] and not self.clock[i]
                result.append(at(clr) and (at(d) if edge else self.q[i]))
            if at("U9.1") or not at("U9.2"):
                raise ValueError("timer must trigger only on clear release")
            now = at("U9.3")
            if not now:
                self.window = False
            elif not self.timer_clear:
                self.triggers += 1
                self.window = True
            self.timer_clear = now
            self.clock = clocks
            if tuple(result) == self.q and next_logic == self.logic:
                v[p["U9.5"]] = self.window
                self.v = v
                buck = at("U1.1") if local_en is None else local_en
                return f"{int(buck)}{int(at('U7.3'))}"
            self.q = tuple(result)
            self.logic = next_logic
        raise RuntimeError("did not settle")
