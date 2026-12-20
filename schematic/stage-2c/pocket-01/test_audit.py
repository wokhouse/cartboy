"""Compare fresh exports, not the label text or the stored PDF."""

import copy
import os
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import scope
from audit import audit_bom, check_catalog, check_sources, compare


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(os.environ["NET_XML"]).parent
        cls.xml = ET.parse(cls.tmp / "combo.xml")
        cls.parts, cls.nets, cls.delta = scope.design()

    def test_export(self):
        self.assertEqual(compare(self.xml, self.parts, self.nets)[0], 544)
        self.assertEqual(audit_bom(self.tmp / "native.csv", self.parts), 118)
        self.assertEqual(check_sources(self.tmp, self.delta), (347, 204))
        for k, text in scope.tables().items():
            self.assertEqual((scope.HERE / k).read_text(), text, k)

    def test_swaps_and_omissions(self):
        for left, right in [
            ("J4.7", "J4.8"),
            ("J2.25", "J2.27"),
            ("U7.1", "U7.8"),
            ("J102.1", "J102.3"),
            ("U103.25", "U103.26"),
            ("R22.2", "J2.28"),
            ("J2.6", "J2.9"),
            ("U1.32", "U1.33"),
            ("RN111.1", "RN111.4"),
        ]:
            bad = copy.deepcopy(self.xml)
            pins = {
                x.get("ref") + "." + x.get("pin"): x
                for x in bad.findall("nets/net/node")
            }
            a, b = pins[left], pins[right]
            a.attrib, b.attrib = b.attrib, a.attrib
            with self.assertRaisesRegex(AssertionError, "pin"):
                compare(bad, self.parts, self.nets)
        for mode in ("open", "tie", "duplicate", "split", "part"):
            bad = copy.deepcopy(self.xml)
            node = bad.find("nets/net/node[@ref='TP102']")
            net = next(k for k in bad.findall("nets/net") if node in k)
            if mode == "open":
                net.remove(node)
            if mode == "tie":
                net.set("name", "SYS_3V3")
            if mode == "duplicate":
                net.append(copy.deepcopy(node))
            if mode == "split":
                net.remove(node)
                ET.SubElement(bad.find("nets"), "net", name="/other/CTRL_3V3").append(
                    node
                )
            if mode == "part":
                bad.find(
                    "components/comp[@ref='U7']/fields/field[@name='MPN']"
                ).text = "wrong"
            with self.assertRaisesRegex(AssertionError, "pin|part|net"):
                compare(bad, self.parts, self.nets)

    def test_factory_evidence(self):
        self.assertTrue(check_catalog(self.parts) > 0)
        bad = copy.deepcopy(self.parts)
        bad["J2"]["mpn"] = "wrong"
        with self.assertRaisesRegex(AssertionError, "catalog"):
            check_catalog(bad)
