"""Map frozen physical references to the integrated parts and pin ledger. No CAD writes."""

import csv
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
P = BASE / "layout/stage-2b/pocket-02"
V = BASE / "bom/stage-2a/vape-14"


def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as fd:
        return list(csv.DictReader(fd))


def converted(ref):
    group, number = re.fullmatch(r"([A-Z]+)([0-9]+)", ref).groups()
    return group + str(100 + int(number))


def control(signal):
    assert signal.startswith(("/", "unconnected-")), signal
    n = signal.lstrip("/")
    if n.startswith("unconnected-") or n == "button":
        return "NC"
    return dict(
        {"0": "GND"}, usb="VBUS", v33="CTRL_3V3", tx="CTRL_TX", rx="CTRL_RX"
    ).get(n, n.upper())


REMOVED = {
    "game:J1": "One protected pack at J102. No second battery header.",
    "game:R11": "Use RN111.1 to 8 for CC1.",
    "game:R12": "Use RN111.4 to 5 for CC2.",
    "control:J1": "One data and charge port at J4. Keep the four data tails connected.",
    "control:SW1": "Game keys and the system menu replace the prototype key. U103.5 stays open.",
}
NEW = {
    "U7": (
        "TXU0202DCUR",
        "TXU0202DCUR",
        "C5186957",
        "Texas Instruments",
        "Pocket:DCU0008A",
        "Full duplex across switched and resident supplies. Not a safety channel.",
    ),
    "J2": (
        "FH12 / 30P",
        "FH12-30S-0.5SH(55)",
        "C506793",
        "HRS(Hirose)",
        "Connector_FFC-FPC:Hirose_FH12-30S-0.5SH_1x30-1MP_P0.50mm_Horizontal",
        "ER-TFT1.54-3. Bottom contact trial. Verify tail orientation and engagement.",
    ),
    "R22": (
        "10R",
        "0402WGF100JTCE",
        "C25077",
        "UNI-ROYAL(Uniroyal Elec)",
        "Resistor_SMD:R_0402_1005Metric",
        "10 ohm 1 percent. Limit the backlight on the game rail.",
    ),
}
# Active-high OE follows the game rail. All data directions are fixed.
LINK = "CTRL_TX GND SYS_3V3 AUX_RX AUX_TX SYS_3V3 CTRL_3V3 CTRL_RX"
PANEL = (
    "GND SYS_3V3 LCD_RST_N LCD_CS_N LCD_DC BUS_SCK SYS_3V3 GND BUS_MOSI "
    "LCD_D1 LCD_D2 LCD_D3 LCD_D4 LCD_D5 LCD_D6 LCD_D7 "
    "GND GND GND GND GND GND GND GND SYS_3V3 SYS_3V3 GND SYS_3V3 LED_K GND"
)
# QFN-60 package pins, not GPIO indices. All other game nets retain their original roles.
GAME = {
    2: "CARD_CS_N",
    3: "BUS_OK",
    32: "LCD_D1",
    33: "LCD_D2",
    34: "LCD_D3",
    35: "LCD_D4",
    36: "LCD_D5",
    37: "LCD_D6",
    40: "LCD_D7",
    41: "LCD_DC",
    42: "LCD_RST_N",
    43: "BL_PWM",
}
PURPOSE = {
    "TP7": "Monitor only: game UART1 TX",
    "TP8": "Monitor only: game UART1 RX",
    "SW1": "Game enable only. R5 pulls down when off.",
    "J4": "Single USB-C port. Data to U1. VBUS to U105 and Q101. CC to RN111 and U117.",
    "Q1": "GP29 backlight switch. R21 holds off at reset.",
    "R16": "GP1 logic pull-up",
    "C111": "U105 system reservoir",
    "C104": "Feed-forward across R101.",
    "RN104": "Default CE high and gate low. Divide pack voltage before U117.",
    "C102": "Load reservoir after L101.",
    "U103": "System-menu requests on USART1. Read PG with internal pull-up. Never use PA13 as a key.",
    "U104": "Pressure input. TM open per pin table pending confirmation.",
    "D101": "Status indicator. Keep an optical path to the top light pipe.",
    "C110": "Local charger input capacitor in addition to C27 at the data clamp.",
    "C106": "U103 bypass",
    "C107": "U117 bypass",
    "C109": "U104 bypass",
    "RN103": "RGB series elements and controller current limiting into the USB clamp.",
    "U105": "Control supply path and charger only. No game load on SYS.",
    "C101": "Local U101 input reservoir",
    "U101": "Regulate the load from PACK. PG is not current feedback.",
    "R6": "GP18 shared clock and write strobe",
    "R7": "GP19 shared MOSI and LCD D0",
}


