"""DC co-simulation. Read the previous servo model, drive and read the numbered MVP nets."""

import json
import math
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import control as c
import cutoff
import inventory as inv
import supply as s

sp = c.spice
HERE = Path(__file__).resolve().parent
MODELS = {
    "U1": "buck",
    "U2": "shunts",
    "U3": "policy",
    "U4": "puff",
    "U5": "linear",
    "U6": "boost",
    "U7": "isolate",
    "U8": "edges",
    "U9": "pulse",
    "U10": "veto",
    "D1": "rgb",
    "Q1": "sink",
    "SW1": "keydevice",
    "RN1": "pulls",
    "RN2": "pulls",
    "RN3": "leds",
    "RN4": "pulls",
    "J1": "port",
    "J2": "harness",
}
VALUES = {
    "C15850": "10u",
    "C15849": "1u",
    "C23178": "470k",
    "C1525": "100n",
    "C1779": "4.7u",
    "C85980": "4.7n",
    "C861534": "6490",
    "C861207": "1780",
    "C326728": "2550",
    "C23186": "5100",
    "C95204": "10k",
    "C25803": "100k",
    "C23228": "680",
    "C2045043": "470n",
    "C167217": "1.5u",
}


def network():
    lines = []
    for row in inv.read_parts():
        ref = row["ref"]
        nets = row["pins_by_number"]
        if ref in MODELS:
            lines.append(f"X{ref} {nets} {MODELS[ref]}")
        else:
            if ref == "L1":
                nets = "sw end_l"
            lines.append(f"{ref} {nets} {VALUES[row['code']]}")
    lines.extend(
        [
            "Rdcr end_l out .020",
            "Rloop lead tip .020",
            "Rdummy tip 0 {ohms}",
            "* Reflect the power of the behavioral buck back into the pack branch.",
            "Binput pack 0 i={v(en)>1 ? max(0,v(out)*(v(tip)/ohms+(v(out)-v(top))/6490)) / (.9*max(2,v(pack))) : .5u}",
            "Vcell openbat 0 {vopen}",
            "Rcell openbat pack {rsrc}",
            "Vusb usb 0 {vbus_in}",
        ]
    )
    return "\n".join(lines)


NET = network()
CORE = sp.SOURCE[sp.SOURCE.index(".subckt buck") : sp.SOURCE.rindex(".op\n")]
BLOCKS = (HERE / "blocks.cir").read_text()


@dataclass(frozen=True)
class Stimulus:
    voc: float = 4.0
    rs: float = 0.1
    ohms: float = 1.4
    pa: float = 0
    key: bool = False
    advert: float = 5
    usb: float = 0
    rp1: float = 1e12
    rp2: float = 1e12
    sleep: bool = False


def deck(t, q, gate, hw=(False, False, False)):
    a, b = q.bits
    return f"""minimum-04 / inert DC / pin-ordered behavioral model, not for construction
.param vopen={t.voc} rsrc={t.rs} ohms={t.ohms} vbus_in={t.usb}
.param rup1={t.rp1} rup2={t.rp2} advert={t.advert} active={int(not t.sleep)}
.param da={a} db={b} runbit={int(q.en)} permit={int(q.charge)} puffbit={int(gate)} keybit={int(t.key)}
.param redbit={int(q.led == "red")} greenbit={int(q.led == "green")} bluebit={int(q.led == "blue")}
.param armedbit={int(hw[0])} spentbit={int(hw[1])} timebit={int(hw[2])}
.param VREF=.6 RHI=.026 RON=12 LEAK=0
{NET}
{CORE}
{BLOCKS}
.op
.end"""


def read(engine, t, q, gate, hw=(False, False, False)):
    engine.run(deck(t, q, gate, hw))
    names = [
        "openbat",
        "out",
        "lead",
        "window",
        "clear",
        "accept",
        "armed",
        "spent",
        "bus_hw",
        "trip",
        "half",
        "pack",
        "tip",
        "sys",
        "v33",
        "usb",
        "bat_s",
        "cc1",
        "cc2",
        "usb_s",
        "button",
        "gate",
        "a",
        "b",
        "en",
        "ce_n",
        "force",
        "iset",
        "ts",
    ]
    sample = {n: engine.vector(n)[0] for n in names}
    sample.update(
        cell_A=-engine.vector("vcell#branch")[0], bus_A=-engine.vector("vusb#branch")[0]
    )
    return sample


