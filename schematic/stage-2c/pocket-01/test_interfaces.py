"""Independent checks on the KiCad export, with known-bad controls."""

import os
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


def exported(path):
    terms = {}
    for net in ET.parse(path).findall("nets/net"):
        name = net.get("name").split("/")[-1]
        for x in net.findall("node"):
            key = x.get("ref") + "." + x.get("pin")
            assert key not in terms, key
            terms[key] = (
                "NC"
                if "no_connect" in x.get("pintype", "")
                or name.startswith("unconnected-")
                else name
            )
    return terms


class Schematic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.n = exported(Path(os.environ["NET_XML"]))

    def group(self, net, *keys):
        for k in keys:
            self.assertEqual(self.n.get(k), net, k)

    def test_one_pack(self):
        self.group("PACK", "J102.1", "U105.2", "U101.6", "U2.10", "U2.11", "SW1.3")
        self.group("TS", "J102.2", "U105.6", "U117.12")
        self.group("GND", "J102.3", "U1.61", "U103.7", "P102.1")
        self.group("SYS", "U105.1", "U106.5")
        self.group("CTRL_3V3", "U106.1", "U103.6", "U7.7")
        self.group("SYS_3V3", "U2.4", "U1.53", "J2.2", "U7.3", "U7.6")
        self.group("REG_EN", "SW1.2", "R5.1", "U2.12")
        self.assertFalse(
            any(
                k.split(".")[0] in {"SW101", "J101", "J1", "R11", "R12"} for k in self.n
            )
        )

    def test_port(self):
        self.group(
            "VBUS",
            "J4.2",
            "J4.11",
            "U105.10",
            "C110.1",
            "R13.1",
            "Q101.3",
            "RN113.4",
            "D1.5",
        )
        self.group("BUCK_EN", "Q101.4", "U101.1", "RN103.5", "RN109.3")
        self.group("CE_N", "Q101.6", "U105.4", "RN104.1")
        for i, pin, sel in [(1, 4, 1), (2, 10, 4)]:
            pads = {k for k, v in self.n.items() if v == f"CC{i}"}
            self.assertEqual(
                pads, {f"J4.{pin}", f"RN111.{sel}", f"U117.{2 if i == 1 else 5}"}
            )
            self.group("GND", f"RN111.{9 - sel}")
        self.group("USB_P", "J4.6", "J4.8", "D1.3", "D1.4", "U4.7")
        self.group("USB_N", "J4.5", "J4.7", "D1.1", "D1.6", "U4.6")
        self.group("LINK_P", "U4.3", "R10.2")
        self.group("LINK_N", "U4.4", "R9.2")
        self.group("USB_DM", "U1.51", "R9.1")
        self.group("USB_DP", "U1.52", "R10.1")
        self.group("GND", "U4.2", "U4.5")
        self.group("USB_EN_N", "U4.10", "U5.6", "R15.2")
        self.group("BUS_OK", "U1.3", "U5.1", "R16.2")

    def test_panel(self):
        self.group(
            "GND",
            "J2.1",
            "J2.8",
            "J2.27",
            "J2.30",
            "J2.MP",
            *[f"J2.{n}" for n in range(17, 25)],
        )
        self.group("SYS_3V3", "J2.7", "J2.25", "J2.26", "J2.28")
        self.group("LCD_RST_N", "U1.42", "J2.3", "R20.2")
        self.group("LCD_DC", "U1.41", "J2.5")
        self.group("LCD_CS_N", "U1.28", "J2.4", "R19.2")
        self.group("CARD_CS_N", "U1.2", "J5.2", "R23.2")
        self.group("BUS_SCK", "R6.2", "J5.5", "J2.6")
        self.group("BUS_MOSI", "R7.2", "J5.3", "J2.9")
        self.group("SPI_SCK", "R6.1", "U1.29")
        self.group("SPI_MOSI", "R7.1", "U1.31")
        for b, p in enumerate([32, 33, 34, 35, 36, 37, 40], 1):
            self.group(f"LCD_D{b}", f"U1.{p}", f"J2.{9 + b}")
        self.group("LED_K", "J2.29", "R22.1")
        self.group("LED_SW", "Q1.3", "R22.2")
        self.group("BL_PWM", "U1.43", "Q1.1", "R21.1")

    def test_directed_peer(self):
        self.group("AUX_TX", "U1.12", "TP7.1", "U7.5")
        self.group("CTRL_RX", "U103.26", "TP107.1", "U7.8")
        self.group("CTRL_TX", "U103.25", "TP106.1", "U7.1")
        self.group("AUX_RX", "U1.13", "TP8.1", "U7.4")
        self.group("GND", "U7.2", "C33.2", "C34.2")
        self.group("NC", "U103.5", "U104.1")
        self.group("PULSE", "U103.24", "RN103.4")
        self.group("GATE", "U104.2", "U103.20", "RN109.4")
        for p in range(4, 7):
            self.assertNotEqual(self.n["D101." + str(p)], "NC")


if __name__ == "__main__":
    unittest.main()