def design():
    parts, nets, delta = {}, {}, []

    def add(row, origin, old, action, reason):
        r = row["ref"]
        assert r not in parts
        row.update(
            sheet=int(row["sheet"]),
            origin=origin + ":" + old,
            qty=int(row["fit"] == "fit"),
        )
        row["purpose"] = PURPOSE.get(r, row["purpose"])
        parts[r] = row
        delta.append((origin, old, r, action, reason))

    def connect(k, s):
        assert k not in nets and k[0] in parts and s, k
        nets[k] = s

    def bus(ref, netlist):
        for p, s in enumerate(netlist.split(), 1):
            connect((ref, str(p)), s)

    def newfields(row):
        row.update(
            zip(
                ("value", "mpn", "code", "maker", "footprint", "purpose"),
                NEW[row["ref"]],
            )
        )

    for row in rows(P / "parts.csv"):
        r = row["ref"]
        if "game:" + r in REMOVED:
            continue
        action = "carry"
        if r in NEW:
            newfields(row)
            action = "replace"
        elif r in {
            "U1",
            "J4",
            "SW1",
            "TP7",
            "TP8",
            "R6",
            "R7",
            "R16",
            "Q1",
            "U2",
            "C18",
            "C19",
            "C20",
        }:
            action = "connect"
        add(
            row,
            "game",
            r,
            action,
            PURPOSE.get(r, row["purpose"]) if action != "carry" else "",
        )
    for row in rows(P / "pins.csv"):
        r, p, n = row["ref"], row["pin"], row["signal"]
        if r not in parts or r == "J2":
            continue
        if r == "U1":
            n = GAME.get(int(p), n)
        connect((r, p), "PACK" if n == "CELL_IN" else n)
    bus("J2", PANEL)
    connect(("J2", "MP"), "GND")
    vp = {r["Reference"]: r for r in rows(V / "schematic-parts.csv")}
    for item in rows(V / "parts.csv"):
        old = item["ref"]
        r = converted(old)
        if "control:" + old in REMOVED:
            continue
        s = vp[old]
        assert (
            s["MPN"] == item["mpn"]
            and item["qty"] == "1"
            and item["code"] == s["CandidateCode"]
        )
        page = (
            7
            if old
            in [
                "J2",
                "RN11",
                "C10",
                "U5",
                "R11",
                "R12",
                "C11",
                "C12",
                "Q1",
                "RN4",
                "U6",
                "L2",
                "C13",
                "C14",
                "C15",
                "U17",
                "C7",
                "RN13",
            ]
            else 8
        )
        row = {
            "ref": r,
            "sheet": page,
            "fit": "fit",
            "value": s["Value"],
            "mpn": item["mpn"],
            "code": item["code"],
            "maker": item["maker"],
            "footprint": s["Footprint"],
            "purpose": item["purpose"],
        }
        add(
            row,
            "control",
            old,
            "connect" if old in ["U3", "U5", "J2", "Q1", "RN11"] else "carry",
            PURPOSE.get(r, ""),
        )
    for row in rows(V / "terminals.csv"):
        old = row["ref"]
        r = converted(old)
        if "control:" + old in REMOVED:
            continue
        n = control(row["net"])
        if r not in parts:
            assert re.fullmatch("TP0[1-7]|P[12]", old), old
            probe = old.startswith("TP")
            add(
                {
                    "ref": r,
                    "sheet": 8,
                    "fit": "bare",
                    "value": n,
                    "mpn": "",
                    "code": "",
                    "maker": "",
                    "footprint": "Trial65:" + ("Probe" if probe else "Lead"),
                    "purpose": "Monitor or service pad"
                    if probe
                    else "External load land. Disconnected.",
                },
                "control",
                old,
                "carry",
                "",
            )
        connect((r, row["pin"]), n)
    tx = {"ref": "U7", "sheet": 4, "fit": "fit"}
    newfields(tx)
    add(tx, "link", "-", "add", tx["purpose"])
    bus("U7", LINK)
    for r, n in [("C33", "SYS_3V3"), ("C34", "CTRL_3V3")]:
        row = {k: v for k, v in parts["C6"].items() if k not in ("qty", "origin")}
        row.update(ref=r, sheet=4, purpose="U7 " + n + " bypass")
        add(row, "link", "-", "add", row["purpose"])
        bus(r, n + " GND")
    for key, why in REMOVED.items():
        delta.append((*key.split(":"), "-", "remove", why))
    assert set(parts) == {k[0] for k in nets}
    return parts, nets, delta


def tables():
    from io import StringIO

    parts, nets, delta = design()

    def table(header, records):
        buf = StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(header)
        w.writerows(records)
        return buf.getvalue()

    cols = [
        "ref",
        "sheet",
        "fit",
        "qty",
        "value",
        "mpn",
        "code",
        "maker",
        "footprint",
        "purpose",
        "origin",
    ]
    return {
        "parts.csv": table(
            cols,
            [
                [p[k] for k in cols]
                for p in sorted(parts.values(), key=lambda p: (p["sheet"], p["ref"]))
            ],
        ),
        "pins.csv": table(
            ("ref", "pin", "net"), [(*k, n) for k, n in sorted(nets.items())]
        ),
        "delta.csv": table(("baseline", "old", "new", "action", "reason"), delta),
    }


if __name__ == "__main__":
    for name, text in tables().items():
        path = HERE / name
        if path.exists():
            assert path.read_text() == text, name
        else:
            path.write_text(text)
    pts, ts, _ = design()
    print(
        sum(x["qty"] for x in pts.values()),
        "fitted,",
        sum(not x["qty"] for x in pts.values()),
        "contacts,",
        len(ts),
        "pins",
    )