def sequence():
    """Stimuli only: no hidden EN, level or charge decisions."""
    yield "rest", Stimulus(sleep=True, voc=3.7)
    yield "wake", Stimulus()
    for name in ("low", "middle", "high"):
        if name != "low":
            for n in range(4):
                yield name + "-button-" + str(n), Stimulus(key=True)
            yield name + "-release-key", Stimulus()
        for n in range(4):
            yield name + "-onset-" + str(n), Stimulus(pa=-170)
        yield name + "-draw", Stimulus(pa=-170)
        yield name + "-release", Stimulus()
    for n in range(5):
        yield "insufficient-" + str(n), Stimulus(voc=3.60, pa=-180)
    yield "no-queue", Stimulus(pa=-180)
    yield "restored", Stimulus()
    for n in range(4):
        yield "repeat-" + str(n), Stimulus(pa=-180)
    # A loose cable has the same electrical stimulus as the battery control.
    yield "dead-plug", Stimulus(pa=-180, advert=0)
    attached = Stimulus(pa=-180, usb=5, rp1=22000)
    yield "attach-stop", attached
    yield "attach-charge", attached
    yield "usb-lost-grant", Stimulus(pa=-180, usb=5)
    yield "cc-after-vbus", Stimulus(pa=-180, rp1=22000)
    yield "unplug-held", Stimulus(pa=-180)
    for j in range(c.QUIET):
        yield f"release-{j + 1}", Stimulus()
    for n in range(4):
        yield "fresh-" + str(n), Stimulus(pa=-180)
    yield "cc-before-vbus", Stimulus(pa=-180, rp2=56000)
    yield "usb-flip-held", Stimulus(pa=-180, usb=5, rp2=10000)
    yield "usb-finished-held", Stimulus(pa=-180, usb=5, rp2=10000, voc=4.099)
    yield "release-port", Stimulus()
    yield "depleted", Stimulus(voc=2.75)
    yield "usb-default", Stimulus(voc=2.75, usb=5, rp1=56000)
    for voc, label in [(2.75, "pre"), (3.60, "cc"), (4.08, "cv"), (4.099, "done")]:
        yield "usb-" + label, Stimulus(voc=voc, usb=5, rp1=22000)
    yield "unplug", Stimulus(voc=4.099)
    yield "usb-flipped", Stimulus(voc=3.80, usb=5, rp2=10000)
    for j in range(c.QUIET - 1):
        yield f"idle-check-{j + 1}", Stimulus(voc=3.8)
    yield "recovered", Stimulus(voc=3.8)
    yield "edge-4v60", Stimulus(voc=3.6, usb=4.60, rp2=22000)
    yield "edge-pressure", Stimulus(pa=-170, usb=5, rp1=22000)
    for n in range(c.QUIET + 5):
        yield f"held-across-{n}", Stimulus(pa=-170)


def simulate():
    engine = sp.Spice()
    ctrl = c.Controller()
    puff = c.Puff()
    q = c.Outputs("wait", "low")
    records = []
    stop = cutoff.Hardware()
    for label, t in sequence():
        trigger = puff.sample(t.pa)
        pre = read(engine, t, q, trigger, stop.bits())
        stop.sample(
            c.TICK_MS,
            pre["gate"] > pre["half"],
            pre["en"] > 1.8,
            pre["clear"] > 1.65,
            pre["v33"] > 3,
        )
        pre = read(engine, t, q, trigger, stop.bits())
        if pre["v33"] < 3:
            ctrl = c.Controller()
            puff = c.Puff()
            q = c.Outputs("off", "low")
        elif t.sleep:
            q = c.Outputs("sleep", ctrl.level)
        else:

            def sample(k, pre=pre):
                return c.adc(pre[k], pre["v33"])

            q = ctrl.step(
                sample("bat_s"),
                button=pre["button"] < 0.7,
                gate=pre["gate"] > 1.8,
                cc1=sample("cc1"),
                cc2=sample("cc2"),
                vbus=sample("usb_s"),
            )
        stop.sample(0, trigger, q.en, pre["clear"] > 1.65, pre["v33"] > 3)
        now = read(engine, t, q, trigger, stop.bits())
        p = s.solve(
            t.voc,
            t.rs,
            t.ohms,
            q,
            t.usb,
            gate=trigger,
            button=t.key,
            sleep=t.sleep,
            armed_idle=stop.armed and not trigger,
            veto=pre["clear"] < 1.65,
        )
        # The external CC source has its own supply in the deck.
        bus = now["bus_A"]
        records.append(
            dict(
                name=label,
                pressure_Pa=t.pa,
                button=int(t.key),
                bus_V=now["usb"],
                usb_s_V=now["usb_s"],
                before_en_V=pre["en"],
                before_tip_V=pre["tip"],
                before_window_V=pre["window"],
                trip_V=now["trip"],
                bus_hw_V=now["bus_hw"],
                clear_V=now["clear"],
                accept_V=now["accept"],
                armed_V=now["armed"],
                spent_V=now["spent"],
                window_V=now["window"],
                raw_V=now["out"],
                before_ce_V=pre["ce_n"],
                ocv_V=t.voc,
                gate_V=now["gate"],
                **asdict(q),
                a_V=now["a"],
                b_V=now["b"],
                en_V=now["en"],
                ce_V=now["ce_n"],
                cc1_V=now["cc1"],
                cc2_V=now["cc2"],
                pack_V=now["pack"],
                want_pack_V=p.pack,
                sys_V=now["sys"],
                v33_V=now["v33"],
                want_rail_V=p.rail,
                cell_A=now["cell_A"],
                want_A=p.battery_A,
                usb_A=bus,
                want_usb_A=p.usb_A,
                phase=p.phase,
                tip_V=now["tip"],
                want_V=math.sqrt(p.load_W * t.ohms),
                watts=now["tip"] ** 2 / t.ohms,
            )
        )
    return records


def execute():
    result = subprocess.run(
        [sys.executable, "-B", str(HERE / "board.py")],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(result.stderr[-1600:])
    return json.loads(result.stdout)


if __name__ == "__main__":
    print(json.dumps(simulate(), allow_nan=False))
